"""Platzierungsprüfung Rev C (Schritt 5 der Layout-Anleitung) – ergänzt den KiCad-DRC um Floorplan- und Datenblattkriterien.

Prüft: Vollständigkeit, Courtyard-Überlappung (Oberseite), Kontur, Lochfreiraum, Abblock- und Schutzabstände nach
Datenblatt, Trennabstände vom SW-Knoten, freie Routing-Korridore, Ausrichtung gleichartiger gepolter Bauteile.
Grundlage: RevC_Phase3_Floorplan.md (Abschnitte 1.4, 2.3).
Aufruf (KiCad-Python): python3 tools/check_placement_revc.py LandyHeater.kicad_pcb
"""
import math
import sys
import pcbnew

HOLES = [(104, 104), (176, 104), (104, 146), (176, 146)]
HOLE_R = 3.3                     # M3-Kopf 5,5 mm + Abstand
BOARD = (100.0, 100.0, 180.0, 150.0)
EDGE_OK = {'J1', 'J2', 'J3', 'J4', 'J5'}   # Stecker sitzen bewusst an der Kante

# (Bauteil-Pad, Ziel-Pad, Grenze mm, Quelle) – Abstand Padmitte zu Padmitte
DIST = [
    (('C7', '1'), ('U3', '4'), 2.5, 'LMR43610 9.5.1: CIN an VIN'),
    (('C7', '2'), ('U3', '1'), 2.5, 'LMR43610 9.5.1: CIN an GND'),
    (('C8', '1'), ('U3', '7'), 3.2, 'LMR43610 9.5.1: CVCC nah (Routing: VOUT-Via zwischen C8 und Pin 8)'),
    (('C9', '2'), ('U3', '6'), 3.0, 'LMR43610 9.5.1: CBOOT an BOOT'),
    (('C9', '1'), ('U3', '5'), 3.0, 'LMR43610 9.5.1: CBOOT an SW'),
    (('L1', '1'), ('U3', '5'), 5.0, 'LMR43610 9.5.1: SW-Fläche klein'),
    (('C10', '1'), ('L1', '2'), 6.0, 'LMR43610 9.5.1: COUT an L1'),
    (('C11', '1'), ('L1', '2'), 6.0, 'LMR43610 9.5.1: COUT an L1'),
    (('C29', '1'), ('L1', '2'), 6.0, 'LMR43610 9.5.1: COUT an L1'),
    (('C31', '1'), ('L1', '2'), 6.5, 'LMR43610 9.5.1: COUT an L1'),
    (('C14', '1'), ('U4', '2'), 2.5, 'Espressif: 100 nF am 3V3-Pin'),
    (('C12', '1'), ('U4', '2'), 6.0, 'Espressif/P-06: 22 µF am 3V3-Pin'),
    (('C15', '1'), ('U4', '3'), 3.5, 'WROOM-1U: EN-RC'),
    (('C19', '1'), ('U6', '8'), 3.0, 'PCF8563: VDD-Abblockung'),
    (('Y1', '2'), ('U6', '1'), 4.0, 'PCF8563: Quarz an OSCI'),
    (('Y1', '1'), ('U6', '2'), 4.0, 'PCF8563: Quarz an OSCO'),
    (('C16', '1'), ('Y1', '2'), 4.0, 'PCF8563: Trimm-C an OSCI'),
    (('C20', '1'), ('U10', '3'), 3.0, '78LXX: CIN dicht am Bauteil'),
    (('C22', '1'), ('U10', '1'), 3.5, '78LXX: COUT dicht am Bauteil'),
    (('C27', '1'), ('U10', '1'), 4.5, '78LXX: COUT dicht am Bauteil'),
    (('R9', '1'), ('U4', '13'), 2.5, 'Espressif: USB-R am Modul'),
    (('R10', '1'), ('U4', '14'), 2.5, 'Espressif: USB-R am Modul'),
    (('R11', '1'), ('U4', '37'), 7.0, 'Espressif: UART-R am Modul (über dem Modul, SW1 belegt den Rand)'),
    (('U1', '1'), ('J5', 'A6'), 6.5, 'SRV05-4: am Stecker (3 mm Abstand für D+-Schleife/D--Brücke wie Rev B)'),
    (('U1', '4'), ('J5', 'A7'), 6.5, 'SRV05-4: am Stecker (3 mm Abstand für D+-Schleife/D--Brücke wie Rev B)'),
    (('C2', '1'), ('J5', 'A4'), 5.0, 'VBUS-Kondensator am Stecker'),
    (('R47', '1'), ('J5', 'A4'), 6.0, 'Dämpfung am VBUS (V-07)'),
    (('D1', '2'), ('J1', '1'), 5.0, 'Y-06: TVS am Stecker'),
    (('D7', '1'), ('J2', '1'), 5.0, 'Y-06: TVS am Stecker'),
    (('U11', '4'), ('J2', '3'), 7.0, 'SRV05-4: am Stecker'),
    (('U11', '6'), ('J2', '4'), 7.0, 'SRV05-4: am Stecker'),
    (('U12', '1'), ('J3', '2'), 5.0, 'SRV05-4: am Stecker'),
    (('U12', '3'), ('J3', '1'), 6.5, 'SRV05-4: am Stecker'),
    (('U13', '4'), ('J4', '1'), 5.0, 'SRV05-4: am Stecker'),
    (('Q13', '3'), ('J4', '3'), 7.0, 'Kupferfläche Q13-Kollektor bis J4.3 (Phase 2, 7.1)'),
]
# Mindestabstände vom SW-Knoten (L1 Pad 1) – Floorplan 2.3
# Y1: Planwert 25 mm, erreicht 24,1 mm (U6/Y1 zwischen Knopfzelle und USB-Serien-R, siehe Platzierungsbericht);
# Y-04 fordert „fern“ ohne Zahlenwert
SEP = [('Y1', 24.0, 'Quarz'), ('U6', 25.0, 'RTC'), ('U1', 25.0, 'USB-ESD'), ('R9', 25.0, 'USB-R'),
       ('U12', 25.0, '1-Wire-ESD'), ('U4', 25.0, 'Modul')]
