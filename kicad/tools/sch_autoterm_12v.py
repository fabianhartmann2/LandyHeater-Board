"""Schaltplanänderung AUTOTERM 12 V (J2 Pin 1 führt 12 V der Heizung; Messung Auftraggeber 16.10.2026).

Wendet die Änderung einmalig auf den freigegebenen Stand (Git-Tag routing-approved / Commit adc1163) an:
  - Projektbibliothek: Symbol TPS7B6950QDBVRQ1 (TI, SOT-23-5: 1 IN, 2 NC, 3 GND, 4 GND, 5 OUT)
  - Blatt 03: globales Label AUTOTERM_5V -> AUTOTERM_12V, TP16-Wert; D7 ESD5Z5.0 -> SMBJ18CA (D_SMB, wie D1 an J1);
    neue Zeile über dem Pegelwandler: R15 -> D22 1N4148WS -> C20 1 uF / U10 TPS7B6950-Q1 -> C27 10 uF -> AUTOTERM_5V_F
    (VCCB von U7 und C22 wie bisher); Rahmen des Abschnitts nach oben erweitert.
  - Blatt 04: globales Label AUTOTERM_5V -> AUTOTERM_12V (HEAT-LED R29)
Begründung und Nachweis: sim/v03_autoterm.py (V-03), Schaltungsentwurf.md S-08.
Bestellfelder von D7 und R29 setzt tools/set_bom_fields.py (OVERRIDE).

Aufruf (Projektordner, beliebiges Python 3): python3 tools/sch_autoterm_12v.py
Bricht ab, wenn die Ausgangslage nicht dem freigegebenen Stand entspricht (z. B. bereits angewendet).
"""
import re
import uuid

STD_SYM = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/Device.kicad_sym'
U = lambda: str(uuid.uuid4())


def block(s, i):
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(': d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0: return j + 1
    raise ValueError(i)


def sym_block(s, ref):
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "', s):
        i = m.start() + 1; j = block(s, i)
        if f'(property "Reference" "{ref}"\n' in s[i:j]: return i, j
    raise KeyError(ref)


def item_at(s, kind, x, y):
    """Startindex/Ende eines Top-Level-Elements (junction, symbol ...) an Position x, y."""
    for m in re.finditer(r'\n\t\(' + kind + r'\n', s):
        i = m.start() + 1; j = block(s, i)
        if re.match(r'\t\(' + kind + r'\n\t\t(?:\(lib_id "[^"]+"\)\n\t\t)?\(at ' + re.escape(x) + ' ' + re.escape(y) + r'[ )]', s[i:j]): return i, j
    raise KeyError((kind, x, y))


def new_uuids(t):
    return re.sub(r'\(uuid "[^"]+"\)', lambda m: f'(uuid "{U()}")', t)


def set_prop(t, k, v, at=None, just=None, hide=None):
    m = re.search(r'\(property "' + k + r'" "[^"]*"\n', t)
    if m is None:            # neues Feld nach dem letzten vorhandenen anlegen
        last = [x for x in re.finditer(r'\n\t\t\(property "', t)][-1]; j = block(t, last.start() + 1)
        t = t[:j] + f'\n\t\t(property "{k}" "{v}"\n\t\t\t(at 0 0 0)\n\t\t\t(hide yes)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)' + t[j:]
        m = re.search(r'\(property "' + k + r'" "[^"]*"\n', t)
    i = m.start(); j = block(t, i); p = t[i:j]
    p = re.sub(r'^\(property "' + k + r'" "[^"]*"', lambda _: f'(property "{k}" "{v}"', p)
    if at: p = re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)', f'(at {at[0]} {at[1]} {at[2] if len(at) > 2 else 0})', p, count=1)
    if just is not None:
        p = re.sub(r'\n\t+\(justify [a-z ]+\)', '', p)
        if just: p = p.replace('\t\t\t\t)\n\t\t\t)', f'\t\t\t\t)\n\t\t\t\t(justify {just})\n\t\t\t)', 1)
    if hide is not None:
        p = re.sub(r'\n\t+\(hide yes\)', '', p)
        if hide: p = p.replace('\n\t\t\t(effects', '\n\t\t\t(hide yes)\n\t\t\t(effects', 1)
    return t[:i] + p + t[j:]


