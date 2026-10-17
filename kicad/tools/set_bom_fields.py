"""Bestellfelder (LCSC, MPN, Manufacturer) für Bauteile ohne LCSC-Nummer setzen – Phase 5, Freigabe 15.10.2026.

Zuordnung je Wert/Gehäuse in ASSIGN (JLCPCB-Basic-Teile, wo vorhanden; sonst Extended). Hersteller und Hersteller-
Teilenummer werden live bei LCSC abgefragt, damit sie zur LCSC-Nummer passen. Geschrieben wird in die Schaltplan-
blätter (Symbolfelder, ausgeblendet) und in die Footprints der Platine (gleiche Felder, damit der Schaltplanabgleich
stimmt). Vorhandene LCSC-Felder werden nicht überschrieben.

Aufruf (System-Python wegen HTTPS-Zertifikaten, Projektordner): python3 tools/set_bom_fields.py
Der Platinenteil läuft anschließend automatisch in KiCad-Python (--board).
"""
import glob
import json
import os
import re
import sys
import urllib.request

# (Präfix, Wert, Footprint-Teilstring) -> LCSC
ASSIGN = {
    ('R', '0R', '0603'): 'C21189', ('R', '22R', '0603'): 'C23345', ('R', '100R', '0603'): 'C22775',
    ('R', '499R', '0603'): 'C23065', ('R', '1k', '0603'): 'C21190', ('R', '1.8k', '0603'): 'C4177',
    ('R', '3.3k', '0603'): 'C22978', ('R', '3.32k', '0603'): 'C137731', ('R', '4.7k', '0603'): 'C23162',
    ('R', '5.1k', '0603'): 'C23186', ('R', '10k', '0603'): 'C25804', ('R', '12k', '0603'): 'C22790',
    ('R', '28.7k', '0603'): 'C22928', ('R', '100k', '0603'): 'C25803',
    ('C', '100nF', '0603'): 'C14663', ('C', '10nF', '0603'): 'C57112', ('C', '1uF', '0603'): 'C15849',
    ('C', '4.7uF', '0603'): 'C19666', ('C', '4.7uF', '1206'): 'C29823', ('C', '22uF', '1206'): 'C12891',
    ('C', '47uF', 'CP_Elec'): 'C2895270', ('FB', '600R', '0805'): 'C1017',
}

# Einzelzuordnungen nach Datenblatt (überschreiben die Wertzuordnung; Freigabe 15.10.2026):
# LMR43620-Q1 Abschnitt 8.1 „X7R or better throughout", 8.2.2.5 mindestens 4,7 µF EFFEKTIV am Eingang, 8.2.2.7 VCC 1 µF.
OVERRIDE = {
    'C6': ('C531431', '10uF'),                                       # Eingang: 10 µF 50 V X7R 1206 (TDK, AEC-Q200)
    'C10': ('C5252682', None), 'C11': ('C5252682', None),           # Ausgang: 22 µF 16 V X7R 1206 (Samwha)
    'C12': ('C5252682', None), 'C13': ('C5252682', None),
    'C8': ('C106248', None),                                         # VCC: 1 µF 16 V X7R 0603 (Yageo)
    # AUTOTERM-Pin 1 führt 12 V (Messung Auftraggeber 16.10.2026): TVS wie D1 an J1 (SPICE V-03), HEAT-LED ≈ 1 mA bei 12 V
    'D7': ('C78413', 'SMBJ18CA'),                                    # Brightking SMBJ18CA, D_SMB (tools/sch_autoterm_12v.py)
    'R29': ('C25804', '10k'),
    # Kostenoptimierung (Freigabe Auftraggeber 17.10.2026, SPICE V-04): Buck 1 A / 1 MHz statt Automotive-2-A-Typ,
    # L1 nach TI-Tabelle 9-2 für 1 MHz, C26 größer gegen Störspannung bei 1 MHz; U7/U9 ohne AEC-Q; R5/R6/R11 Basic
    'U3': ('C5899189', 'LMR43610MB3RPER'), 'L1': ('C3040386', '6.8uH'), 'C26': ('C5199872', '1uF'),
    'U7': ('C5186957', 'TXU0202DCUR'), 'U9': ('C194382', 'BCR421UW6-7'),
    'R5': ('C22984', '30k'), 'R6': ('C22978', '3.3k'), 'R11': ('C23193', '510R'),
}
# weitere Felder je Referenz (Schaltplan und Platine)
FIELDS = {
    'U3': {'Description': 'Buck 3..36 V, 1 A, fest 3,3 V, 1 MHz, Auto-PFM/FPWM ueber MODE/SYNC, ohne Spread Spectrum (V-04)'},
    'L1': {'Description': 'Inductor 6,8 uH, Isat 2,4 A (TI SNVSBY5B Tab. 9-2: 1 MHz, 3,3 V)'},
    'U7': {'Description': '2-Kanal-Pegelwandler fest gerichtet (A1->B1Y, B2->A2Y), OE, Ioff, -40..125 C'},
    'U9': {'Description': 'LED-Konstantstromregler 10 mA (REXT offen), Low-Side, EN = PWM < 25 kHz, 40 V'},
    'C26': {'Spez': 'X7R 50 V 0603, 1 uF (Stoerspannung 1 MHz, V-04)'},
}


