"""USB-Paar am fertigen Board prüfen (Y-03), unabhängig von den Routing-Skripten – nur aus der Kupfergeometrie:

- Breite: jede Bahn/jeder Bogen der USB-Netze 0,27 mm (90 Ω nach sim/usb_impedanz.py).
- Keine Ecken: an jedem Punkt, an dem genau zwei USB-Elemente derselben Lage zusammenstoßen, laufen sie tangential
  weiter (< 1°); Richtungswechsel nur über Bögen.
- Abstand: kleinster Kante-Kante-Abstand zwischen D+ und D- (Soll im gekoppelten Abschnitt 0,15 mm).
- Länge je Steckerlage (A: A6/A7, B: B6/B7) vom Steckerpad bis zum Modulpad (U4.14/U4.13) entlang des Kupfers;
  Via-Hülse = Abstand L1–L4 im Lagenaufbau, Serienwiderstand R9/R10 (gleiche Bauform) nicht mitgezählt.
  Grenze für den Längenunterschied: 0,05 mm.

Aufruf (KiCad-Python): python3 tools/check_usb.py LandyHeater.kicad_pcb
"""
import heapq
import math
import os
import sys
import pcbnew

W, GAP_MIN, SKEW_MAX = 0.27, 0.15, 0.05
VIA_LEN = 0.035 + 0.2104 + 0.0152 + 1.065 + 0.0152 + 0.2104 + 0.035
NETS = {'DP': ('USB_DP_C', 'Net-(U4-USB_D+)'), 'DN': ('USB_DN_C', 'Net-(U4-USB_D-)')}
mm = pcbnew.ToMM


def key(p, layer):
    return (round(p[0], 3), round(p[1], 3), layer)