def place(t, x, y, rot=0, mirror=None):
    t = re.sub(r'\n\t\t\(at [-\d.]+ [-\d.]+ \d+\)', f'\n\t\t(at {x} {y} {rot})', t, count=1)
    t = re.sub(r'\n\t\t\(mirror [xy]\)', '', t)
    if mirror: t = t.replace(f'\n\t\t(at {x} {y} {rot})', f'\n\t\t(at {x} {y} {rot})\n\t\t(mirror {mirror})', 1)
    return t


def clone(s, ref, new_ref, lib_id=None, pins=None):
    i, j = sym_block(s, ref); t = new_uuids(s[i:j])
    t = t.replace(f'(property "Reference" "{ref}"\n', f'(property "Reference" "{new_ref}"\n', 1)
    t = t.replace(f'(reference "{ref}")', f'(reference "{new_ref}")')
    if lib_id: t = re.sub(r'\(lib_id "[^"]+"\)', f'(lib_id "{lib_id}")', t, count=1)
    if pins:
        old = re.findall(r'\n\t\t\(pin "[^"]+"\n\t\t\t\(uuid "[^"]+"\)\n\t\t\)', t)
        t = t.replace(''.join(old), ''.join(f'\n\t\t(pin "{n}"\n\t\t\t(uuid "{U()}")\n\t\t)' for n in pins))
    return t


def indent(text, n):
    return '\n'.join(('\t' * n + l if l else l) for l in text.split('\n'))


def lib_entry(path, name):
    """Symbol aus einer .kicad_sym-Datei (Top-Level, ein Tab eingerückt)."""
    L = open(path).read(); i = L.index(f'\n\t(symbol "{name}"\n') + 1
    return L[i:block(L, i)]


# ---------------------------------------------------------------------------------------------------------
# 1. Projektbibliothek
# ---------------------------------------------------------------------------------------------------------
def pin(t, x, y, ang, name, num):
    f = '\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n'
    return (f'\t\t\t(pin {t} line\n\t\t\t\t(at {x} {y} {ang})\n\t\t\t\t(length 2.54)\n'
            f'\t\t\t\t(name "{name}"\n{f}\t\t\t\t)\n\t\t\t\t(number "{num}"\n{f}\t\t\t\t)\n\t\t\t)\n')


def lprop(k, v, x=0, y=0, hide=True):
    h = '\t\t\t(hide yes)\n' if hide else ''
    return f'\t\t(property "{k}" "{v}"\n\t\t\t(at {x} {y} 0)\n{h}\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n'


NAME = 'TPS7B6950QDBVRQ1'
DESC = 'LDO 5 V, 150 mA, Eingang 4..40 V (45 V/200 ms), Iq 15 uA, AEC-Q100'
DS = 'https://www.ti.com/lit/ds/symlink/tps7b69-q1.pdf'
LIBSYM = (f'\t(symbol "{NAME}"\n\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n'
          + lprop('Reference', 'U', -5.08, 7.62, False) + lprop('Value', NAME, 0, -10.16, False)
          + lprop('Footprint', 'Package_TO_SOT_SMD:SOT-23-5') + lprop('Datasheet', DS) + lprop('Description', DESC)
          + lprop('MPN', NAME) + lprop('Manufacturer', 'Texas Instruments') + lprop('LCSC', 'C132202')
          + lprop('Sim.Hinweis', 'Verhaltensmodell in kicad/sim/v03_autoterm.py (TI-Modell nur PSpice)')
          + f'\t\t(symbol "{NAME}_0_1"\n\t\t\t(rectangle\n\t\t\t\t(start -5.08 5.08)\n\t\t\t\t(end 5.08 -5.08)\n'
            '\t\t\t\t(stroke\n\t\t\t\t\t(width 0.254)\n\t\t\t\t\t(type default)\n\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n'
          + f'\t\t(symbol "{NAME}_1_1"\n'
          + pin('power_in', -7.62, 2.54, 0, 'IN', '1') + pin('no_connect', -7.62, -2.54, 0, 'NC', '2')
          + pin('power_in', -1.27, -7.62, 90, 'GND', '3') + pin('passive', 1.27, -7.62, 90, 'GND', '4')
          + pin('power_out', 7.62, 2.54, 180, 'OUT', '5') + '\t\t)\n\t\t(embedded_fonts no)\n\t)')

