"""Rev C – Nacharbeit nach Freerouting (Phase 3, Schritt 6.6): restliche Verbindungen von Hand bzw. aus dem
Labyrinth-Router (tools/maze_route.py), gezielte Korrekturen an Freerouting-Bahnen.
Reihenfolge: place_revc → route_manual_revc → route_planevias → freeroute → route_finish_revc → zones --fill-all.

- T/V wie in route_manual_revc.py; alle Elemente in der Gruppe GROUP (bei jedem Lauf neu).
- DROP: Freerouting-Segmente bzw. Flächenvias, die einer Handverbindung im Weg sind (Netz, Punkt auf dem Segment);
  sie werden aus der Freerouting- bzw. Flächenvia-Gruppe gelöscht. Danach Innenlagen füllen.

Aufruf (KiCad-Python, Board im Projektordner): python3 tools/route_finish_revc.py LandyHeater.kicad_pcb
"""
import math
import os
import subprocess
import sys
import pcbnew

GROUP = 'Nacharbeit (tools/route_finish_revc.py)'
FR_GROUP = 'Freerouting (tools/freeroute.py)'
PV_GROUP = 'Flächenvias (tools/route_planevias.py)'
VIA_D, VIA_DRILL = 0.6, 0.3
F, B = pcbnew.F_Cu, pcbnew.B_Cu
TRACKS, VIAS, DROP = [], [], []


def T(net, layer, pts, w=0.2):
    TRACKS.append((net, layer, pts, w))


def V(net, x, y):
    VIAS.append((net, x, y))


def D(net, x, y):
    """Freerouting- oder Flächenvia-Segment/-Via des Netzes, das durch (x, y) geht, entfernen."""
    DROP.append((net, x, y))


SDA, PWM, SEN = '/ESP32 und RTC/I2C_SDA', 'BUTTON_LED_PWM', 'SENSOR_EN'
TX, RX, OE, QB = 'AUTOTERM_TX_3V3', 'AUTOTERM_RX_3V3', 'AUTOTERM_OE', 'Net-(Q13-B)'

# ---------------------------------------------------------------------------------------------
# Linke Modulseite (U4.10–12, AUTOTERM TX/RX/OE): je ein Via in der 2-mm-Gasse zwischen Padreihe und C19/R9,
# Weiterführung auf L4 nach Westen (Labyrinth-Router, unten). Dafür I2C_SDA (U4.8) weiter links an den Pads vorbei:
# senkrecht bei x 151,0 statt 152,2, wieder zwischen den C19-Pads hindurch zu U6.5 (Freerouting-Strecke ersetzt).
# ---------------------------------------------------------------------------------------------
D(SDA, 152.2, 113.5); D(SDA, 151.4, 115.15)
T(SDA, F, [(152.2, 112.48), (151.4, 112.48), (151.0, 112.88), (151.0, 115.55), (150.55, 116.0)])
for net, y in ((TX, 115.02), (RX, 116.29), (OE, 117.56)):
    T(net, F, [(153.25, y), (151.75, y)]); V(net, 151.75, y)

# ---------------------------------------------------------------------------------------------
# Untere Modulseite: Gasse zwischen Padreihe (Unterkante y 122,1) und USB-Paar (D− Oberkante y 123,48).
# VBUS_PROT (Freerouting, 0,4 mm auf L4 diagonal unter der linken Modulhälfte) blockierte U4.10–12 und U4.18;
# entfernt und neu geführt (Labyrinth-Router, zuletzt). BUTTON_LED_PWM (U4.18) mit Via direkt unter dem Pad,
# auf L4 bei y 123,47 parallel zu BUTTON_N nach Westen zum vorhandenen Via an R24/TP27.
# SENSOR_EN (U4.22) mit Via unter dem Pad, auf L4 östlich am 1-Wire-Via vorbei nach Süden, bei y 127,6 nach Westen
# zum Via auf der vorhandenen R19–Q12-Bahn.
# ---------------------------------------------------------------------------------------------
for x, y in ((131.7, 113.43), (140.0, 114.66), (154.8, 118.7), (158.93, 124.0), (159.86, 127.02), (160.79, 127.95)):
    D('VBUS_PROT', x, y)
