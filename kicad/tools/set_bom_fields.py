"""Bestellfelder (LCSC, MPN, Manufacturer) aller bestückten Bauteile setzen – Rev C (Kostensenkung), Freigabe 17.10.2026.

Rev C: JLCPCB-Basic-Teile wo immer möglich (RevC_Phase1_Bauteilkonzept.md). Zuordnung
  - je Präfix/Wert/Gehäuse in ASSIGN,
  - je Referenz in OVERRIDE (setzt zusätzlich den Wert, wenn angegeben).
Die Zuordnung ist verbindlich: vorhandene LCSC/MPN/Manufacturer-Felder werden ersetzt, fehlende eingefügt.
Hersteller und Hersteller-Teilenummer werden live abgefragt (LCSC, sonst JLCPCB-Teilesuche), damit sie zur LCSC-Nummer
passen. FIELDS setzt weitere Felder (Spez, Description) je Referenz.

Geschrieben wird nur in die Schaltplanblätter. Die Platine übernimmt die Felder beim Abgleich aus dem Schaltplan
(Phase 3); mit --board werden sie zusätzlich direkt in vorhandene Footprints geschrieben.

Aufruf (System-Python wegen HTTPS-Zertifikaten, Projektordner): python3 tools/set_bom_fields.py [--board]
"""
import glob
import json
import os
import re
import sys
import urllib.request

# (Präfix, Wert, Footprint-Teilstring) -> LCSC (alle JLCPCB Basic, außer wo vermerkt)
ASSIGN = {
    # Widerstände 0603, 1 %
    ('R', '0R', '0603'): 'C21189', ('R', '1R', '0603'): 'C22936', ('R', '10R', '0603'): 'C22859', ('R', '22R', '0603'): 'C23345',
    ('R', '51R', '0603'): 'C23197', ('R', '100R', '0603'): 'C22775', ('R', '510R', '0603'): 'C23193',
    ('R', '1k', '0603'): 'C21190', ('R', '1.8k', '0603'): 'C4177', ('R', '3.3k', '0603'): 'C22978',
    ('R', '4.7k', '0603'): 'C23162', ('R', '5.1k', '0603'): 'C23186', ('R', '10k', '0603'): 'C25804',
    ('R', '12k', '0603'): 'C22790', ('R', '100k', '0603'): 'C25803', ('R', '150k', '0603'): 'C22807', ('R', '220k', '0603'): 'C22961',
    ('R', '1M', '0603'): 'C22935',
    # Kondensatoren
    ('C', '10pF', '0603'): 'C1634', ('C', '18pF', '0603'): 'C1647', ('C', '10nF', '0603'): 'C57112',
    ('C', '100nF', '0603'): 'C14663', ('C', '470nF', '0603'): 'C1623', ('C', '1uF', '0603'): 'C15849',
    ('C', '4.7uF', '0603'): 'C19666', ('C', '1uF', '0805'): 'C28323', ('C', '10uF', '0805'): 'C15850',
    ('C', '2.2uF', '1206'): 'C50254', ('C', '4.7uF', '1206'): 'C29823', ('C', '22uF', '1206'): 'C12891',
    ('C', '47uF', 'CP_Elec'): 'C2895270',                                       # Extended (V-01: C1 bleibt)
    ('FB', '600R', '0805'): 'C1017',
    # Halbleiter
    ('Q', 'AO3400A', 'SOT-23'): 'C20917', ('Q', 'AO3401A', 'SOT-23'): 'C15127', ('Q', '2N7002', 'SOT-23'): 'C8545',
    ('Q', 'MMBT5401', 'SOT-23'): 'C8326',
    ('D', '1N4148WS', 'SOD-323'): 'C2128', ('D', 'B5819W', 'SOD-123'): 'C8598', ('D', 'SS210', 'D_SMA'): 'C14996',
    ('D', 'rot', 'LED_0603'): 'C2286',
    ('D', 'SMBJ18CA', 'D_SMB'): 'C78413',                                       # Extended
    ('U', 'SRV05-4', 'SOT-23-6'): 'C85364',                                     # Preferred (gebührenfrei)
    ('U', 'PCF8563T', 'SOIC-8'): 'C7440',                                       # Preferred (gebührenfrei)
    ('U', '78L05', 'SOT-89'): 'C71136',
    ('Y', '32.768kHz', '3215'): 'C32346',
    ('SW', 'RESET', 'TS-1187A'): 'C318884', ('SW', 'BOOT', 'TS-1187A'): 'C318884', ('SW', 'DIAG', 'TS-1187A'): 'C318884',
}