lp = 'libraries/LandyHeater.kicad_sym'; L = open(lp).read()
assert f'(symbol "{NAME}"' not in L, 'bereits angewendet'
k = L.rstrip().rindex(')'); open(lp, 'w').write(L[:k].rstrip('\n') + '\n' + LIBSYM + '\n)\n')

# ---------------------------------------------------------------------------------------------------------
# 2. Blatt 03
# ---------------------------------------------------------------------------------------------------------
p = '03_AUTOTERM_1Wire.kicad_sch'; s = open(p).read()
assert s.count('(global_label "AUTOTERM_5V"') == 1 and '(xy 168.91 55.88) (xy 152.4 55.88)' in s, 'Ausgangslage passt nicht'

# Bibliotheks-Cache: TPS7B6950 (Projekt), Device:D (KiCad), Device:D_TVS (wie Blatt 01)
s01 = open('01_Versorgung.kicad_sch').read(); i = s01.index('\n\t\t(symbol "Device:D_TVS"\n') + 1
cache = [indent(LIBSYM, 1).replace(f'(symbol "{NAME}"', f'(symbol "LandyHeater:{NAME}"', 1),
         indent(lib_entry(STD_SYM, 'D'), 1).replace('(symbol "D"', '(symbol "Device:D"', 1),
         s01[i:block(s01, i)]]
i = s.index('\t(lib_symbols\n'); j = block(s, i + 1)
s = s[:j - 1].rstrip('\t') + '\n'.join(c if c.startswith('\t\t') else '\t' + c.lstrip('\t') for c in cache) + '\n\t' + s[j - 1:]

# Vorlagen
m = s.index('(xy 168.91 55.88) (xy 152.4 55.88)'); a = s.rindex('\n\t(wire', 0, m) + 1; b = block(s, a)
WIRE = s[a:b]
s = s[:a - 1] + s[b:]                                    # alte Leitung 168,91 -> 152,4 entfernen
JTPL = s[s.index('\n\t(junction') + 1: block(s, s.index('\n\t(junction') + 1)]
LTPL = s[s.index('\t(label "AUTOTERM_5V_F"'): block(s, s.index('\t(label "AUTOTERM_5V_F"'))]


def wire(x1, y1, x2, y2):
    return new_uuids(re.sub(r'\(xy [-\d.]+ [-\d.]+\) \(xy [-\d.]+ [-\d.]+\)', f'(xy {x1} {y1}) (xy {x2} {y2})', WIRE))


def junction(x, y):
    return new_uuids(re.sub(r'\(at [-\d.]+ [-\d.]+\)', f'(at {x} {y})', JTPL, count=1))


def label(name, x, y, ang, just):
    t = LTPL.replace('"AUTOTERM_5V_F"', f'"{name}"')
    t = re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)', f'(at {x} {y} {ang})', t, count=1)
    return new_uuids(re.sub(r'\(justify [a-z ]+\)', f'(justify {just})', t))


# Knotenpunkte der alten Leitung entfernen (C20 wandert, 152,4/157,48 werden Ecken; 165,1 bleibt Ecke)
for x in ('162.56', '157.48', '152.4', '165.1'):
    i, j = item_at(s, 'junction', x, '55.88'); s = s[:i - 1] + s[j:]

# Neue Zeile y = 38,1 (Signalfluss von rechts nach links, U10 gespiegelt: IN rechts, OUT links)
Y = 38.1
new = [wire(168.91, 55.88, 165.1, 55.88), wire(157.48, 55.88, 152.4, 55.88),        # R15 -> Ecke; C22 -> VCCB-Schiene
       wire(165.1, 55.88, 165.1, Y), wire(165.1, Y, 163.83, Y),                      # hoch zur Zeile, D22-Anode
       wire(156.21, Y, 153.67, Y), wire(153.67, Y, 151.13, Y),                      # D22-Kathode -> C20 -> U10 IN
       wire(135.89, Y, 133.35, Y), wire(133.35, Y, 130.81, Y),                      # U10 OUT -> C27 -> Label
       wire(142.24, 48.26, 144.78, 48.26),                                           # U10 GND 3/4
       junction(153.67, Y), junction(133.35, Y),
       label('AUTOTERM_5V_F', 130.81, Y, 180, 'right bottom')]