# VBUS_PROT → R27 (Diagnose, oben links) neu: L4 bei y 112,0 (zwischen VBAT-Via und GND-Via 146,68/112,82) unter dem
# Modul nach Osten, links an den durchkontaktierten Mittelpad-Vias von U4 (x ≥ 158,8, y ≤ 113,0) vorbei, bei x 159,75
# nach Süden unter dem USB-Paar hindurch, Via oberhalb der SENSOR_EN-Bahn, auf L1 zu C5.
T('VBUS_PROT', B, [(130.48, 112.21), (130.69, 112.0), (157.5, 112.0), (159.75, 114.25), (159.75, 126.05), (160.0, 126.3)], 0.4)
V('VBUS_PROT', 160.0, 126.3)
T('VBUS_PROT', F, [(160.0, 126.3), (160.79, 127.09), (160.79, 131.63)], 0.4)     # ersetzt Freerouting-Via und -Bahn
T(PWM, F, [(158.82, 121.35), (158.82, 122.8)]); V(PWM, 158.82, 122.8)
T(PWM, B, [(158.82, 122.8), (158.15, 123.47), (148.75, 123.47), (148.05, 124.17)])
T(SEN, F, [(163.91, 121.35), (163.91, 122.8)]); V(SEN, 163.91, 122.8)
T(SEN, B, [(163.91, 122.8), (163.91, 126.9), (163.21, 127.6), (149.47, 127.6), (148.57, 128.5)]); V(SEN, 148.57, 128.5)

# ---------------------------------------------------------------------------------------------
# Q13-Basis (R44.2/Q14.3 ↔ Q13.1/R45.1): auf L1 durch die VIN-Pads von Q14/R44 gesperrt, daher über L4 am rechten
# Rand der Q13-Wärmefläche (L4-Fläche bleibt über ihren unteren Teil zusammenhängend).
# ---------------------------------------------------------------------------------------------
T(QB, F, [(142.9, 126.6), (142.7, 126.4), (140.5, 126.4), (140.2, 126.66)])      # R44.2 ↔ Q14.3 (Start im Pad, kein spitzer Winkel)
T(QB, F, [(143.2, 126.78), (143.2, 125.7)]); V(QB, 143.2, 125.7)
T(QB, B, [(143.2, 125.7), (143.8, 126.3), (143.8, 131.12), (144.4, 131.72)]); V(QB, 144.4, 131.72)
T(QB, F, [(143.2, 131.72), (144.4, 131.72)])

# ---------------------------------------------------------------------------------------------
# I2C_SCL (U4.9): Freerouting führte L1 unter dem Modulkörper und setzte dort ein Via (check_routing). Neu: Via in der
# Spalte links der Pads (über TX), auf L4 unter der Padreihe nach unten (östlich der TX/RX/OE-Vias und der RX-Schleife)
# und bei y 121,51 nach Westen zum vorhandenen Via an U6.6.
# ---------------------------------------------------------------------------------------------
SCL = '/ESP32 und RTC/I2C_SCL'
for x, y in ((153.8, 113.75), (154.6, 114.06), (154.99, 117.0), (154.99, 119.91), (154.2, 120.7), (151.0, 121.51)):
    D(SCL, x, y)
T(SCL, F, [(153.25, 113.75), (151.75, 113.75)]); V(SCL, 151.75, 113.75)
T(SCL, B, [(151.75, 113.75), (153.3, 115.3), (153.3, 119.96), (151.75, 121.51), (148.4, 121.51)])