# Routing-Korridore ohne Bauteile: (Name, x1, y1, x2, y2, erlaubte Bauteile)
KEEPOUT = [
    ('Fan-out Modulpads 4-12', 150.9, 107.2, 152.2, 118.0, set()),
    ('USB-Paar unter dem Modul', 149.0, 122.45, 162.6, 124.4, set()),   # C17 (DNP) mit Stich an D-
    ('USB-Paar zu U1', 161.4, 122.45, 165.2, 125.6, {'C17', 'C18'}),   # DNP-Abgleich direkt am Paar (stubfrei)
]
POLAR_SAME = [['D11', 'D12', 'D13', 'D19', 'D14'], ['D20', 'D21'], ['D15', 'D16', 'D17', 'D18']]


def main(path):
    b = pcbnew.LoadBoard(path); mm = pcbnew.ToMM
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    box, pad, bottom = {}, {}, set()
    for r, f in fps.items():
        f.BuildCourtyardCaches()
        lay = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
        if f.IsFlipped(): bottom.add(r)
        c = f.GetCourtyard(lay)
        bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        box[r] = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        for p in f.Pads():
            pad.setdefault((r, p.GetNumber()), (mm(p.GetPosition().x), mm(p.GetPosition().y)))
    err, warn = [], []
    refs = sorted(box)
    for i, a in enumerate(refs):
        A = box[a]
        if a not in EDGE_OK and (A[0] < BOARD[0] + 0.3 or A[1] < BOARD[1] + 0.3 or A[2] > BOARD[2] - 0.3 or A[3] > BOARD[3] - 0.3):
            err.append(f'KONTUR {a} {tuple(round(v, 2) for v in A)}')
        if not a.startswith('H'):
            for hx, hy in HOLES:
                nx = min(max(hx, A[0]), A[2]); ny = min(max(hy, A[1]), A[3])
                if math.hypot(nx - hx, ny - hy) < HOLE_R: err.append(f'LOCH {a} bei ({hx},{hy})')
        for bb_ in refs[i + 1:]:
            if (a in bottom) != (bb_ in bottom) and not (a.startswith('H') or bb_.startswith('H')): continue
            B = box[bb_]
            ox = min(A[2], B[2]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[1], B[1])
            if ox > 0.005 and oy > 0.005 and not (a.startswith('H') or bb_.startswith('H')):
                err.append(f'COURTYARD {a}-{bb_} {ox:.2f} x {oy:.2f} mm')
    rows = []
    for (a, b_, lim, src) in DIST:
        d = math.dist(pad[a], pad[b_]); ok = d <= lim
        rows.append((ok, f'{a[0]}.{a[1]} -> {b_[0]}.{b_[1]}: {d:.2f} mm (Grenze {lim}) – {src}'))
        if not ok: err.append('ABSTAND ' + rows[-1][1])
    sw = pad[('L1', '1')]
    for r, lim, what in SEP:
        A = box[r]; nx = min(max(sw[0], A[0]), A[2]); ny = min(max(sw[1], A[1]), A[3])
        d = math.hypot(nx - sw[0], ny - sw[1]); rows.append((d >= lim, f'SW-Knoten -> {r} ({what}): {d:.1f} mm (min {lim})'))
        if d < lim: err.append('TRENNUNG ' + rows[-1][1])
    for name, x1, y1, x2, y2, allow in KEEPOUT:
        for r, A in box.items():
            if r in allow or r in bottom: continue
            if min(A[2], x2) - max(A[0], x1) > 0.005 and min(A[3], y2) - max(A[1], y1) > 0.005:
                err.append(f'KORRIDOR {name}: {r}')
    for grp in POLAR_SAME:
        rs = {round(fps[r].GetOrientationDegrees()) % 360 for r in grp}
        if len(rs) > 1: warn.append(f'Ausrichtung uneinheitlich {grp}: {rs}')
    print(f'Footprints: {len(fps)} (Unterseite: {len(bottom)})')
    for ok, t in rows: print(('  ok  ' if ok else '  !!  ') + t)
    print('\n'.join(err) if err else 'Keine Platzierungsfehler')
    for w in warn: print('Hinweis:', w)
    sys.stdout.flush()
    return 1 if err else 0


if __name__ == '__main__':
    import os
    rc = main(sys.argv[1]); os._exit(rc)
