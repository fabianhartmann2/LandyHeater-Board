"""Kupferflächen nach Y-02 und Routbarkeits-Probelauf 9 (Platzierung_2_Bericht.md, Abschnitt 10).

- In1.Cu (L2): GND, ganze Platine, ungeteilt.
- In2.Cu (L3): geteilt – VIN_SYS (Polygon VIN, Rev C), 3V3_CORE auf dem Rest (Last), 0,3 mm Trennspalt. Über den Spalt laufen auf L4 nur statische Gleichspannungsleitungen (Diagnose).
- F.Cu (L1) und B.Cu (L4): GND-Füllung um die Leiterbahnen.
Vorhandene Flächen mit gleichem Namen werden ersetzt.
Aufruf (KiCad-Python): python3 tools/zones.py LandyHeater.kicad_pcb [--fill-all]
Ohne --fill-all werden nur die Innenlagen gefüllt (Routing-Phase); --fill-all füllt auch L1/L4 (nach dem Routing).
"""
import sys
import pcbnew

FULL = [(100.3, 100.3), (179.7, 100.3), (179.7, 149.7), (100.3, 149.7)]
# Rev C (Platzierung 18.10.2026, Routing 18.10.2026): VIN_SYS links (Buck-Eingang, C1, FB1) und Band unter den
# Steckern bis D4. 3V3_CORE füllt den Rest von L3 (niedrigere Priorität, Abstand zur VIN_SYS-Fläche über die
# Flächenabstände 0,3 mm). Die frühere Insel unter der LED-Stromquelle (R43/R44/Q14, ≈ 11 mA) samt Steg ist entfallen:
# ihre Ränder lagen quer unter sechs L4-Bahnen (Y-03); die drei Pads werden über L1 versorgt
# (tools/route_finish_revc.py).
VIN = [(100.3, 117.9), (110.7, 117.9), (110.7, 123.2), (117.6, 123.2), (117.6, 126.9), (121.0, 126.9),
       (121.0, 137.6), (179.7, 137.6), (179.7, 149.7), (100.3, 149.7)]
V33 = FULL
ZONES = [  # Name, Lage, Netz, Polygon, Priorität
    ('GND L2', pcbnew.In1_Cu, 'GND', FULL, 0),
    ('VIN_SYS L3', pcbnew.In2_Cu, 'VIN_SYS', VIN, 2),
    ('3V3 L3', pcbnew.In2_Cu, '3V3_CORE', V33, 1),
    ('GND L1', pcbnew.F_Cu, 'GND', FULL, 0),
    ('GND L4', pcbnew.B_Cu, 'GND', FULL, 0),
]

# GND-Pads, die schon in einer vollflächigen Handrouting-Fläche („R: GND Buck") bzw. direkt am Stecker sitzen: die
# Außenlagen-Füllung kann dort keine Wärmefallen-Stege bilden (DRC „starved thermal") → volle Anbindung
SOLID_PADS = [('C6', '2'), ('C7', '2'), ('C8', '2'), ('C29', '2'), ('U3', '9'), ('J5', 'A12'), ('J5', 'B1')]


def main(path):
    b = pcbnew.LoadBoard(path); fm = pcbnew.FromMM
    for ref, num in SOLID_PADS:
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == num: p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    names = {z[0] for z in ZONES}
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetZoneName() in names:
            b.Remove(z)
    b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_MIXED)
    for name, layer, net, poly, prio in ZONES:
        z = pcbnew.ZONE(b); z.SetZoneName(name); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
        z.SetLocalClearance(fm(0.25 if layer in (pcbnew.F_Cu, pcbnew.B_Cu) else 0.3 if layer == pcbnew.In2_Cu else 0.2))
        z.SetMinThickness(fm(0.2)); z.SetThermalReliefGap(fm(0.3)); z.SetThermalReliefSpokeWidth(fm(0.4))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
        for x, y in poly: ps.Append(fm(x), fm(y))
        z.SetOutline(ps); ps.thisown = 0   # Zone übernimmt das Polygon (sonst gibt Python es frei -> Absturz)
        b.Add(z)
    b.Save(path)
    # Füllen in einem eigenen Prozess: nach b.Remove() ist die SWIG-Typzuordnung im laufenden Prozess gestört
    import subprocess
    subprocess.run([sys.executable, __file__, path, '--fill-stage'] + (['--fill-all'] if '--fill-all' in sys.argv else []), check=True)
    print('Flächen:', ', '.join(f'{z[0]} ({z[2]})' for z in ZONES), flush=True)
    import os; os._exit(0)   # Python-Aufräumen würde Objekte freigeben, die dem Board gehören (Absturz beim Beenden)


def fill(path, fill_all):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    if not fill_all:   # Außenlagen erst nach dem Routing füllen (sonst blockieren sie Leiterbahnen)
        for z in b.Zones():
            if z.GetZoneName() in ('GND L1', 'GND L4'):   # nur die Außenlagen-Füllungen, nicht die Leistungsflächen
                z.UnFill()
    b.Save(path)


if __name__ == '__main__':
    if '--fill-stage' in sys.argv:
        fill(sys.argv[1], '--fill-all' in sys.argv)
    else:
        main(sys.argv[1])