# ---------------------------------------------------------------------------------------------
# Freerouting-Abschnitte, die check_routing verletzen, werden entfernt und vom Labyrinth-Router neu geführt:
#   Y-03 (L4 über der L3-Teilung y 137,6): 1WIRE_DQ_C → TP22, 3V3_SENSOR_SW → TP23, CTRL_TX J2.3 → TP17;
#   Vias (nicht GND) unter der Knopfzelle: RTC_VDD (D5/D6 ↔ U6.8/C19), VBAT (BT1-Kontakte);
#   Via unter dem Modulkörper: RXD0 (U4.36 → TP11). USB_VBUS → R5.1 kommt über L1 (route_manual_revc endet vor y 137,6).
# ---------------------------------------------------------------------------------------------
for net, pts in (('/AUTOTERM und 1-Wire/1WIRE_DQ_C', ((153.9, 139.07), (153.3, 138.0), (153.4, 137.1))),
                 ('/AUTOTERM und 1-Wire/3V3_SENSOR_SW', ((157.5, 137.5), (157.0, 138.5))),
                 ('/AUTOTERM und 1-Wire/CTRL_TX', ((124.0, 138.3), (124.14, 137.62), (124.9, 137.0))),
                 ('Net-(U4-RXD0)', ((170.2, 108.67), (169.3, 108.27), (168.91, 106.0), (168.91, 104.33), (169.4, 104.33),
                                    (170.4, 103.8))),
                 ('/ESP32 und RTC/RTC_VDD', ((134.06, 113.19), (134.37, 113.5), (140.0, 113.81), (145.77, 113.81),
                                             (146.1, 113.81), (133.6, 113.66))),
                 ('/ESP32 und RTC/VBAT', ((128.12, 110.83), (127.83, 110.54), (128.3, 111.02), (132.0, 111.21),
                                          (135.8, 111.21), (136.6, 112.0), (127.45, 110.25), (127.35, 108.7)))):
    for x, y in pts:
        D(net, x, y)

# ---------------------------------------------------------------------------------------------
# LED-Stromquelle (R43.1, Q14.2, R44.1; VIN_SYS, ≈ 11 mA): keine L3-Insel mehr (tools/zones.py, Y-03) – ihre
# Flächenvias entfallen, Versorgung über L1 (unten).
# ---------------------------------------------------------------------------------------------
for x, y in ((137.23, 123.17), (140.45, 127.9), (142.33, 127.92)):
    D('VIN_SYS', x, y)

