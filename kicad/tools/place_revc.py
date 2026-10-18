"""Platzierung Rev C – hierarchisch nach dem freigegebenen Floorplan (RevC_Phase3_Floorplan.md, Freigabe 18.10.2026).

Reihenfolge nach den PCB Layout Engineering Instructions:
  1. mechanische Anker  2. große Bauteile  3. kritische Passive  4. übrige Bauteile  5. Testpunkte (Unterseite, E-1)
Jede Position ist explizit und begründet; keine Zufallsoptimierung. Für ungepolte Zweipoler (R, C außer C1, FB) wird
zwischen Drehung r und r + 180° die Lage gewählt, bei der die Pads näher an ihren Gegenstellen liegen (GND zählt nicht,
weil GND über Vias an L2 geht); das ändert nur die Pad-Reihenfolge, nicht den Platz.

Aufruf (KiCad-Python, Board im Projektordner):
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 tools/place_revc.py LandyHeater.kicad_pcb

Drehsinn KiCad: rot 90 bildet einen Pad-Offset (x0, y0) auf (x + y0, y - x0) ab, rot 180 auf (x - x0, y - y0),
rot 270 auf (x - y0, y + x0).
"""
import math
import os
import sys
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from floorplan_revc import ANCHORS  # noqa: E402  (mechanische Anker, freigegeben)

P = {}   # ref: (x, y, rot)
B = set()  # Bauteile auf der Unterseite

# ---------------------------------------------------------------------------------------------
# 1. Mechanische Anker
# ---------------------------------------------------------------------------------------------
P.update(ANCHORS)

# ---------------------------------------------------------------------------------------------
# 2./3. Z1 12-V-Eingang und Z2 Buck (TI SNVSBY5B 9.5.1/9.5.2)
# ---------------------------------------------------------------------------------------------
P.update({
    # U3: VIN (Pin 3/4) links, GND (1/9) oben links, SW (5) rechts unten, BOOT (6)/VCC (7) rechts, VOUT (8) rechts oben
    'U3': (111.0, 119.5, 0),
    'C7': (108.5, 119.6, 90),        # CIN 100 nF direkt an VIN/GND (Hot-Loop)
    'C6': (106.2, 119.6, 90), 'C28': (103.6, 119.6, 90),   # CIN 2 × 4,7 µF daneben, gleiche Ausrichtung
    'C9': (113.4, 120.2, 90),        # CBOOT zwischen BOOT (Pin 6) und SW (Pin 5)
    'C8': (112.45, 116.2, 0),        # CVCC an Pin 7 (Routing: 0,4 mm höher – Platz für VOUT-Via und VCC-Bahn)
    'L1': (117.1, 122.0, 0),         # Pad 1 (SW) links an C9/Pin 5, Pad 2 (VOUT) rechts
    # COUT 5 × 4,7 µF: drei über L1 (kurz zu L1 Pad 2 und VOUT Pin 8), eine rechts unter L1, eine links über CIN
    'C10': (115.45, 116.8, 90), 'C11': (117.9, 116.8, 90), 'C29': (120.35, 116.8, 90),
    'C31': (119.7, 127.2, 270), 'C30': (109.45, 115.6, 270),   # C30: 3V3 oben (Routing: Via neben GND-Fläche)
    # 12-V-Kette in Flussrichtung nach oben: J1 -> D1 (TVS am Stecker) -> D2 -> FB1 -> VIN_SYS
    'D1': (111.4, 134.9, 0),         # Pad 1 GND über J1.2, Pad 2 BATT über J1.1
    'D2': (117.3, 133.8, 270),       # Anode unten (BATT), Kathode oben (12V_PROT)
    'FB1': (117.3, 128.4, 90),       # 12V_PROT unten, VIN_SYS oben
    'C26': (113.3, 129.0, 180),      # 2,2 µF an 12V_PROT vor FB1 (V-04)
    'C1': (105.6, 128.9, 180),       # 47 µF Bulk an VIN_SYS, + rechts zum Buck-Eingang
})