# Einzelzuordnungen (Wertänderungen Rev C; Phase 1 Abschnitt 2)
OVERRIDE = {
    'C6': ('C29823', '4.7uF'),                    # Buck-Eingang 2 × 4,7 µF 50 V X7R (C6, C28)
    'C10': ('C29823', '4.7uF'), 'C11': ('C29823', '4.7uF'),
    'C12': ('C12891', '22uF'), 'C13': ('C12891', '22uF'),
    'C8': ('C28323', '1uF'),                      # VCC LMR43610
    'C26': ('C50254', '2.2uF'),                   # Störspannung 1 MHz (V-04)
    'D2': ('C14996', 'SS210'),                    # Verpolschutz 100 V (V-01, Puls 1)
    'L1': ('C167966', '8.2uH'),                   # TI Tab. 9-2 (1 MHz, 3,3 V): Welligkeit 22–40 % bei 10–16 V inkl. ±20 % (V-04)
}
# weitere Felder je Referenz
X7R50_1206 = 'X7R 50 V 1206'
FIELDS = {
    'U3': {'Description': 'Buck 3..36 V, 1 A, fest 3,3 V, 1 MHz, Auto-PFM/FPWM ueber MODE/SYNC, ohne Spread Spectrum (V-04)'},
    'L1': {'Description': 'Inductor 8,2 uH +-20 %, DCR max 62 mOhm, Isat min 2,7 A >= IPEAKMAX 2,1 A (TI SNVSBY5B Tab. 9-2: 1 MHz, 3,3 V)'},
    'C6': {'Spez': X7R50_1206}, 'C28': {'Spez': X7R50_1206},
    'C10': {'Spez': X7R50_1206}, 'C11': {'Spez': X7R50_1206},
    'C29': {'Spez': X7R50_1206}, 'C30': {'Spez': X7R50_1206}, 'C31': {'Spez': X7R50_1206},
    'C12': {'Spez': 'X5R 25 V 1206'}, 'C13': {'Spez': 'X5R 25 V 1206'},
    'C8': {'Spez': 'X7R 50 V 0805'},
    'C26': {'Spez': 'X7R 50 V 1206, 2,2 uF (Stoerspannung 1 MHz, V-04)'},
    'C27': {'Spez': 'X5R 25 V 0805, Ausgang U10 (78L05)'},
    'D2': {'Description': 'Schottky 100 V, 2 A, SMA (Verpolschutz, V-01)'},
    'D22': {'Description': 'Sperrdiode vor U10 (78L05): negative Pulse an J2.1'},
    'Q1': {'Description': 'N-Kanal-MOSFET 60 V, 0,115 A, SOT-23'},
    'Q11': {'Description': 'PNP 150 V, Strombegrenzer 1-Wire (Ube/R40 = 60 mA, V-05 C)'},
    'Q13': {'Description': 'PNP 150 V, Ring-LED-Stromquelle (V-05 B)'},
    'Q14': {'Description': 'PNP 150 V, Strombegrenzer Ring-LED (Ube/61 Ohm = 10 mA, V-05 B)'},
    'U10': {'Description': 'Festspannungsregler 5 V, 100 mA, VIN max. 30 V (AUTOTERM-Pull-up)'},
    'U6': {'Description': 'RTC I2C, 0,25 uA, Quarz 32,768 kHz (Y1, CL 12,5 pF), Trimm C16 an OSCI'},
    'Y1': {'Description': 'Quarz 32,768 kHz, CL 12,5 pF, ESR 70 kOhm, +-20 ppm (PCF8563: CL 7..12,5 pF, Rs <= 100 kOhm)'},
}