# >>> maze_route.py
# Labyrinth-Router (tools/maze_route.py, Reihenfolge AUTOTERM_OE, _TX, _RX zuerst), Ausgabe unverändert übernommen
# AUTOTERM_OE: 160 Zellen, 0 Vias
T('AUTOTERM_OE', B, [(151.60, 117.80), (151.20, 118.20), (138.10, 118.20), (136.30, 120.00), (135.70, 120.00)], 0.2)
# AUTOTERM_TX_3V3: 296 Zellen, 1 Vias
T('AUTOTERM_TX_3V3', F, [(126.40, 120.70), (126.80, 120.30)], 0.2)
T('AUTOTERM_TX_3V3', B, [(126.80, 120.30), (126.80, 116.00), (127.40, 115.40), (151.20, 115.40), (151.50, 115.10)], 0.2)
V('AUTOTERM_TX_3V3', 126.80, 120.30)
# AUTOTERM_RX_3V3: 255 Zellen, 0 Vias
T('AUTOTERM_RX_3V3', B, [(128.40, 127.70), (131.10, 127.70), (138.00, 120.80), (140.60, 120.80), (142.80, 118.60), (151.70, 118.60), (152.40, 117.90), (152.40, 117.00), (151.90, 116.50)], 0.2)
# /ESP32 und RTC/EN: 18 Zellen, 1 Vias
T('/ESP32 und RTC/EN', B, [(147.60, 103.60), (148.80, 102.40)], 0.2)
T('/ESP32 und RTC/EN', F, [(148.80, 102.40), (149.20, 102.00)], 0.2)
V('/ESP32 und RTC/EN', 148.80, 102.40)
# /ESP32 und RTC/EN: 209 Zellen, 0 Vias
T('/ESP32 und RTC/EN', B, [(172.60, 113.80), (166.40, 107.60), (151.80, 107.60)], 0.2)
# Net-(Q15-G): 244 Zellen, 2 Vias
T('Net-(Q15-G)', F, [(138.70, 136.60), (138.70, 140.50), (136.30, 140.50), (136.30, 136.20), (134.90, 134.80), (134.90, 129.00)], 0.2)
T('Net-(Q15-G)', B, [(134.90, 129.00), (138.60, 125.30), (138.60, 124.30)], 0.2)
T('Net-(Q15-G)', F, [(138.60, 124.30), (140.20, 122.70)], 0.2)
V('Net-(Q15-G)', 134.90, 129.00)
V('Net-(Q15-G)', 138.60, 124.30)
# /ESP32 und RTC/BOOT_N: 5 Zellen, 0 Vias
T('/ESP32 und RTC/BOOT_N', F, [(173.50, 120.70), (173.90, 121.10)], 0.2)
# /ESP32 und RTC/BOOT_N: 30 Zellen, 1 Vias
T('/ESP32 und RTC/BOOT_N', F, [(178.30, 119.80), (177.10, 121.00)], 0.2)
T('/ESP32 und RTC/BOOT_N', B, [(177.10, 121.00), (175.50, 121.00)], 0.2)
V('/ESP32 und RTC/BOOT_N', 177.10, 121.00)
# Net-(Q9-G): 47 Zellen, 2 Vias
T('Net-(Q9-G)', F, [(122.30, 128.80), (122.70, 129.20)], 0.2)
T('Net-(Q9-G)', B, [(122.70, 129.20), (126.20, 129.20)], 0.2)
T('Net-(Q9-G)', F, [(126.20, 129.20), (126.70, 129.20)], 0.2)
V('Net-(Q9-G)', 122.70, 129.20)
V('Net-(Q9-G)', 126.20, 129.20)
# Net-(Q10-S): 8 Zellen, 0 Vias
T('Net-(Q10-S)', F, [(154.40, 124.90), (153.70, 124.90)], 0.2)
# STATUS_LED_1: 31 Zellen, 0 Vias
T('STATUS_LED_1', F, [(152.50, 107.80), (152.30, 107.80), (151.90, 108.20), (149.50, 108.20)], 0.2)
# DIAG_RUN: 329 Zellen, 1 Vias
T('DIAG_RUN', F, [(152.50, 110.20), (151.90, 110.80)], 0.2)
T('DIAG_RUN', B, [(151.90, 110.80), (136.40, 110.80), (135.80, 110.20), (122.50, 110.20), (122.30, 110.40), (120.00, 110.40), (119.80, 110.20)], 0.2)
V('DIAG_RUN', 151.90, 110.80)
# /ESP32 und RTC/RTC_INT_N: 26 Zellen, 0 Vias
T('/ESP32 und RTC/RTC_INT_N', F, [(143.80, 117.90), (146.30, 120.40)], 0.2)
# /ESP32 und RTC/RTC_INT_N: 121 Zellen, 2 Vias
T('/ESP32 und RTC/RTC_INT_N', F, [(152.50, 111.60), (151.60, 111.60), (150.10, 113.10)], 0.2)
T('/ESP32 und RTC/RTC_INT_N', B, [(150.10, 113.10), (148.00, 113.10), (146.30, 114.80)], 0.2)
T('/ESP32 und RTC/RTC_INT_N', F, [(146.30, 114.80), (146.00, 115.10), (146.00, 120.10), (146.30, 120.40)], 0.2)
V('/ESP32 und RTC/RTC_INT_N', 150.10, 113.10)
V('/ESP32 und RTC/RTC_INT_N', 146.30, 114.80)
# BUTTON_N: 13 Zellen, 1 Vias
T('BUTTON_N', F, [(147.40, 131.60), (147.80, 132.00), (147.80, 132.20)], 0.2)
T('BUTTON_N', B, [(147.80, 132.20), (147.80, 131.70)], 0.2)
V('BUTTON_N', 147.80, 132.20)
# 12V_PROT: 194 Zellen, 2 Vias
T('12V_PROT', F, [(114.00, 128.40), (113.80, 128.40)], 0.2)
T('12V_PROT', B, [(113.80, 128.40), (113.80, 114.20), (111.80, 112.20)], 0.2)
T('12V_PROT', F, [(111.80, 112.20), (111.80, 109.50)], 0.2)
V('12V_PROT', 113.80, 128.40)
V('12V_PROT', 111.80, 112.20)
# Net-(Q12-D): 53 Zellen, 2 Vias
T('Net-(Q12-D)', F, [(149.50, 132.80), (150.10, 132.20)], 0.2)
T('Net-(Q12-D)', B, [(150.10, 132.20), (151.60, 130.70), (151.60, 128.60)], 0.2)
T('Net-(Q12-D)', F, [(151.60, 128.60), (152.40, 127.80)], 0.2)
V('Net-(Q12-D)', 150.10, 132.20)
V('Net-(Q12-D)', 151.60, 128.60)
# /Taster und Anzeige/DIAG_K: 45 Zellen, 1 Vias
T('/Taster und Anzeige/DIAG_K', B, [(115.20, 112.40), (115.20, 112.10), (115.80, 111.50), (118.20, 111.50)], 0.2)
T('/Taster und Anzeige/DIAG_K', F, [(118.20, 111.50), (118.20, 111.90), (118.80, 112.50)], 0.2)
V('/Taster und Anzeige/DIAG_K', 118.20, 111.50)
# VIN_SYS der LED-Stromquelle (Labyrinth-Router mit Y-03-Sperrband, nach Wegfall der L3-Insel)
# VIN_SYS: 42 Zellen, 2 Vias
T('VIN_SYS', F, [(138.00, 124.30), (138.00, 124.70), (138.20, 124.90), (138.60, 124.90), (139.30, 125.60)], 0.2)
T('VIN_SYS', B, [(139.30, 125.60), (141.00, 127.30)], 0.2)
T('VIN_SYS', F, [(141.00, 127.30), (141.00, 127.80)], 0.2)
V('VIN_SYS', 139.30, 125.60)
V('VIN_SYS', 141.00, 127.30)
# VIN_SYS: 228 Zellen, 2 Vias
T('VIN_SYS', F, [(137.30, 123.60), (137.30, 123.10)], 0.2)
T('VIN_SYS', B, [(137.30, 123.10), (132.00, 128.40), (123.10, 128.40), (121.50, 126.80), (121.50, 126.30), (117.90, 122.70), (117.60, 122.70)], 0.2)
T('VIN_SYS', F, [(117.60, 122.70), (117.60, 124.50)], 0.2)
V('VIN_SYS', 137.30, 123.10)
V('VIN_SYS', 117.60, 122.70)
# VIN_SYS: 15 Zellen, 0 Vias
T('VIN_SYS', F, [(142.80, 128.10), (141.40, 128.10)], 0.2)
# Neuführung nach check_routing (Labyrinth-Router mit Y-03-Sperrband; Modul- und Knopfzellen-Sperren)
# Net-(U4-RXD0): 72 Zellen, 1 Vias
T('Net-(U4-RXD0)', F, [(171.50, 109.10), (171.70, 109.10), (172.00, 109.40), (172.00, 109.90)], 0.2)
T('Net-(U4-RXD0)', B, [(172.00, 109.90), (171.20, 109.10), (171.20, 103.90)], 0.2)
V('Net-(U4-RXD0)', 172.00, 109.90)
# /ESP32 und RTC/VBAT: 79 Zellen, 0 Vias
T('/ESP32 und RTC/VBAT', F, [(135.80, 114.80), (130.90, 109.90), (128.00, 109.90)], 0.2)
# /ESP32 und RTC/RTC_VDD: 124 Zellen, 0 Vias
T('/ESP32 und RTC/RTC_VDD', F, [(134.20, 115.20), (134.60, 115.60), (136.50, 115.60), (137.00, 115.10), (137.00, 114.90), (138.10, 113.80), (146.30, 113.80)], 0.2)
# /AUTOTERM und 1-Wire/1WIRE_DQ_C: 7 Zellen, 1 Vias
T('/AUTOTERM und 1-Wire/1WIRE_DQ_C', B, [(154.60, 136.60), (154.10, 136.60)], 0.3)
V('/AUTOTERM und 1-Wire/1WIRE_DQ_C', 154.60, 136.60)
# /AUTOTERM und 1-Wire/CTRL_TX: 15 Zellen, 1 Vias
T('/AUTOTERM und 1-Wire/CTRL_TX', F, [(124.50, 138.00), (124.50, 137.10)], 0.3)
T('/AUTOTERM und 1-Wire/CTRL_TX', B, [(124.50, 137.10), (124.90, 136.70)], 0.3)
V('/AUTOTERM und 1-Wire/CTRL_TX', 124.50, 137.10)
# /Versorgung/USB_VBUS: 43 Zellen, 1 Vias
T('/Versorgung/USB_VBUS', F, [(170.90, 140.80), (171.70, 140.00), (171.70, 137.10)], 0.2)
T('/Versorgung/USB_VBUS', B, [(171.70, 137.10), (172.10, 136.70)], 0.2)
V('/Versorgung/USB_VBUS', 171.70, 137.10)
# 3V3_SENSOR_SW: L1-Bahn J3.1 ↔ R20.1 wiederhergestellt (der Entfernpunkt traf sie mit), TP23 über ein Via darauf
SSW = '/AUTOTERM und 1-Wire/3V3_SENSOR_SW'
T(SSW, F, [(157.0, 139.07), (157.0, 136.72)], 0.3); V(SSW, 157.0, 137.2); T(SSW, B, [(157.0, 137.2), (157.6, 137.2)], 0.3)
# <<< maze_route.py