# ---------------------------------------------------------------------------------------------
# Z3 Diagnose (G-01): Vorwiderstände unter den LEDs, Entkoppeldioden darunter
# ---------------------------------------------------------------------------------------------
P.update({
    'R26': (111.4, 108.35, 90), 'R27': (113.2, 108.35, 90),
    'R28': (117.7, 108.35, 90), 'R30': (121.1, 108.35, 90), 'R29': (124.5, 108.35, 90),
    'D15': (102.6, 108.85, 0), 'D16': (106.2, 108.85, 0),     # 12V/USB-Dioden unter H1, nah an SW3 (DIAG_K)
    'D17': (116.3, 111.85, 0), 'Q1': (120.4, 111.85, 0), 'D18': (124.4, 111.85, 0),
    'R31': (113.3, 111.6, 90),       # DIAG_RUN-Pulldown am Gate von Q1
})

# ---------------------------------------------------------------------------------------------
# Z4/Z6 RTC, Reset, Status, Modul-Abblockung
# ---------------------------------------------------------------------------------------------
P.update({
    # Modul: 22 µF + 100 nF an Pad 2 (3V3), EN-RC an Pad 3 (Espressif)
    'C14': (150.4, 104.8, 0), 'C12': (146.0, 104.3, 0), 'C13': (146.0, 101.6, 0),
    'R7': (150.4, 101.6, 0), 'C15': (150.4, 106.38, 0),   # C15 oberhalb des Fan-out-Streifens (Pads 4–12)
    # Status: Vorwiderstände und Pulldowns in einer Spalte neben den LEDs
    'R32': (148.3, 108.3, 0), 'R34': (148.3, 110.0, 0), 'R33': (148.3, 111.7, 0), 'R35': (148.3, 113.4, 0),
    # RTC: U6 so nah am Modul (SDA/SCL/INT Pad 7–9) wie die USB-Serien-R zulassen; Quarz links an OSCI/OSCO,
    # Trimmkondensator an OSCI; > 25 mm vom SW-Knoten
    'U6': (145.3, 117.1, 0), 'Y1': (140.3, 116.4, 270), 'C16': (137.8, 116.4, 90),
    'C19': (150.05, 116.0, 90),      # VDD-Abblockung an Pin 8
    'D5': (131.4, 115.0, 0), 'D6': (135.0, 115.0, 0),         # Dioden-ODER unter der Knopfzelle
    'R12': (139.4, 120.8, 0), 'R13': (142.6, 120.8, 0), 'R14': (145.8, 120.8, 0),
    # USB-Serien-R an Pad 13/14, UART-R an Pad 37 (über dem Modul, frei vom Taster SW1), BOOT-Pull-up an Pad 27
    'R9': (150.6, 118.83, 180), 'R10': (150.6, 120.4, 180),
    'R11': (170.5, 101.2, 0), 'R8': (173.4, 121.55, 0),
})

# ---------------------------------------------------------------------------------------------
# Z8 USB: ESD und CC am Stecker, Rückstromsperre Q2/Q3 unter J5, Gate-Netz darunter
# ---------------------------------------------------------------------------------------------
P.update({
    # U1 3 mm vor J5 (wie Rev B, Routing_Bericht 6.3): Platz für die D+-Schleife, die D--Brücke und die VBUS-/CC-Vias
    'U1': (167.0, 128.0, 90),        # IO1 D+ unten links, IO3 D- oben rechts, VP oben, GND unten
    # DNP-Abgleich am Paar (Routing): C18 mit dem Signalpad auf D+, C17 mit kurzem Stich an D-
    'C17': (165.2, 123.8, 0), 'C18': (163.7, 126.54, 270),
    'R2': (169.45, 123.8, 180), 'R1': (169.45, 131.0, 180),     # CC2 (Routing: höher, Platz für VBUS-Via und D- über U1)/CC1 an J5
    'C2': (169.4, 133.0, 180),       # VBUS 1 µF am Stecker
    'R47': (169.4, 134.65, 180), 'C32': (170.0, 137.8, 270),   # Dämpfung VBUS (V-07)
    'Q2': (165.6, 134.6, 0),         # Drain (VBUS) rechts
    'Q3': (161.5, 136.5, 180),       # Drain (VBUS_PROT) links, Source auf gleicher Höhe wie Q2-Source
    'C5': (161.2, 132.7, 0),         # VBUS_PROT 4,7 µF an Q3-Drain
    'C4': (160.4, 140.0, 90),        # Gate-Drain Q3
    'C3': (163.4, 139.3, 0), 'R4': (163.4, 141.0, 0), 'R3': (163.4, 142.7, 0),
    'Q4': (167.0, 142.0, 180), 'R5': (170.5, 142.0, 90), 'R6': (167.0, 145.3, 0),
    'D4': (161.7, 145.0, 0),         # ODER-Diode VBUS_PROT -> VIN_SYS (Via auf L3)
})

