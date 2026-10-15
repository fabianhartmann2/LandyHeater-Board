"""BOM-Prüfung für die JLCPCB-Bestückung (Phase 5): jede LCSC-Nummer aus dem Schaltplan wird live abgefragt.

- LCSC (wmsc.lcsc.com, öffentliche Produktdaten): Hersteller-Teilenummer, Hersteller, Gehäuse, Lager.
- JLCPCB (Teilesuche, exakter Treffer auf die LCSC-Nummer): Bibliothekstyp Basic / Extended / Preferred Extended,
  JLCPCB-Lager.
Geprüft wird: LCSC-Nummer vorhanden, Hersteller-Teilenummer passt zum Feld MPN, Lager ≥ Bedarf (Stückzahl × Platinen).
Netzliste wird mit kicad-cli aus dem Schaltplan erzeugt. Nur lesende Abfragen.

Aufruf (System-Python): python3 tools/check_bom.py LandyHeater.kicad_sch [Platinenzahl] [--md Ausgabe.md]
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
UA = {'User-Agent': 'Mozilla/5.0 (LandyHeater BOM check)'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def lcsc_info(code):
    try:
        d = json.loads(get(f'https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}')).get('result') or {}
    except Exception as e:
        return {'error': str(e)}
    return {'mpn': d.get('productModel'), 'brand': d.get('brandNameEn'), 'package': d.get('encapStandard'),
            'lcsc_stock': d.get('stockNumber'), 'name': d.get('productNameEn')}


def jlc_info(code):
    """Bibliothekstyp und Lager über die JLCPCB-Teilesuche (exakter Treffer auf die LCSC-Nummer)."""
    body = json.dumps({'currentPage': 1, 'pageSize': 10, 'keyword': code}).encode()
    req = urllib.request.Request('https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList',
                                 data=body, headers={'Content-Type': 'application/json', **UA})
    try:
        lst = json.loads(urllib.request.urlopen(req, timeout=30).read())['data']['componentPageInfo']['list'] or []
    except Exception as e:
        return {'jlc_error': str(e)}
    for p in lst:
        if p.get('componentCode') == code:
            t = 'Basic' if p.get('componentLibraryType') == 'base' else 'Extended'
            if t == 'Extended' and p.get('preferredComponentFlag') is True: t = 'Preferred'
            return {'type': t, 'jlc_stock': p.get('stockCount')}
    return {'type': '?', 'jlc_stock': None}

def bom(sch):
    out = os.path.join(tempfile.mkdtemp(), 'n.xml')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', out, sch], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    g = defaultdict(list)
    for c in ET.parse(out).getroot().iter('comp'):
        ref = c.get('ref')
        if ref.startswith(('TP', 'H', 'FID')): continue
        f = {x.get('name'): x.text for x in c.iter('field')}
        props = {p.get('name') for p in c.iter('property')}
        if 'dnp' in props or 'exclude_from_bom' in props: continue
        g[(f.get('LCSC') or '', c.findtext('value'), (c.findtext('footprint') or '').split(':')[-1], f.get('MPN') or '')].append(ref)
    return g


def main(sch, boards, md):
    rows = []
    for (code, val, fp, mpn), refs in sorted(bom(sch).items(), key=lambda x: x[1][0]):
        need = len(refs) * boards
        r = {'refs': ','.join(refs), 'value': val, 'fp': fp, 'lcsc': code, 'mpn_sch': mpn, 'qty': len(refs), 'need': need}
        if code:
            r.update(lcsc_info(code)); r.update(jlc_info(code)); time.sleep(0.4)
        issues = []
        if not code: issues.append('keine LCSC-Nummer')
        else:
            if r.get('mpn') and mpn and r['mpn'].replace(' ', '').upper() != mpn.replace(' ', '').upper() and not r['mpn'].upper().startswith(mpn.upper()):
                issues.append(f'MPN abweichend (LCSC: {r["mpn"]})')
            st = r.get('jlc_stock') if r.get('jlc_stock') is not None else r.get('lcsc_stock')
            if st is not None and st < need: issues.append(f'Lager {st} < Bedarf {need}')
        r['issues'] = '; '.join(issues) or 'ok'
        rows.append(r)
        print(f"{r['refs'][:30]:30} {val[:14]:14} {code or '-':10} {r.get('type','-'):9} JLC {str(r.get('jlc_stock','-')):>8} LCSC {str(r.get('lcsc_stock','-')):>8}  {r.get('mpn') or '-'} | {r['issues']}", flush=True)
    if md:
        with open(md, 'w') as f:
            f.write(f'| Referenzen | Wert | LCSC | Hersteller-Nr. (LCSC) | Hersteller | Typ | Lager JLCPCB | Bedarf ({boards} Platinen) | Befund |\n|---|---|---|---|---|---|---|---|---|\n')
            for r in rows:
                f.write(f"| {r['refs']} | {r['value']} | {r['lcsc'] or '–'} | {r.get('mpn') or '–'} | {r.get('brand') or '–'} | {r.get('type','–')} | {r.get('jlc_stock','–')} | {r['need']} | {r['issues']} |\n")
    return 0


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    md = sys.argv[sys.argv.index('--md') + 1] if '--md' in sys.argv else None
    if md in a: a.remove(md)
    sys.exit(main(a[0], int(a[1]) if len(a) > 1 else 5, md))
