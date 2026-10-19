"""Projektlokaler Footprint ESP32-S3-WROOM-1U für Handlötung (Rev C, Entscheidung 19.10.2026: JLCPCB „Economic"
bestückt das Modul nicht, der Auftraggeber lötet U4 selbst).

Abgeleitet aus dem KiCad-Standard RF_Module:ESP32-S3-WROOM-1U:
- die 12 Wärmevias (Bohrung 0,2 mm) im GND-Mittelpad 41 entfallen,
- dafür 5 durchkontaktierte Bohrungen 0,8 mm (Kupfer 1,2 mm, Lötstopp beidseitig offen) – Mitte und vier Ecken im
  Abstand 0,9 mm: das Mittelpad wird von der Unterseite mit dem Lötkolben durch die Bohrungen verlötet,
- die 9 Pastenfenster des Mittelpads entfallen (JLCPCB druckt sonst Paste, die ohne Modul eine Lotkuppe bildet und das
  Modul beim Handlöten anhebt). Die Randpads behalten ihre Paste (werden vorverzinnt).
Aufruf (System-Python): python3 tools/make_fp_esp32_hand.py
"""
import os
import re
import uuid

SRC = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod'
NAME = 'ESP32-S3-WROOM-1U_Handloetung'
DST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'libraries', 'LandyHeater.pretty', NAME + '.kicad_mod')
CX, CY = -1.5, -0.69                 # Mitte des Mittelpads im Footprint
HOLES = [(0, 0), (-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)]


def blocks(text):
    """Oberste S-Ausdrücke im footprint-Block als (Start, Ende)."""
    out, depth, start = [], 0, None
    for i, ch in enumerate(text):
        if ch == '(':
            depth += 1
            if depth == 2: start = i
        elif ch == ')':
            if depth == 2: out.append((start, i + 1))
            depth -= 1
    return out


def main():
    s = open(SRC).read()
    keep = []
    removed_vias = removed_paste = 0
    last = 0
    for a, e in blocks(s):
        blk = s[a:e]
        if re.match(r'\(pad "41" thru_hole', blk): removed_vias += 1; keep.append(s[last:a].rstrip(' \t')); last = e; continue
        if re.match(r'\(pad "" smd', blk) and '"F.Paste"' in blk and '"F.Cu"' not in blk:
            removed_paste += 1; keep.append(s[last:a].rstrip(' \t')); last = e; continue
    keep.append(s[last:])
    s = ''.join(keep)
    s = re.sub(r'\n\s*\n', '\n', s)
    s = s.replace('(footprint "ESP32-S3-WROOM-1U"', f'(footprint "{NAME}"', 1)
    s = re.sub(r'\(descr "', '(descr "Handlötung (Rev C): Mittelpad mit 5 Bohrungen 0,8 mm zum Verlöten von unten, '
               'ohne Pastenfenster. ', s, count=1)
    pads = ''.join(f'''	(pad "41" thru_hole circle
		(at {CX + dx:.3f} {CY + dy:.3f})
		(size 1.2 1.2)
		(drill 0.8)
		(property pad_prop_heatsink)
		(layers "*.Cu" "*.Mask")
		(remove_unused_layers no)
		(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, NAME + str(k))}")
	)
''' for k, (dx, dy) in enumerate(HOLES))
    i = s.rindex('\t(embedded_fonts') if '\t(embedded_fonts' in s else s.rindex(')')
    s = s[:i] + pads + s[i:]
    open(DST, 'w').write(s)
    print(f'{NAME}: {removed_vias} Wärmevias und {removed_paste} Pastenfenster entfernt, {len(HOLES)} Lötbohrungen 0,8 mm → {DST}')


if __name__ == '__main__':
    main()