# Symbole
u = clone(s, 'U8', 'U10', f'LandyHeater:{NAME}', '12345')
u = place(u, 143.51, 40.64, 0, 'y')
for k_, v_ in (('Value', NAME), ('Footprint', 'Package_TO_SOT_SMD:SOT-23-5'), ('Datasheet', DS), ('Description', DESC),
               ('MPN', NAME), ('Manufacturer', 'Texas Instruments'), ('LCSC', 'C132202'),
               ('Sim.Hinweis', 'Verhaltensmodell in kicad/sim/v03_autoterm.py')):
    u = set_prop(u, k_, v_)
u = set_prop(u, 'Reference', 'U10', (143.51, 34.29), '', False)
u = set_prop(u, 'Value', NAME, (143.51, 32.385), '', False)

d22 = clone(s, 'C22', 'D22', 'Device:D', '12')
d22 = place(d22, 160.02, Y, 0)
for k_, v_ in (('Value', '1N4148WS'), ('Footprint', 'Diode_SMD:D_SOD-323'), ('Datasheet', ''),
               ('Description', 'Sperrdiode vor U10: negative Pulse an J2.1 (U10 IN min. -0,3 V)'),
               ('LCSC', 'C2128'), ('MPN', '1N4148WS'), ('Manufacturer', 'JSCJ')):
    d22 = set_prop(d22, k_, v_)
if '(property "Spez"' in d22: d22 = set_prop(d22, 'Spez', '100 V, 150 mA, IFSM 2 A (1 us)')
d22 = set_prop(d22, 'Reference', 'D22', (160.02, 33.655), '', False)
d22 = set_prop(d22, 'Value', '1N4148WS', (160.02, 35.56), '', False)

i, j = sym_block(s, 'C20'); c20 = place(s[i:j], 153.67, 41.91, 0)
c20 = set_prop(c20, 'Reference', 'C20', (155.575, 41.275), 'left', False)
c20 = set_prop(c20, 'Value', '1uF', (155.575, 43.815), 'left', False)
s = s[:i] + c20 + s[j:]

c27 = clone(s, 'C22', 'C27')
c27 = place(c27, 133.35, 41.91, 0)
for k_, v_ in (('Value', '10uF'), ('Footprint', 'Capacitor_SMD:C_0805_2012Metric'), ('LCSC', 'C15850'),
               ('MPN', 'CL21A106KAYNNNE'), ('Manufacturer', 'Samsung Electro-Mechanics')):
    c27 = set_prop(c27, k_, v_)
if '(property "Spez"' in c27: c27 = set_prop(c27, 'Spez', 'X5R 25 V 0805, Ausgang U10 (TI: 2,2..100 uF effektiv)')
c27 = set_prop(c27, 'Reference', 'C27', (131.445, 41.275), 'right', False)
c27 = set_prop(c27, 'Value', '10uF', (131.445, 43.815), 'right', False)

# GND-Symbole: C20 (vorhanden, verschoben), U10, C27 (neu)
i, j = item_at(s, 'symbol', '162.56', '63.5')
g = s[i:j]
def gnd_at(t, x, y):
    t = place(t, x, y, 0)
    return re.sub(r'(\(property "(?:Reference|Value)" "[^"]+"\n\t\t\t\(at )[-\d.]+ [-\d.]+', lambda m_: m_.group(1) + f'{x} {y + 3.81}', t)
s = s[:i] + gnd_at(g, 153.67, 45.72) + s[j:]
gnds = []
for n, (x, y) in zip((82, 83), ((142.24, 48.26), (133.35, 45.72))):
    t = new_uuids(gnd_at(g, x, y)); old = re.search(r'\(property "Reference" "([^"]+)"', t).group(1)
    gnds.append(t.replace(f'"{old}"', f'"#PWR{n:03d}"'))

