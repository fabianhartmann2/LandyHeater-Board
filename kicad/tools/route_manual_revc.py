"""Rev C – Handrouting der kritischen Pfade (Phase 3, Schritt 6), blockweise mit Begründung.

Wie tools/route_manual.py (Rev B): Leiterbahnen und Vias in der Gruppe GROUP, Kupferflächen mit Präfix ZPFX; bei
jedem Lauf entfernt und neu erzeugt (reproduzierbar). Gefüllt wird anschließend in einem eigenen Prozess.
Blöcke: A 12-V-Eingang, B Schaltregler (TI SNVSBY5B 9.5.1/9.5.2), C USB-C/ESD/Paar/VBUS (Y-03, V-07),
D Kupferfläche am LED-Stromquellentransistor Q13 (Phase 2, 7.1).
Pad-Koordinaten aus der freigegebenen Platzierung (tools/place_revc.py, mit den Routing-Anpassungen C8/C17/C18/R2/TP5).

Aufruf (KiCad-Python, Board im Projektordner): python3 tools/route_manual_revc.py LandyHeater.kicad_pcb
"""
import math
import os
import subprocess
import sys
import pcbnew

GROUP = 'Routing manuell (tools/route_manual_revc.py)'
ZPFX = 'R: '
VIA_D, VIA_DRILL = 0.6, 0.3
TRACKS, VIAS, ZONES = [], [], []


def T(net, layer, pts, w):
    TRACKS.append((net, layer, pts, w))


def V(net, x, y):
    VIAS.append((net, x, y))


def Z(name, net, layer, poly, prio=2):
    ZONES.append((name, net, layer, poly, prio))