def main(path):
    b = pcbnew.LoadBoard(path); fm, mm = pcbnew.FromMM, pcbnew.ToMM
    old = [g for g in b.Groups() if g.GetName() == GROUP]
    if old:   # entfernen, speichern, neu starten (SWIG verliert nach BOARD.Remove() die Typen)
        for it in [it for g in old for it in g.GetItems()] + old:
            b.Remove(it)
        b.Save(path); sys.stdout.flush()
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), path])
    P = lambda x, y: pcbnew.VECTOR2I(fm(x), fm(y))
    net = lambda n: b.FindNet(n) if b.FindNet(n) else sys.exit(f'Netz fehlt: {n}')
    # zu löschende Freerouting-Elemente zuerst einsammeln
    fr = [g for g in b.Groups() if g.GetName() in (FR_GROUP, PV_GROUP)]
    drop = []
    for it in ([it for g in fr for it in g.GetItems()] if fr else []):
        if it.GetClass() not in ('PCB_TRACK', 'PCB_VIA'): continue
        for n, x, y in DROP:
            if it.GetNetname() != n: continue
            if it.GetClass() == 'PCB_VIA':
                hit = math.hypot(mm(it.GetPosition().x) - x, mm(it.GetPosition().y) - y) < 0.05
            else:
                ax, ay, bx, by = mm(it.GetStart().x), mm(it.GetStart().y), mm(it.GetEnd().x), mm(it.GetEnd().y)
                L = (bx - ax) ** 2 + (by - ay) ** 2
                t = 0 if L == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L))
                hit = math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y) < 0.05
            if hit: drop.append(it); break
    grp = pcbnew.PCB_GROUP(b); grp.SetName(GROUP); b.Add(grp)
    for n, layer, pts, w in TRACKS:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(fm(w)); t.SetLayer(layer)
            t.SetNet(net(n)); b.Add(t); grp.AddItem(t)
    for n, x, y in VIAS:
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(fm(VIA_D)); v.SetDrill(fm(VIA_DRILL)); v.SetNet(net(n))
        b.Add(v); grp.AddItem(v)
    for it in drop:
        b.Remove(it)
    b.Save(path)
    print(f'Nacharbeit: {len(TRACKS)} Bahnzüge, {len(VIAS)} Vias, {len(drop)}/{len(DROP)} Freerouting-Elemente entfernt', flush=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zones.py'), path, '--fill-stage'], check=True)
    os._exit(0)


if __name__ == '__main__':
    main(sys.argv[1])