def lcsc(code):
    req = urllib.request.Request(f'https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}', headers={'User-Agent': 'Mozilla/5.0'})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read())['result']
    if d: return d['productModel'], d['brandNameEn']
    # nicht bei LCSC gelistet (z. B. reine JLCPCB-Basic-Teile wie C1017) → JLCPCB-Teilesuche
    body = json.dumps({'currentPage': 1, 'pageSize': 5, 'keyword': code}).encode()
    req = urllib.request.Request('https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList',
                                 data=body, headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    for p in json.loads(urllib.request.urlopen(req, timeout=30).read())['data']['componentPageInfo']['list']:
        if p.get('componentCode') == code: return p['componentModelEn'], p.get('componentBrandEn') or ''
    raise SystemExit(f'{code}: weder bei LCSC noch bei JLCPCB gefunden')


def block_end(s, i):
    depth = 0
    for j in range(i, len(s)):
        if s[j] == '(': depth += 1
        elif s[j] == ')':
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError


def prop(k, v, at):
    return (f'\t\t(property "{k}" "{v}"\n\t\t\t(at {at} 0)\n\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n')


def main():
    info = {c: lcsc(c) for c in sorted(set(ASSIGN.values()) | {v[0] for v in OVERRIDE.values()})}
    done = {}
    for sch in sorted(glob.glob('*.kicad_sch')):
        s = open(sch).read(); out = []; pos = 0
        for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "([^"]+)"\)', s):
            i = m.start() + 1; j = block_end(s, i); blk = s[i:j]
            ref = re.search(r'\(property "Reference" "([^"]+)"', blk); val = re.search(r'\(property "Value" "([^"]+)"', blk)
            fp = re.search(r'\(property "Footprint" "([^"]*)"', blk)
            if not (ref and val and fp): continue
            r = ref.group(1)
            if r.startswith('#'): continue                       # Power-Symbole
            if r in OVERRIDE:                                    # Einzelzuordnung: vorhandene Felder ersetzen
                code, newval = OVERRIDE[r]; mpn, brand = info[code]
                for k_, v_ in (('LCSC', code), ('MPN', mpn), ('Manufacturer', brand)) + ((('Value', newval),) if newval else ()) + tuple(FIELDS.get(r, {}).items()):
                    blk = re.sub(r'(\(property "' + k_ + r'" ")[^"]*(")', lambda m_: m_.group(1) + v_ + m_.group(2), blk, count=1)
                out.append(s[pos:i] + blk); pos = j; done[r] = (code, mpn, brand, newval); continue
            if '(property "LCSC"' in blk: continue
            pre = re.match(r'[A-Z]+', r).group(0)
            key = next((k for k in ASSIGN if k[0] == pre and k[1] == val.group(1) and k[2] in fp.group(1)), None)
            if key is None: continue
            code = ASSIGN[key]; mpn, brand = info[code]
            at = re.search(r'\(at ([-\d.]+ [-\d.]+)', blk).group(1)
            k = blk.index('\n\t\t(pin ') + 1
            blk = blk[:k] + prop('LCSC', code, at) + prop('MPN', mpn, at) + prop('Manufacturer', brand, at) + blk[k:]
            out.append(s[pos:i] + blk); pos = j; done[r] = (code, mpn, brand, None)
        if out:
            open(sch, 'w').write(''.join(out) + s[pos:])
    print(f'Schaltplan: {len(done)} Bauteile mit LCSC/MPN/Manufacturer')
    for c, (m_, br) in sorted(info.items()): print(f'  {c}: {m_} ({br})')
    import subprocess, tempfile
    tmp = os.path.join(tempfile.mkdtemp(), 'done.json'); json.dump(done, open(tmp, 'w'))
    subprocess.run([KICAD_PY, os.path.abspath(__file__), '--board', tmp], check=True)


KICAD_PY = '/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3'


def board(tmp):
    done = json.load(open(tmp))
    import pcbnew
    b = pcbnew.LoadBoard('LandyHeater.kicad_pcb')
    for f in b.GetFootprints():
        if f.GetReference() in done:
            code, mpn, brand, newval = done[f.GetReference()]
            if newval: f.SetValue(newval)
            for k, v in (('LCSC', code), ('MPN', mpn), ('Manufacturer', brand)) + tuple(FIELDS.get(f.GetReference(), {}).items()):
                f.SetField(k, v)
                [x for x in f.GetFields() if x.GetName() == k][0].SetVisible(False)
    b.Save('LandyHeater.kicad_pcb')
    print(f'Platine: Felder an {sum(1 for f in b.GetFootprints() if f.GetReference() in done)} Footprints gesetzt', flush=True)
    os._exit(0)


if __name__ == '__main__':
    if '--board' in sys.argv: board(sys.argv[sys.argv.index('--board') + 1])
    else: main()