def offset(pts, d):
    """Parallele Linie im Abstand d links der Laufrichtung (Bildschirmkoordinaten, y nach unten) mit Gehrung."""
    def nrm(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        return (dy / L, -dx / L)          # links der Laufrichtung bei y nach unten
    out = []
    for i, p in enumerate(pts):
        if i == 0: n = nrm(pts[0], pts[1]); out.append((p[0] + n[0] * d, p[1] + n[1] * d)); continue
        if i == len(pts) - 1: n = nrm(pts[-2], pts[-1]); out.append((p[0] + n[0] * d, p[1] + n[1] * d)); continue
        n1, n2 = nrm(pts[i - 1], p), nrm(p, pts[i + 1])
        mx, my = n1[0] + n2[0], n1[1] + n2[1]; ml = math.hypot(mx, my)
        cosh = (n1[0] * n2[0] + n1[1] * n2[1] + 1) / 2
        f = d / math.sqrt(cosh) if cosh > 1e-9 else d
        out.append((p[0] + mx / ml * f, p[1] + my / ml * f))
    return out


def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


ARCS = []


def fillet(pts, radii):
    """Linienzug mit Bögen statt Ecken (Radius je Innenpunkt, 0 = Ecke bleibt). Liefert (Elemente, Länge);
    Elemente ('T', Punkte) bzw. ('A', Anfang, Mitte, Ende). Bricht ab, wenn ein Bogen nicht auf die Segmente passt."""
    rs = radii if isinstance(radii, (list, tuple)) else [radii] * (len(pts) - 2)
    assert len(rs) == len(pts) - 2, (len(rs), len(pts))
    els, total, cur = [], 0.0, [pts[0]]
    for i in range(1, len(pts) - 1):
        P, Q, R_ = pts[i - 1], pts[i], pts[i + 1]
        lu, lv = math.dist(P, Q), math.dist(Q, R_)
        u = ((Q[0] - P[0]) / lu, (Q[1] - P[1]) / lu); v = ((R_[0] - Q[0]) / lv, (R_[1] - Q[1]) / lv)
        phi = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
        r = rs[i - 1]
        if phi < 1e-6 or r <= 0:
            cur.append(Q); continue
        t = r * math.tan(phi / 2)
        assert math.dist(cur[-1], Q) >= t - 1e-6 and lv >= t - 1e-6, f'Bogen r {r} passt nicht bei {Q}'
        a_ = (Q[0] - u[0] * t, Q[1] - u[1] * t); b_ = (Q[0] + v[0] * t, Q[1] + v[1] * t)
        dx, dy = v[0] - u[0], v[1] - u[1]; dl = math.hypot(dx, dy)
        c_ = (Q[0] + dx / dl * r / math.cos(phi / 2), Q[1] + dy / dl * r / math.cos(phi / 2))
        k = math.dist(Q, c_); m_ = (c_[0] + (Q[0] - c_[0]) / k * r, c_[1] + (Q[1] - c_[1]) / k * r)
        cur.append(a_); els.append(('T', cur)); total += length(cur)
        els.append(('A', a_, m_, b_)); total += r * phi
        cur = [b_]
    cur.append(pts[-1]); els.append(('T', cur)); total += length(cur)
    return els, total


def RT(net, layer, pts, w, radii):
    """Bahnzug mit Bögen (fillet) anlegen; gibt die Länge zurück."""
    els, total = fillet(pts, radii)
    for e in els:
        if e[0] == 'T': T(net, layer, e[1], w)
        else: ARCS.append((net, layer, e[1], e[2], e[3], w))
    return total


def pair_radii(pts, radii, d):
    """Radien der Parallelbahn links der Laufrichtung (Abstand d) für konzentrische Bögen."""
    out = []
    for i in range(1, len(pts) - 1):
        P, Q, R_ = pts[i - 1], pts[i], pts[i + 1]
        cr = (Q[0] - P[0]) * (R_[1] - Q[1]) - (Q[1] - P[1]) * (R_[0] - Q[0])
        out.append(radii[i - 1] + d if cr > 0 else radii[i - 1] - d)   # cr > 0: Rechtskurve, links außen
    return out


def solve(f, a, b):
    """Nullstelle von f in [a, b] (Bisektion)."""
    fa = f(a); assert fa * f(b) <= 0, 'kein Vorzeichenwechsel'
    for _ in range(60):
        m = (a + b) / 2
        if (f(m) > 0) == (fa > 0): a, fa = m, f(m)
        else: b = m
    return round((a + b) / 2, 3)


F, B = pcbnew.F_Cu, pcbnew.B_Cu
GND, VIN, V33 = 'GND', 'VIN_SYS', '3V3_CORE'

# =============================================================================================
# A) 12-V-Eingang: J1 → D1 (TVS direkt am Steckerpin, Y-06) → D2 → 12V_PROT (C26, FB1) → VIN_SYS
# =============================================================================================
BATT, P12 = '/Versorgung/BATT_12V_IN', '12V_PROT'
Z('BATT', BATT, F, [(111.95, 133.5), (118.4, 133.5), (118.4, 137.35), (114.1, 137.35), (114.1, 138.6), (111.95, 138.6)])
V(BATT, 115.4, 136.6); T(BATT, B, [(115.4, 136.6), (114.6, 136.0)], 0.3)                         # TP1 (Unterseite)
Z('12V_PROT', P12, F, [(113.95, 128.1), (118.35, 128.1), (118.35, 133.2), (113.95, 133.2)])
V(P12, 115.2, 131.6); T(P12, B, [(115.2, 131.6), (114.6, 132.0)], 0.3)                            # TP2 (Unterseite)
# TVS- und Stecker-GND: kurzer Weg D1.1 → J1.2, zwei Vias zu L2
V(GND, 109.0, 137.05); V(GND, 110.5, 137.25)
T(GND, F, [(109.25, 136.0), (109.0, 137.05), (110.5, 137.25), (110.5, 138.0)], 0.6)
V(GND, 111.8, 130.6); T(GND, F, [(111.83, 129.9), (111.8, 130.6)], 0.4)                           # C26.2
for x in (102.2, 103.6):
    V(GND, x, 130.6); T(GND, F, [(x, 129.7), (x, 130.6)], 0.6)                                    # C1.2
V(GND, 110.6, 131.4); T(GND, B, [(110.6, 131.4), (110.0, 132.0)], 0.3)                            # TP7 (Unterseite)

# =============================================================================================
# B) Schaltregler U3 LMR43610 (TI SNVSBY5B 9.5.1, Beispiel 9.5.2)
#    VIN links (C7 100 nF direkt, C6/C28 daneben), GND oben links mit Vias neben den Kondensatoren,
#    SW-Knoten U3.5 → C9.1 → L1.1 so klein wie möglich, BOOT/VCC 0,15 mm kurz, VOUT (Pin 8) mit eigenem Via
#    direkt zur L3-3V3-Fläche (nicht neben SW), Ausgang L1.2 + COUT als Fläche mit Vias zu L3.
# =============================================================================================
Z('VIN Buck', VIN, F, [(102.4, 119.95), (110.6, 119.95), (110.6, 121.3), (114.1, 121.3), (114.1, 124.5), (118.25, 124.5),
                       (118.25, 127.85), (110.6, 127.85), (110.6, 130.0), (106.3, 130.0), (106.3, 122.3), (102.4, 122.3)], 3)
for x, y in ((104.9, 122.0), (107.6, 122.3), (108.6, 125.0), (112.0, 124.0), (116.6, 126.0)):
    V(VIN, x, y)
V(VIN, 106.9, 124.0); T(VIN, B, [(106.9, 124.0), (106.0, 124.0)], 0.3)                            # TP3 (Unterseite)
Z('GND Buck', GND, F, [(102.4, 116.9), (108.2, 116.9), (108.2, 113.3), (121.4, 113.3), (121.4, 116.4), (111.35, 116.4),
                       (111.35, 119.75), (102.4, 119.75)], 2)
for x, y in ((110.9, 117.55), (104.9, 117.1), (107.6, 117.1), (111.4, 114.4), (115.45, 113.8), (117.9, 113.8), (120.35, 113.8)):
    V(GND, x, y)
Z('SW', '/Versorgung/SW_BUCK', F, [(111.45, 120.45), (114.5, 120.45), (114.5, 119.9), (116.0, 119.9), (116.0, 124.1),
                                   (114.5, 124.1), (114.5, 121.6), (111.45, 121.6)], 4)
T('Net-(U3-BOOT)', F, [(113.4, 119.42), (113.1, 119.76), (111.97, 119.76)], 0.15)
T('Net-(U3-VCC)', F, [(111.95, 116.7), (112.62, 117.37), (112.62, 119.26), (111.97, 119.26)], 0.15)
T(V33, F, [(111.89, 118.4), (111.9, 117.75)], 0.3); V(V33, 111.9, 117.75)                         # VOUT → L3
Z('3V3 Buck', V33, F, [(114.3, 117.55), (121.4, 117.55), (121.4, 126.45), (118.1, 126.45), (118.1, 119.75), (114.3, 119.75)], 3)
for x, y in ((117.1, 119.3), (120.9, 120.5), (120.9, 123.5)):
    V(V33, x, y)
T(V33, F, [(109.45, 114.12), (109.45, 113.0)], 0.3); V(V33, 109.45, 113.0)                         # C30.1 (3V3 oben)
T(VIN, F, [(110.03, 119.76), (110.11, 120.41)], 0.25)                                               # U3.3 (Innenpin) an U3.4
T(V33, B, [(117.1, 119.3), (117.1, 120.5)], 0.3)                                                   # TP4 (Unterseite)

# =============================================================================================
# C) USB-C J5, ESD U1 (SRV05-4, Durchfluss), CC, Paar zum Modul (Y-03), VBUS-Pfad mit Dämpfung (V-07)
#    Paar 0,27/0,15 mm = 90 Ω differenziell (Feldlöser sim/usb_impedanz.py für JLC04161H-7628 mit Lötstopplack;
#    die früheren 0,24 mm ergaben 94 Ω). Alle Richtungswechsel als Bögen, im gekoppelten Abschnitt konzentrisch.
#    D+ (B6/A6) über eine Schleife hinter den Padenden verbunden, D- (A7/B7) mit einer L4-Brücke – die einzige
#    Kreuzung, die das Steckerpinout erzwingt. Längenausgleich (Hülse je Via 1,585 mm = Lagenaufbau L1–L4):
#    Steckerlage A (A6/A7) und B (B6/B7) jeweils D+ = D- vom Steckerpad bis zum Modulpad (USB_LEN unten).
# =============================================================================================
DP, DN, UW, UPITCH = 'USB_DP_C', 'USB_DN_C', 0.27, 0.42
VB = '/Versorgung/USB_VBUS'
VIA_LEN = 0.035 + 0.2104 + 0.0152 + 1.065 + 0.0152 + 0.2104 + 0.035
T(GND, F, [(172.12, 124.8), (172.12, 124.0)], 0.4); T(GND, F, [(172.12, 131.2), (172.12, 132.0)], 0.4)
# D-: Hauptzweig A7 → Landevia; B7 über L4 dorthin
L_A7 = RT(DN, F, [(172.12, 127.75), (170.6, 127.75), (170.3, 127.45), (169.55, 127.45)], UW, 0.5)   # waagrecht ins Via
V(DN, 169.55, 127.45)
L_B7 = RT(DN, F, [(172.12, 128.75), (170.0, 128.75), (169.55, 129.0)], UW, 0.5); V(DN, 169.55, 129.0)
L_BR = RT(DN, B, [(169.55, 129.0), (169.55, 127.45)], UW, 0)
# D+: B6 → A6 über eine Schleife hinter den Padenden; ihre Tiefe gleicht den L4-Umweg von B7 (inkl. 2 Hülsen) aus
L_LOOP_NEED = L_B7 + L_BR + 2 * VIA_LEN - L_A7
_loop = lambda xl: fillet([(172.12, 127.25), (xl, 127.25), (xl, 128.25), (172.12, 128.25)], 0.3)[1]
XL = solve(lambda xl: _loop(xl) - L_LOOP_NEED, 172.8, 176.0)
L_LOOP = RT(DP, F, [(172.12, 127.25), (XL, 127.25), (XL, 128.25), (172.12, 128.25)], UW, 0.3)
# D-: Landevia → U1 IO3 (Pad 4, Einlauf im Pad) → nach oben mit Ausgleichsbucht (Höhe AMP, gelöst auf D+ = D-),
# Paar nach Westen, Sprung auf y 123,6, zu R9.2
DN_PAIR = [(167.95, 124.85), (162.6, 124.85), (161.35, 123.6), (150.6, 123.6), (150.6, 118.83), (149.78, 118.83)]
DN_PAIR_R = [1.0, 1.0, 0.4, 0.4]
_dn = lambda amp: ([(169.55, 127.45), (167.95, 127.45), (167.95, 126.1), (167.95 + amp, 126.1), (167.95 + amp, 125.6),
                    (167.95, 125.6)] + DN_PAIR, [0.3, 0.2, 0.2, 0.2, 0.2, 0.5] + DN_PAIR_R)
# D+: A6 → zwischen den U1-Pinreihen zu IO1 (Pad 1, Wende im Pad) → links hoch, ab x 165,3 gekoppelt (links der
# D--Laufrichtung, Abstand UPITCH, Radien konzentrisch: Außenbogen r + Abstand, Innenbogen r − Abstand)
_o = offset(DN_PAIR[:5], UPITCH)
_rc = pair_radii(DN_PAIR[:5], DN_PAIR_R[:3], UPITCH)
DP_PTS = [(172.12, 128.25), (169.2, 128.25), (168.9, 127.95), (166.05, 127.95), (166.05, 129.14), (165.3, 129.14),
          (165.3, _o[1][1])] + _o[1:4] + [(_o[3][0], 120.4), (149.78, 120.4)]
DP_R = [0.5, 0.5, 0.3, 0.3, 0.3, 0.4] + _rc + [0.4]
L_DP = RT(DP, F, DP_PTS, UW, DP_R)
L_DPR = RT('Net-(U4-USB_D+)', F, [(151.43, 120.4), (151.8, 120.4), (152.1, 120.1), (153.25, 120.1)], UW, 0.5)
L_DNR = RT('Net-(U4-USB_D-)', F, [(151.43, 118.83), (153.25, 118.83)], UW, 0)
AMP = solve(lambda a: L_A7 + fillet(*_dn(a))[1] + L_DNR - (L_DP + L_DPR), 0.4, 1.2)
L_DN = RT(DN, F, _dn(AMP)[0], UW, _dn(AMP)[1])
T(DN, F, [(164.43, 124.85), (164.43, 124.2)], UW)                                                  # C17.1 (DNP) am Paar
T(GND, F, [(165.97, 123.8), (166.6, 123.0), (167.4, 123.0)], 0.3); T(GND, F, [(168.62, 123.8), (167.4, 123.0)], 0.3)
V(GND, 167.4, 123.0)                                                                                 # C17.2, R2.2
T(GND, F, [(163.7, 127.77), (163.7, 128.4)], 0.3); V(GND, 163.7, 128.4)                             # C18.2 (DNP)
T(DP, F, [(163.7, _o[1][1]), (163.7, 125.77)], UW)                                                # C18.1 (DNP): Pad am Paar
T(V33, F, [(167.0, 126.2), (167.0, 125.6)], 0.25); V(V33, 167.0, 125.6)                             # U1 VP → L3
T(GND, F, [(167.0, 129.8), (167.0, 130.5)], 0.3); V(GND, 167.0, 130.5)                              # U1 GND
T(GND, F, [(168.62, 131.0), (167.75, 132.0), (168.62, 133.0)], 0.3); V(GND, 167.75, 132.0)          # R1.2, C2.2
USB_LEN = {'A: D+ (A6)': L_DP + L_DPR, 'A: D- (A7)': L_A7 + L_DN + L_DNR,
           'B: D+ (B6)': L_LOOP + L_DP + L_DPR, 'B: D- (B7)': L_B7 + VIA_LEN + L_BR + VIA_LEN + L_DN + L_DNR}
# CC1/CC2 zu R1/R2
T('/Versorgung/CC1', F, [(171.54, 129.25), (170.3, 129.25), (170.3, 130.6)], 0.2)
T('/Versorgung/CC2', F, [(171.54, 126.25), (170.6, 126.25), (170.28, 125.93), (170.28, 124.2)], 0.2)
# VBUS: obere Pads (A9/B4) und untere (A4/B9) je mit einem Via, verbunden über B.Cu; dort weiter zu C2/R47, Q2, R5, TP5
T(VB, F, [(171.54, 125.6), (171.0, 125.6)], 0.4); V(VB, 171.0, 125.6)
T(VB, F, [(171.54, 130.4), (171.0, 130.0)], 0.3); V(VB, 171.0, 130.0)
T(VB, B, [(171.0, 125.6), (171.0, 130.0), (171.0, 136.1)], 0.4)          # endet vor der L3-Teilung (Y-03)
V(VB, 171.0, 133.85); T(VB, F, [(170.18, 133.0), (171.0, 133.85), (170.22, 134.65)], 0.4)           # C2.1, R47.1
T(VB, B, [(171.0, 136.1), (167.6, 135.6)], 0.4); V(VB, 167.6, 135.6)
T(VB, F, [(167.6, 135.6), (166.54, 134.6)], 0.4)                                                     # → Q2-Drain
T(VB, B, [(171.0, 136.1), (172.8, 136.5)], 0.3)                                                      # TP5 (Unterseite)
T('Net-(C32-Pad1)', F, [(168.57, 135.12), (169.3, 135.85), (169.5, 136.3)], 0.3)                    # R47 → C32
T(GND, F, [(169.1, 139.28), (168.6, 139.3)], 0.4); V(GND, 168.6, 139.3)                              # C32.2
# Rückstromsperre: Sources Q2/Q3 kurz und breit; Q3-Drain → VBUS_PROT (C5, C4, TP6, D4)
T('Net-(Q2-S)', F, [(164.66, 135.55), (162.44, 135.55)], 0.4)
VP = 'VBUS_PROT'
T(VP, F, [(160.56, 136.5), (160.0, 136.0), (160.0, 133.4)], 0.4)
T(VP, F, [(160.56, 136.5), (160.4, 137.0), (160.4, 138.78)], 0.3)
T(VP, F, [(160.4, 137.4), (159.4, 137.7)], 0.3); V(VP, 159.4, 137.7)
T(VP, B, [(159.4, 137.7), (159.4, 141.0), (163.4, 145.0), (164.3, 145.0)], 0.4); V(VP, 164.3, 145.0)
T(VP, F, [(164.3, 145.0), (163.35, 145.0)], 0.4)
T(VP, B, [(159.4, 137.7), (159.5, 134.0)], 0.3)                                                   # TP6 (Unterseite)
# D4-Kathode (VIN_SYS) mit zwei Vias zur L3-VIN-Fläche (Band unter den Steckern)
T(VIN, F, [(160.05, 145.0), (158.9, 145.0)], 0.5); T(VIN, F, [(160.05, 145.0), (160.05, 146.3)], 0.5)
V(VIN, 158.9, 145.0); V(VIN, 160.05, 146.3)

# =============================================================================================
# D) Q13 (MMBT5401, Ring-LED-Stromquelle): Kupferfläche am Kollektor (LED_CC_PLUS) auf L1 bis J4.3 und auf L4
#    unter Z10, verbunden über Vias – gesamt ≥ 1 cm² (Phase 2, 7.1: Tj bei Kurzschluss im LED-Kabel)
# =============================================================================================
LED = '/Taster und Anzeige/LED_CC_PLUS'
Z('LED Q13 L1', LED, F, [(139.55, 131.9), (142.55, 131.9), (142.55, 138.6), (139.55, 138.6)], 3)
Z('LED Q13 L4', LED, B, [(137.2, 128.0), (147.2, 128.0), (147.2, 137.3), (137.2, 137.3)], 3)
for x, y in ((141.0, 133.6), (142.0, 133.6), (141.0, 135.3), (142.0, 135.3), (141.0, 137.0)):
    V(LED, x, y)
T(GND, F, [(143.6, 134.6), (142.95, 134.6)], 0.25); V(GND, 142.95, 134.6)                         # U13.2 (GND-Mittelpin)
# Vias über Leiterbahnen am Kollektor verankert (sonst übernimmt ein Via ohne Bahn beim Füllen ein fremdes Netz)
T(LED, F, [(140.2, 132.54), (141.0, 133.6), (142.0, 133.6), (142.0, 135.3), (141.0, 135.3), (141.0, 137.0)], 0.6)
T(LED, F, [(141.0, 133.6), (141.0, 135.3)], 0.6)


def main(path):
    b = pcbnew.LoadBoard(path); fm = pcbnew.FromMM
    P = lambda x, y: pcbnew.VECTOR2I(fm(x), fm(y))
    old_z = [z for z in b.Zones() if z.GetZoneName().startswith(ZPFX)]
    old_g = [g for g in b.Groups() if g.GetName() == GROUP]
    old_i = [it for g in old_g for it in g.GetItems()]
    for it in old_i + old_z + old_g:
        b.Remove(it)
    grp = pcbnew.PCB_GROUP(b); grp.SetName(GROUP); b.Add(grp)
    def net(n):
        nn = b.FindNet(n)
        if nn is None: print('Netz fehlt:', n); sys.stdout.flush(); os._exit(1)
        return nn
    for n, layer, pts, w in TRACKS:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(fm(w)); t.SetLayer(layer)
            t.SetNet(net(n)); b.Add(t); grp.AddItem(t)
    for n, layer, (x1, y1), (xm, ym), (x2, y2), w in ARCS:
        t = pcbnew.PCB_ARC(b); t.SetStart(P(x1, y1)); t.SetMid(P(xm, ym)); t.SetEnd(P(x2, y2)); t.SetWidth(fm(w))
        t.SetLayer(layer); t.SetNet(net(n)); b.Add(t); grp.AddItem(t)
    for n, x, y in VIAS:
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(fm(VIA_D)); v.SetDrill(fm(VIA_DRILL)); v.SetNet(net(n))
        b.Add(v); grp.AddItem(v)
    for name, n, layer, poly, prio in ZONES:
        z = pcbnew.ZONE(b); z.SetZoneName(ZPFX + name); z.SetLayer(layer); z.SetNet(net(n)); z.SetAssignedPriority(prio)
        z.SetLocalClearance(fm(0.2)); z.SetMinThickness(fm(0.2)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
        for x, y in poly: ps.Append(fm(x), fm(y))
        z.SetOutline(ps); ps.thisown = 0
        b.Add(z)
    b.Save(path)
    print(f'manuell: {len(TRACKS)} Bahnzüge, {len(ARCS)} Bögen, {len(VIAS)} Vias, {len(ZONES)} Flächen; D+-Schleife bis x {XL}, '
          f'D--Ausgleichsbucht {AMP} mm',
          flush=True)
    print('USB-Längen Steckerpad → Modulpad (Vias mit Hülse):', ', '.join(f'{k} {v:.3f} mm' for k, v in USB_LEN.items()),
          flush=True)
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, os.path.join(here, 'zones.py'), path, '--fill-stage'], check=True)
    os._exit(0)


if __name__ == '__main__':
    main(sys.argv[1])