# ---------------------------------------------------------------------------------------------
# Z9 AUTOTERM: Schutz an J2, Versorgung rechts (5 V aus der Heizungsleitung), Pegelwandler links
# ---------------------------------------------------------------------------------------------
P.update({
    'D7': (128.6, 135.1, 180),       # TVS quer über J2.1/J2.2
    'U11': (122.8, 133.8, 90),       # IO an der Oberseite: RX links (J2.4), TX rechts (J2.3), durchgeschleift nach oben
    'R17': (121.85, 129.4, 90), 'R16': (123.75, 129.4, 90),   # Serien-R direkt hinter dem Schutz
    # 5-V-Versorgung rechts: R15 -> D22 -> C20 (IN, unter U10) -> U10 -> C22/C27 (OUT, Spalte links am OUT-Pin);
    # UTC 78LXX: Kondensatoren dicht am Bauteil
    'R15': (133.6, 131.6, 90), 'D22': (135.5, 128.6, 90),
    'U10': (134.0, 123.0, 0), 'C20': (132.9, 126.4, 0), 'C22': (129.9, 121.25, 90), 'C27': (129.9, 124.6, 90),
    # RX links durchgeschleift: U11 IO1 -> R17 -> Gate Q9 (direkt darüber), Drain RX_3V3 nach oben zum Modul
    'Q9': (122.7, 125.6, 90),
    # TX rechts: R16 -> Drain Q5 (Gate OE) -> Q6 (Gate TX_3V3, Source GND); Pull-up-Schalter Q7/Q8 oben an 5V_F
    'Q5': (126.6, 125.6, 180), 'Q6': (126.6, 121.9, 0),
    'Q7': (128.6, 117.9, 180), 'R37': (131.95, 118.25, 90), 'Q8': (135.0, 118.25, 180),
    # Widerstandsreihe zwischen Pegelwandler und TVS: R38 (Gate Q9), R39 (RX an OE), R18 (OE-Pulldown)
    'R36': (124.0, 119.3, 0),        # Pull-up zwischen Q7-Drain und Q5-Drain, direkt neben Q7
    'R38': (127.1, 129.9, 90), 'R39': (128.8, 129.9, 90), 'R18': (130.5, 129.9, 90),
})

# ---------------------------------------------------------------------------------------------
# Z10 Taster/Ring-LED
# ---------------------------------------------------------------------------------------------
P.update({
    'U13': (144.9, 134.6, 0),        # IO3 (BUTTON_N_C) rechts unten über J4.1
    'R22': (146.2, 131.2, 0), 'R23': (146.2, 129.5, 0), 'C25': (146.2, 127.8, 0),
    'Q13': (140.2, 131.6, 270),      # Kollektor unten, direkt über J4.3; Kupferfläche (Wärme, Phase 2 7.1)
    'Q14': (140.2, 127.6, 90),
    'R46': (137.6, 128.0, 90), 'R43': (137.6, 124.8, 90), 'R44': (143.2, 127.6, 90), 'R45': (143.2, 130.9, 90),
    'Q16': (138.0, 135.4, 180),      # Drain links über J4.4
    'Q15': (143.6, 123.6, 0), 'R24': (146.6, 124.6, 90), 'R25': (140.6, 123.2, 90),
})

# ---------------------------------------------------------------------------------------------
# Z11 1-Wire
# ---------------------------------------------------------------------------------------------
P.update({
    'U12': (154.0, 134.6, 180),      # DQ unten rechts (J3.2), 3V3_SENSOR_SW oben rechts (J3.1), VP links
    'Q10': (155.6, 130.4, 0),        # Drain rechts, direkt über J3.1
    'Q11': (151.0, 130.4, 0),        # Begrenzer links neben Q10 (Basis an Source Q10, Kollektor an Gate Q10)
    'C23': (149.4, 125.3, 0), 'R40': (152.5, 125.3, 0), 'R41': (155.6, 125.3, 0), 'R21': (158.7, 125.3, 0),
    'R19': (149.4, 127.35, 0), 'R42': (153.6, 127.35, 0),
    'C24': (158.6, 128.6, 90), 'R20': (158.0, 134.9, 90),
    'Q12': (149.25, 134.4, 90),
})

