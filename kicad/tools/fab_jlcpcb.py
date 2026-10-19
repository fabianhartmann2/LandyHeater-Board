"""Fertigungsdaten für JLCPCB (Rev B Phase 5, Rev C Phase 4): Gerber + Bohrdaten (ZIP), Bestückungs-BOM und Bestückungsliste (CPL).

- Gerber: 4 Kupferlagen, Lötstopp, Paste, Bestückungsdruck, Kontur; Protel-Dateiendungen, ohne X2/Netzattribute,
  Lötstopp vom Bestückungsdruck abgezogen (JLCPCB-Empfehlung für KiCad).
- Bohrdaten: Excellon, mm, Langlöcher als Fräsweg (route), getrennte Dateien für durchkontaktierte/nicht durchkontaktierte Bohrungen, Bohrplan.
- BOM (JLCPCB-Format „Comment, Designator, Footprint, LCSC Part #") und CPL („Designator, Mid X, Mid Y, Layer,
  Rotation") ohne: DNP-Teile, Testpunkte, Befestigungslöcher, Passermarken und HAND (vom Auftraggeber selbst gelötet).
- Drehkorrekturen der CPL: Community-Tabelle JLCKicadTools/cpl_rotations_db.csv als Ausgangspunkt, korrigiert nach
  der JLCPCB-Bestückungsvorschau (siehe ROT/ROT_REF); maßgeblich bleibt die Vorschau.

Aufruf (KiCad-Python, Projektordner): python3 tools/fab_jlcpcb.py   → output/jlcpcb/
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
OUT = 'output/jlcpcb'
REV = 'RevC'                         # Dateinamen
HAND = {'J1', 'J2', 'J3', 'J4', 'U4'}   # Molex Nano-Fit (Entscheidung 15.10.2026) und Rev C U4 ESP32-Modul (19.10.2026,
                                       # JLCPCB „Economic“ bestückt es nicht): Auftraggeber bestellt und lötet selbst
LAYERS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
# Drehkorrekturen (KiCad-Drehsinn, gegen den Uhrzeigersinn positiv). Ausgangspunkt war die Community-Tabelle
# JLCKicadTools/cpl_rotations_db.csv; korrigiert nach der JLCPCB-Bestückungsvorschau vom 15.10.2026 (Pin-1-Punkt bzw.
# +/−-Markierung der JLCPCB-Bauteile gegen unsere Pads):
#   SOT-23 (BAS116, PESD, 2N7002K): Tabelle −90° → Körper quer zu den Pads; richtig 180°
#   SOT-23-6: U5 (TPS3808, C51886189) mit −90° richtig; U9 (BCR421, C154739) braucht 180°
#   SOT-353 (U8), VSSOP-8 (U7), Texas DRT-3 (U1): je −90°;  CP_Elec (C1): 0° (Tabelle 180° → Plus vertauscht)
#   SOT-23-5 (U10, neu 16.10.2026): −90° wie SOT-23-6 (gleiche Pin-1-Lage) – in der nächsten Vorschau zu bestätigen;
#   D_SMB (D1, D7) und SOD-323/SOD-523: ohne Korrektur (in der Vorschau vom 15.10.2026 unauffällig bzw. wie SOD-523)
ROT = [(r'^SOT-23$', 180), (r'^SOT-23-5', -90), (r'^SOT-23-6', 180), (r'^SOT-353', -90), (r'^VSSOP-8_', -90), (r'^Texas_DRT-3', -90),
       (r'^SOT-223', 180), (r'^SC-74-6', 180), (r'^SOIC-8_', -90), (r'^SOT-89-3', 180)]
# Rev C, JLCPCB-Bestückungsvorschau 19.10.2026 (pinker Pin-1-Punkt gegen unsere Pads): SOT-23-6 SRV05-4 (U1, U11–U13)
# braucht 180° (nicht −90° wie TPS3808 in Rev B), SOIC-8 PCF8563T (U6) −90°, SOT-89-3 78L05 (U10) 180°.
# Bestätigt unverändert: SOT-23 (Q1–Q16), VQFN-HR U3, alle Dioden/LEDs, C1.
ROT_REF = {}


def correction(fp):
    best = None
    for pat, rot in ROT:
        m = re.match(pat, fp)
        if m and (best is None or len(m.group(0)) > best[0]): best = (len(m.group(0)), rot)
    return best[1] if best else 0


def skip(ref, dnp):
    return dnp or ref in HAND or ref.startswith(('TP', 'H', 'FID'))


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    gdir = os.path.join(OUT, 'gerber'); os.makedirs(gdir)
    pcb, sch = 'LandyHeater.kicad_pcb', 'LandyHeater.kicad_sch'
    run = lambda *a: subprocess.run([CLI, *a], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    run('pcb', 'export', 'gerbers', '--layers', LAYERS, '--no-x2', '--no-netlist', '--subtract-soldermask',
        '--check-zones', '-o', gdir + '/', pcb)
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-zeros-format', 'decimal',
        '--excellon-oval-format', 'route', '--excellon-separate-th', '--generate-map', '--map-format', 'gerberx2', '--drill-origin', 'absolute', '-o', gdir + '/', pcb)
    with zipfile.ZipFile(os.path.join(OUT, f'LandyHeater_{REV}_Gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(gdir)): z.write(os.path.join(gdir, f), f)

    # BOM aus dem Schaltplan
    tmp = os.path.join(tempfile.mkdtemp(), 'n.xml')
    run('sch', 'export', 'netlist', '--format', 'kicadxml', '-o', tmp, sch)
    groups = defaultdict(list); missing = []; comments = {}; mpns = {}
    for c in ET.parse(tmp).getroot().iter('comp'):
        ref = c.get('ref'); props = {p.get('name') for p in c.iter('property')}
        if skip(ref, 'dnp' in props) or 'exclude_from_bom' in props: continue
        f = {x.get('name'): x.text for x in c.iter('field')}
        code = f.get('LCSC') or ''
        if not code: missing.append(ref)
        # eine Zeile je LCSC-Nummer: gleiche Teile mit verschiedenen Werten (SW1–3 RESET/BOOT/DIAG) würde JLCPCB sonst
        # je Zeile mit der Gesamtmenge berechnen (Angebot 16.10.2026: 3 × 15 Taster statt 15)
        fp = (c.findtext('footprint') or '').split(':')[-1]
        key = (fp, code, '' if code else c.findtext('value'))
        groups[key].append(ref); comments.setdefault(key, set()).add(c.findtext('value')); mpns[key] = f.get('MPN') or c.findtext('value')
    nat = lambda r: (re.match(r'[A-Z]+', r).group(0), int(re.sub(r'\D', '', r) or 0))
    with open(os.path.join(OUT, f'LandyHeater_{REV}_BOM_JLCPCB.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for key, refs in sorted(groups.items(), key=lambda x: nat(sorted(x[1], key=nat)[0])):
            fp, code = key[0], key[1]
            val = next(iter(comments[key])) if len(comments[key]) == 1 else mpns[key]
            w.writerow([val, ','.join(sorted(refs, key=nat)), fp, code])

    # CPL aus der Platine (Bauteilmitte = Footprint-Ursprung; Y nach oben wie in KiCad-Positionsdateien)
    import pcbnew
    b = pcbnew.LoadBoard(pcb); mm = pcbnew.ToMM
    org = b.GetDesignSettings().GetAuxOrigin()
    rows, corr = [], []
    for f in b.GetFootprints():
        ref = f.GetReference()
        if skip(ref, f.IsDNP()) or f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES: continue
        fpname = f.GetFPID().GetLibItemName().wx_str()
        c = ROT_REF.get(ref, correction(fpname)); rot = (f.GetOrientationDegrees() + c) % 360
        if c: corr.append(f'{ref} ({fpname}): {c:+d}°')
        x, y = mm(f.GetPosition().x - org.x), -mm(f.GetPosition().y - org.y)
        rows.append([ref, f'{x:.4f}mm', f'{y:.4f}mm', 'Bottom' if f.IsFlipped() else 'Top', f'{rot:.1f}'])
    with open(os.path.join(OUT, f'LandyHeater_{REV}_CPL_JLCPCB.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for r in sorted(rows, key=lambda r: nat(r[0])): w.writerow(r)
    print(f'Gerber/Bohrdaten: {len(os.listdir(gdir))} Dateien → {OUT}/LandyHeater_{REV}_Gerber.zip')
    print(f'BOM: {len(groups)} Positionen, {sum(len(v) for v in groups.values())} Bauteile; ohne LCSC: {missing or "keine"}')
    print(f'CPL: {len(rows)} Bauteile; Drehkorrekturen: {len(corr)}')
    for c in corr: print('   ', c)
    sys.stdout.flush(); os._exit(0)


if __name__ == '__main__':
    main()
