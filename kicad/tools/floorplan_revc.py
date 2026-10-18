"""Rev C, Phase 3 – Floorplan-Zeichnung für den Platzierungsmeilenstein (RevC_Phase3_Floorplan.md).

Arbeitet auf einer KOPIE der Leiterplatte (mit kopierter .kicad_pro daneben): setzt die mechanischen Anker, entfernt
alle übrigen Footprints und zeichnet die Zonen auf Dwgs.User. Die Anker und Zonen sind dieselben Zahlen, die
tools/place_revc.py verwendet (ANCHORS, ZONES unten).
Aufruf (KiCad-Python): python3 tools/floorplan_revc.py <kopie>.kicad_pcb [--keep-parts]
--keep-parts: alle Footprints bleiben an ihrer Lage (Zonenansicht der fertigen Platzierung).
"""
import sys
import pcbnew

# Mechanische Anker: aus Rev B übernommen (freigegeben 14.10.2026); geändert nur SW3 (+0,4 mm nach rechts, weil der
# Rev-C-Taster TS-1187A breiter ist: Pad-Rand 0,9 mm statt 0,5 mm von der Kante).
ANCHORS = {
    'H1': (104, 104, 0), 'H2': (176, 104, 0), 'H3': (104, 146, 0), 'H4': (176, 146, 0),
    'J1': (113, 139.07, 270), 'J2': (129, 139.07, 270), 'J4': (145, 139.07, 270), 'J3': (157, 139.07, 270),
    'J5': (175.8, 128, 90), 'U4': (162, 112, 0), 'BT1': (134.6, 107.2, 0),
    'SW1': (175.8, 111.0, 0), 'SW2': (175.8, 117.6, 0), 'SW3': (104.4, 113.0, 0),
    'D11': (112.6, 101.45, 0), 'D12': (112.6, 105.75, 0), 'D13': (116.9, 103.6, 0), 'D19': (120.3, 103.6, 0),
    'D14': (123.7, 103.6, 0), 'D20': (144.5, 107.4, 180), 'D21': (144.5, 111.0, 180),
    'FID1': (104.5, 140.5, 0), 'FID2': (175.5, 140.5, 0), 'FID3': (124.0, 116.75, 0),
}

# Zonen (Name, Rechtecke (x0, y0, x1, y1)); mm, Platinenursprung (100, 100), y nach unten
ZONES = [
    ('Z1 12V-Eingang', [(100.5, 127, 121, 137.4)]),
    ('Z2 Buck 3V3', [(108.5, 113.5, 121, 127), (100.5, 116.5, 108.5, 127)]),
    ('Z3 Diagnose', [(108.5, 100.3, 126, 113.5)]),
    ('Z4 Knopfzelle', [(126, 100.3, 142.8, 117)]),
    ('Z6 RTC/Reset/Status', [(142.8, 100.3, 152, 121.5)]),
    ('Z5 MCU', [(152, 102, 172, 122.3)]),
    ('Z7 BOOT', [(172, 107.5, 180, 121.5)]),
    ('USB-Korridor', [(150, 122.3, 171, 125.5)]),
    ('Z8 USB', [(159.5, 125.5, 171, 148), (171, 133.4, 180, 142.5)]),
    ('Z9 AUTOTERM', [(121, 117, 137, 137.4)]),
    ('Z10 Taster/LED', [(137, 117, 148, 137.4)]),
    ('Z11 1-Wire', [(148, 125.5, 159.5, 137.4)]),
]

if __name__ == '__main__':
    KEEP = '--keep-parts' in sys.argv
    b = pcbnew.LoadBoard(sys.argv[1]); fm = pcbnew.FromMM
    V = lambda x, y: pcbnew.VECTOR2I(fm(x), fm(y))
    # BOARD.Remove() erst am Ende: danach verliert die SWIG-Bindung die Typen der übrigen Objekte
    gone = [z for z in b.Zones() if not z.GetIsRuleArea()]
    for f in list(b.GetFootprints()):
        r = f.GetReference()
        if KEEP: continue
        if r not in ANCHORS: gone.append(f); continue
        x, y, a = ANCHORS[r]; f.SetPosition(V(x, y)); f.SetOrientationDegrees(a)
    for name, rects in ZONES:
        for (x1, y1, x2, y2) in rects:
            s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2))
            s.SetLayer(pcbnew.Dwgs_User); s.SetWidth(fm(0.15 if 'Korridor' in name else 0.3)); b.Add(s)
        x1, y1, x2, y2 = rects[0]
        t = pcbnew.PCB_TEXT(b); t.SetText({'Z6 RTC/Reset/Status': 'Z6', 'Z7 BOOT': 'Z7'}.get(name, name)); t.SetLayer(pcbnew.Dwgs_User)
        t.SetTextSize(pcbnew.VECTOR2I(fm(1.0), fm(1.0))); t.SetTextThickness(fm(0.16))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
        if x2 - x1 < 10 and y2 - y1 > x2 - x1 and name not in ('Z6 RTC/Reset/Status', 'Z7 BOOT'):
            t.SetTextAngleDegrees(90); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        pos = {'Z4 Knopfzelle': (126.6, 114.6), 'Z5 MCU': (153.5, 119.8), 'USB-Korridor': (159.0, 122.8),
               'Z8 USB': (160.1, 126.1), 'Z2 Buck 3V3': (109.1, 114.1), 'Z3 Diagnose': (109.1, 111.3),
               'Z6 RTC/Reset/Status': (143.3, 100.8), 'Z7 BOOT': (172.4, 120.0)}.get(name, (x1 + 0.6, y1 + 0.6))
        t.SetPosition(V(*pos)); b.Add(t)
    for o in gone: b.Remove(o)
    b.Save(sys.argv[1])
    print('ok')