# PWR_FLAG an den LDO-Eingang (U10 IN ist power_in; das Netz R15-D22 braucht keine Markierung mehr)
i, j = item_at(s, 'symbol', '165.1', '55.88'); s = s[:i] + place(s[i:j], 151.13, Y, 0) + s[j:]
s = re.sub(r'(\(property "(?:Reference|Value)" "(?:#FLG06|PWR_FLAG)"\n\t\t\t\(at )165\.1 [-\d.]+', r'\g<1>151.13 35.56', s)

# D7: SMBJ18CA bidirektional (Symbol Device:D_TVS, Pins 1/2 an gleicher Stelle wie ESD5Zxx)
i, j = sym_block(s, 'D7'); d7 = s[i:j].replace('(lib_id "Diode:ESD5Zxx")', '(lib_id "Device:D_TVS")')
for k_, v_ in (('Value', 'SMBJ18CA'), ('Footprint', 'Diode_SMD:D_SMB'), ('Datasheet', ''),
               ('Description', 'TVS bidirektional 600 W an J2.1 (wie D1 an J1), V-03'),
               ('LCSC', 'C78413'), ('MPN', 'SMBJ18CA'), ('Manufacturer', 'Brightking')):
    d7 = set_prop(d7, k_, v_)
s = s[:i] + d7 + s[j:]

# Labels, TP16
s = s.replace('(global_label "AUTOTERM_5V"', '(global_label "AUTOTERM_12V"')
s = s.replace('(property "Value" "AUTOTERM_5V"\n', '(property "Value" "AUTOTERM_12V"\n')

# Rahmen und Überschrift des Abschnitts nach oben
s = s.replace('(start 110.49 40.64)\n\t\t(end 213.36 97.79)', '(start 110.49 25.4)\n\t\t(end 213.36 97.79)')
s = s.replace('"AUTOTERM-UART: Pegelwandler 3,3 V / 5 V, OE gesperrt ohne Firmware"\n\t\t(exclude_from_sim no)\n\t\t(at 111.76 44.45 0)',
              '"AUTOTERM: Versorgung 12 V -> 5 V und Pegelwandler 3,3 V / 5 V, OE gesperrt ohne Firmware"\n\t\t(exclude_from_sim no)\n\t\t(at 111.76 29.21 0)')
assert '(at 111.76 29.21 0)' in s and '(start 110.49 25.4)' in s

# Bestehende Überlappungen im Abschnitt beseitigen: C22-Texte rechts, Schienen-Label tiefer, GND-Text von C22 links
i, j = sym_block(s, 'C22'); t = set_prop(s[i:j], 'Reference', 'C22', (159.385, 58.42), 'left')
s = s[:i] + set_prop(t, 'Value', '100nF', (159.385, 60.96), 'left') + s[j:]
s = s.replace('(label "AUTOTERM_5V_F"\n\t\t(at 152.4 62.23 90)', '(label "AUTOTERM_5V_F"\n\t\t(at 152.4 66.04 90)')
i, j = item_at(s, 'symbol', '157.48', '63.5'); s = s[:i] + set_prop(s[i:j], 'Value', 'GND', (155.575, 66.04), 'right') + s[j:]

i, j = sym_block(s, 'C22')
s = s[:j] + ''.join('\n' + t for t in [u, d22, c27] + gnds) + s[j:]
k = s.index('\n\t(junction'); s = s[:k] + ''.join('\n' + t for t in new) + s[k:]
open(p, 'w').write(s)

# ---------------------------------------------------------------------------------------------------------
# 3. Blatt 04
# ---------------------------------------------------------------------------------------------------------
p4 = '04_Taster_Anzeige.kicad_sch'; s4 = open(p4).read()
assert s4.count('(global_label "AUTOTERM_5V"') == 1
open(p4, 'w').write(s4.replace('(global_label "AUTOTERM_5V"', '(global_label "AUTOTERM_12V"'))
print('Schaltplan AUTOTERM 12 V angewendet')