# ---------------------------------------------------------------------------------------------
# 5. Testpunkte auf der Unterseite (E-1), je Block unter dem Block
# ---------------------------------------------------------------------------------------------
TP = {
    'TP1': (114.6, 136.0), 'TP2': (114.6, 132.0), 'TP7': (110.0, 132.0),                    # 12 V
    'TP3': (106.0, 124.0), 'TP4': (117.1, 120.5),                                            # Buck
    'TP24': (110.5, 111.6), 'TP25': (106.2, 111.6), 'TP28': (118.0, 110.0),                  # Diagnose
    'TP8': (147.0, 104.0), 'TP9': (174.8, 121.2), 'TP10': (168.0, 101.6), 'TP11': (171.0, 103.2),
    'TP12': (139.0, 123.0), 'TP13': (142.0, 123.0), 'TP14': (145.0, 123.0),                  # RTC
    'TP5': (172.8, 136.5), 'TP6': (159.5, 134.0), 'TP15': (166.0, 143.6),                    # USB
    'TP16': (131.0, 132.0), 'TP17': (125.5, 136.4), 'TP18': (120.5, 136.4),                  # AUTOTERM
    'TP19': (122.0, 119.5), 'TP20': (127.0, 133.0), 'TP21': (122.0, 123.0),
    'TP22': (153.5, 137.0), 'TP23': (158.0, 137.0),                                          # 1-Wire
    'TP26': (148.0, 131.0), 'TP27': (146.0, 126.2),                                          # Taster/LED
}
for r, (x, y) in TP.items():
    P[r] = (x, y, 0); B.add(r)

# Buck-Kondensatoren mit fester Pad-Lage nach TI-Layout (CIN: VIN unten zur VIN-Fläche; COUT: 3V3 zur Spule)
FIXED = {'C6', 'C28', 'C7', 'C8', 'C9', 'C10', 'C11', 'C29', 'C30', 'C31', 'C17', 'C18', 'R1', 'R2', 'C2', 'R47', 'C32'}   # C17/C18: Signalpad am USB-Paar
FLIP_OK = lambda r: ((r[0] in 'RC' and r != 'C1') or r.startswith('FB')) and r not in FIXED


def main(path):
    b = pcbnew.LoadBoard(path)
    fm = pcbnew.FromMM
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    missing = sorted(set(fps) - set(P)); extra = sorted(set(P) - set(fps))
    if missing or extra:
        print('ohne Position:', missing, ' unbekannt:', extra); sys.stdout.flush(); os._exit(1)
    for r, (x, y, rot) in P.items():
        f = fps[r]
        want_bottom = r in B
        if f.IsFlipped() != want_bottom:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetPosition(pcbnew.VECTOR2I(fm(x), fm(y)))
        f.SetOrientationDegrees(rot)
    # Zweipoler: Drehung r oder r + 180 nach Abstand zu den Gegenstellen
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            n = p.GetNetname()
            if n and n != 'GND' and not n.startswith('unconnected'):
                pads.setdefault(n, []).append((f.GetReference(), p))
    def cost(f):
        c = 0.0
        for p in f.Pads():
            n = p.GetNetname()
            if n not in pads: continue
            others = [q.GetPosition() for rr, q in pads[n] if rr != f.GetReference()]
            if not others: continue
            pp = p.GetPosition()
            c += min(math.hypot(pcbnew.ToMM(pp.x - o.x), pcbnew.ToMM(pp.y - o.y)) for o in others)
        return c
    flipped = []
    for _ in range(2):
        for r in sorted(P):
            f = fps[r]
            if not FLIP_OK(r) or len(list(f.Pads())) != 2: continue
            c0 = cost(f)
            f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)
            if cost(f) + 1e-6 < c0:
                if r not in flipped: flipped.append(r)
            else:
                f.SetOrientationDegrees(f.GetOrientationDegrees() - 180)
    for z in b.Zones():          # Füllungen von Rev B passen nicht mehr; neu gefüllt wird beim Routing
        z.UnFill()
    b.Save(path)
    print(f'{len(P)} Footprints gesetzt, {len(B)} auf der Unterseite; Zweipoler um 180° gedreht: {", ".join(sorted(flipped))}')
    sys.stdout.flush()
    os._exit(0)


if __name__ == '__main__':
    main(sys.argv[1])