def main(path):
    b = pcbnew.LoadBoard(path)
    errs = []
    items = [t for t in b.GetTracks() if any(t.GetNetname() in n for n in NETS.values())]
    pads = {(f.GetReference(), p.GetNumber()): (mm(p.GetPosition().x), mm(p.GetPosition().y))
            for f in b.GetFootprints() for p in f.Pads()}
    # 1. Breite
    for t in items:
        if t.GetClass() != 'PCB_VIA' and abs(mm(t.GetWidth()) - W) > 1e-3:
            errs.append(f'Breite {mm(t.GetWidth()):.3f} mm: {t.GetNetname()} bei ({mm(t.GetStart().x):.2f},{mm(t.GetStart().y):.2f})')
    # 2. Tangenten an den Stoßstellen
    ends = {}
    for t in items:
        if t.GetClass() == 'PCB_VIA': continue
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if t.GetClass() == 'PCB_ARC':
            m = (mm(t.GetMid().x), mm(t.GetMid().y)); ctr = (mm(t.GetCenter().x), mm(t.GetCenter().y))
            def tan(p, toward):          # Tangente im Punkt p, orientiert zum Bogeninneren (Richtung mid)
                r = (p[0] - ctr[0], p[1] - ctr[1]); tv = (-r[1], r[0])
                if tv[0] * (toward[0] - p[0]) + tv[1] * (toward[1] - p[1]) < 0: tv = (-tv[0], -tv[1])
                L = math.hypot(*tv); return (tv[0] / L, tv[1] / L)
            da, dc = tan(a, m), tan(c, m)
        else:
            L = math.dist(a, c)
            if L < 1e-6: continue
            da = ((c[0] - a[0]) / L, (c[1] - a[1]) / L); dc = (-da[0], -da[1])
        for p, d in ((a, da), (c, dc)):
            ends.setdefault(key(p, t.GetLayer()), []).append(d)
    corners = 0
    for k, ds in ends.items():
        if len(ds) != 2: continue
        cos = -(ds[0][0] * ds[1][0] + ds[0][1] * ds[1][1])       # beide zeigen vom Stoß weg: gerade = −1
        ang = math.degrees(math.acos(max(-1.0, min(1.0, cos))))
        if ang > 1.0:
            corners += 1; errs.append(f'Ecke {ang:.0f}° bei ({k[0]:.2f},{k[1]:.2f})')
    # 3. Abstand D+ ↔ D- (Kante–Kante), Bögen als Polygonzug
    def samples(t):
        a = (mm(t.GetStart().x), mm(t.GetStart().y)); c = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        if t.GetClass() != 'PCB_ARC':
            return [a] + [(a[0] + (c[0] - a[0]) * k / 20, a[1] + (c[1] - a[1]) * k / 20) for k in range(1, 21)]
        ctr = (mm(t.GetCenter().x), mm(t.GetCenter().y)); r = math.dist(a, ctr); m = (mm(t.GetMid().x), mm(t.GetMid().y))
        a0, a1, am = (math.atan2(p[1] - ctr[1], p[0] - ctr[0]) for p in (a, c, m))
        d = (a1 - a0) % (2 * math.pi)
        if (am - a0) % (2 * math.pi) > d: d -= 2 * math.pi       # Umlaufsinn über den Mittelpunkt
        return [(ctr[0] + r * math.cos(a0 + d * k / 40), ctr[1] + r * math.sin(a0 + d * k / 40)) for k in range(41)]

    def segd(p, a, c):
        dx, dy = c[0] - a[0], c[1] - a[1]; L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
        return math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy)
    gap = 1e9
    dp = [t for t in items if t.GetClass() != 'PCB_VIA' and t.GetNetname() == 'USB_DP_C']
    dn = [t for t in items if t.GetClass() != 'PCB_VIA' and t.GetNetname() == 'USB_DN_C']
    for t1 in dp:
        if t1.GetLayer() != pcbnew.F_Cu: continue
        s1 = samples(t1)
        for t2 in dn:
            if t2.GetLayer() != pcbnew.F_Cu: continue
            s2 = samples(t2)
            for p in s1:
                for a, c in zip(s2, s2[1:]):
                    gap = min(gap, segd(p, a, c) - (mm(t1.GetWidth()) + mm(t2.GetWidth())) / 2)
    if gap < GAP_MIN - 0.005: errs.append(f'Abstand D+/D- {gap:.3f} mm < {GAP_MIN}')
    # 4. Längen (Dijkstra über das Kupfer)
    adj = {}
    def edge(u, v, w):
        adj.setdefault(u, []).append((v, w)); adj.setdefault(v, []).append((u, w))
    for t in items:
        if t.GetClass() == 'PCB_VIA':
            p = (mm(t.GetPosition().x), mm(t.GetPosition().y)); edge(key(p, pcbnew.F_Cu), key(p, pcbnew.B_Cu), VIA_LEN)
        else:
            edge(key((mm(t.GetStart().x), mm(t.GetStart().y)), t.GetLayer()),
                 key((mm(t.GetEnd().x), mm(t.GetEnd().y)), t.GetLayer()), mm(t.GetLength()))

    def dist(src, dst):
        best = {src: 0.0}; q = [(0.0, src)]
        while q:
            d, u = heapq.heappop(q)
            if u == dst: return d
            if d > best.get(u, 1e18): continue
            for v, w in adj.get(u, []):
                if d + w < best.get(v, 1e18): best[v] = d + w; heapq.heappush(q, (d + w, v))
        return None
    F = pcbnew.F_Cu
    padobj = {(f.GetReference(), p.GetNumber()): p for f in b.GetFootprints() for p in f.Pads()}

    def P(ref, n):   # Padmitte als eigener Knoten, verbunden mit allen Bahnenden im Pad
        pad = padobj[(ref, n)]; c = pads[(ref, n)]; k = ('pad', ref, n)
        for u in list(adj):
            if u[0] != 'pad' and u[2] == F and pad.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(u[0]), pcbnew.FromMM(u[1]))):
                edge(k, u, math.dist(c, u[:2]))
        return k
    tail = {'DP': dist(P('R10', '1'), P('U4', '14')), 'DN': dist(P('R9', '1'), P('U4', '13'))}
    L = {'A': {'DP': dist(P('J5', 'A6'), P('R10', '2')), 'DN': dist(P('J5', 'A7'), P('R9', '2'))},
         'B': {'DP': dist(P('J5', 'B6'), P('R10', '2')), 'DN': dist(P('J5', 'B7'), P('R9', '2'))}}
    print(f'USB-Paar: Breite {W} mm, Stoßstellen ohne Ecke (Abweichung > 1°: {corners}), kleinster Abstand D+/D- {gap:.3f} mm')
    for o, d in L.items():
        if None in d.values() or None in tail.values():
            errs.append(f'Steckerlage {o}: Weg nicht gefunden'); continue
        lp, ln = d['DP'] + tail['DP'], d['DN'] + tail['DN']
        print(f'Steckerlage {o}: D+ {lp:.3f} mm, D- {ln:.3f} mm, Unterschied {abs(lp - ln):.3f} mm')
        if abs(lp - ln) > SKEW_MAX: errs.append(f'Steckerlage {o}: Längenunterschied {abs(lp - ln):.3f} mm > {SKEW_MAX}')
    for e in errs: print('  FEHLER:', e)
    print('Ergebnis:', 'OK' if not errs else f'{len(errs)} Fehler')
    sys.stdout.flush()
    os._exit(1 if errs else 0)


if __name__ == '__main__':
    main(sys.argv[1])