def lcsc(code):
    req = urllib.request.Request(f'https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}', headers={'User-Agent': 'Mozilla/5.0'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=30).read())['result']
        if d: return d['productModel'], d['brandNameEn']
    except Exception:
        pass
    # nicht bei LCSC gelistet (z. B. reine JLCPCB-Basic-Teile wie C1017) → JLCPCB-Teilesuche
    body = json.dumps({'currentPage': 1, 'pageSize': 5, 'keyword': code}).encode()
    req = urllib.request.Request('https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList',
                                 data=body, headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    for p in json.loads(urllib.request.urlopen(req, timeout=30).read())['data']['componentPageInfo']['list'] or []:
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


def symbols(s):
    """(start, end) aller platzierten Symbole (oberste Ebene, beide Schreibweisen: KiCad und mehrzeilig/einzeilig)."""
    i = s.index('(kicad_sch') + 1; end = block_end(s, i - 1) - 1
    while True:
        m = re.compile(r'\(([a-z_]+)').search(s, i)
        if not m or m.start() >= end: return
        a = m.start(); b = block_end(s, a)
        if m.group(1) == 'symbol': yield a, b
        i = b


def prop(k, v, at, indent):
    t = indent
    return (f'{t}(property "{k}" "{v}"\n{t}\t(at {at} 0)\n{t}\t(hide yes)\n{t}\t(show_name no)\n{t}\t(do_not_autoplace no)\n'
            f'{t}\t(effects\n{t}\t\t(font\n{t}\t\t\t(size 1.27 1.27)\n{t}\t\t)\n{t}\t)\n{t})\n')


def set_prop(blk, k, v):
    """Feld k ersetzen oder (ausgeblendet) nach dem letzten vorhandenen Feld einfügen."""
    if f'(property "{k}" ' in blk:
        return re.sub(r'(\(property "' + re.escape(k) + r'" ")[^"]*(")', lambda m_: m_.group(1) + v + m_.group(2), blk, count=1)
    last = blk.rindex('(property ')
    j = block_end(blk, last)
    indent = blk[blk.rindex('\n', 0, last) + 1:last]
    at = re.search(r'\(at ([-\d.]+ [-\d.]+)', blk).group(1)
    return blk[:j] + '\n' + prop(k, v, at, indent).rstrip('\n') + blk[j:]


def main():
    info = {c: lcsc(c) for c in sorted(set(ASSIGN.values()) | {v[0] for v in OVERRIDE.values()})}
    done, missing = {}, []
    for sch in sorted(glob.glob('*.kicad_sch')):
        s = open(sch).read(); out = []; pos = 0
        for a, b in symbols(s):
            blk = s[a:b]
            ref = re.search(r'\(property "Reference" "([^"]+)"', blk); val = re.search(r'\(property "Value" "([^"]+)"', blk)
            fp = re.search(r'\(property "Footprint" "([^"]*)"', blk)
            if not (ref and val and fp): continue
            r = ref.group(1)
            if r.startswith('#') or '(in_bom no)' in blk or '(dnp yes)' in blk or r[0] == 'J': continue
            if r in OVERRIDE:
                code, newval = OVERRIDE[r]
            else:
                pre = re.match(r'[A-Z]+', r).group(0); newval = None
                key = next((k for k in ASSIGN if k[0] == pre and k[1] == val.group(1) and k[2] in fp.group(1)), None)
                if key is None:
                    if '(property "LCSC"' not in blk: missing.append(r)
                    continue
                code = ASSIGN[key]
            mpn, brand = info[code]
            for k_, v_ in (('LCSC', code), ('MPN', mpn), ('Manufacturer', brand)) + ((('Value', newval),) if newval else ()) \
                    + tuple(FIELDS.get(r, {}).items()):
                blk = set_prop(blk, k_, v_)
            out.append(s[pos:a] + blk); pos = b; done[r] = (code, mpn, brand, newval)
        if out:
            open(sch, 'w').write(''.join(out) + s[pos:])
    print(f'Schaltplan: {len(done)} Bauteile mit LCSC/MPN/Manufacturer')
    for c, (m_, br) in sorted(info.items()): print(f'  {c}: {m_} ({br})')
    if missing: raise SystemExit(f'ohne Zuordnung: {", ".join(sorted(missing))}')
    if '--board' in sys.argv:
        import subprocess, tempfile
        tmp = os.path.join(tempfile.mkdtemp(), 'done.json'); json.dump(done, open(tmp, 'w'))
        subprocess.run([KICAD_PY, os.path.abspath(__file__), '--board-run', tmp], check=True)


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
    if '--board-run' in sys.argv: board(sys.argv[sys.argv.index('--board-run') + 1])
    else: main()
