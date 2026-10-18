"""Rev C, Phase 3 – Routbarkeits-Probelauf (nur Bewertung, Projektplatine bleibt ohne Leiterbahnen).

Wie der Rev-B-Probelauf (Platzierung_2_Bericht.md, Abschnitt 10, Lauf 9), auf einer Kopie in <repo>/build/trial_revc:
 1. Kopie von Platine, Projekt (Netzklassen: Abstand/Breite wie tools/freeroute.py) und Regeln.
 2. Außenlagen-GND (L1/L4) und die alten L3-Flächen entfernen; L2 GND bleibt; L3 als Versorgungslage (kein Routing).
 3. tools/trial_plane_fanout.py --l3-split-revc: Ebenen-Vias an allen SMD-Pads von GND/3V3_CORE/VIN_SYS, L3 geteilt.
 4. DSN-Export, Freerouting 2.1.0 (Optimierer aus, Viakosten 8), SES-Import.
 5. KiCad-DRC mit den Projektregeln auf der Kopie: Verletzungen und offene Verbindungen.
Aufruf (KiCad-Python, Projektordner): python3 tools/trial_route_revc.py LandyHeater.kicad_pcb [Laufzeit hh:mm:ss] [Läufe]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.abspath(os.path.join(HERE, '..', '..', 'build', 'trial_revc'))
JAVA = '/opt/homebrew/opt/openjdk@21/bin/java'
JAR = os.path.expanduser('~/.kicad-mcp/freerouting.jar')
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
CLASS = {'Default': (0.2, 0.2), 'Extern': (0.2, 0.3), 'Power': (0.2, 0.4), 'USB': (0.15, 0.25)}


def stage(name, *a):
    subprocess.run([sys.executable, os.path.abspath(__file__), '--stage', name] + list(a), check=True)


def st_prepare(wp):
    b = pcbnew.LoadBoard(wp)
    gone = [z for z in b.Zones() if z.GetZoneName() in ('GND L1', 'GND L4', 'VIN_SYS L3', '3V3 L3')]
    b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    for z in gone: b.Remove(z)
    b.Save(wp); os._exit(0)


def st_export(wp, dsn):
    ok = pcbnew.ExportSpecctraDSN(pcbnew.LoadBoard(wp), dsn); print('DSN-Export:', ok, flush=True); os._exit(0 if ok else 1)


def st_import(wp, ses):
    b = pcbnew.LoadBoard(wp); ok = pcbnew.ImportSpecctraSES(b, ses)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(wp); print('SES-Import:', ok, flush=True); os._exit(0 if ok else 1)


def main(path, timeout, tries):
    path = os.path.abspath(path); proj = os.path.splitext(path)[0]
    os.makedirs(WORK, exist_ok=True)
    wp = os.path.join(WORK, 'trial.kicad_pcb')
    shutil.copy(path, wp); shutil.copy(proj + '.kicad_dru', os.path.join(WORK, 'trial.kicad_dru'))
    pro = json.load(open(proj + '.kicad_pro'))
    for c in pro['net_settings']['classes']:
        c['clearance'], c['track_width'] = CLASS[c['name']]
    json.dump(pro, open(os.path.join(WORK, 'trial.kicad_pro'), 'w'), indent=2)
    stage('prepare', wp)
    subprocess.run([sys.executable, os.path.join(HERE, 'trial_plane_fanout.py'), wp, '--l3-split-revc'], check=True)
    dsn = os.path.join(WORK, 'trial.dsn')
    stage('export', wp, dsn)
    best = None
    h, m_, s_ = map(int, timeout.split(':'))
    for k in range(tries):
        out, lg = os.path.join(WORK, f'trial_{k}.ses'), os.path.join(WORK, f'freerouting_{k}.log')
        if os.path.exists(out): os.remove(out)
        pr = subprocess.Popen([JAVA, '-jar', JAR, '-de', dsn, '-do', out, '--router.optimizer.enabled=false',
                               f'--router.job_timeout={timeout}', '--router.scoring.via_costs=8', '--gui.enabled=false',
                               '--usage_and_diagnostic_data.disable_analytics=true'],
                              stdout=open(lg, 'w'), stderr=subprocess.STDOUT, cwd=WORK)
        try:
            pr.wait(timeout=h * 3600 + m_ * 60 + s_ + 60)
        except subprocess.TimeoutExpired:
            pr.kill(); pr.wait()
        m = re.findall(r'"incomplete_count": (\d+)', open(lg).read())
        n_open = int(m[-1]) if m and os.path.exists(out) else 10 ** 6
        print(f'Lauf {k + 1}/{tries}: {n_open} offen (Freerouting)', flush=True)
        if os.path.exists(out) and (best is None or n_open < best[0]): best = (n_open, out)
    stage('import', wp, best[1])
    # DRC mit den echten Projekt-Netzklassen (die Probelauf-Klassen 0,2 mm würden die U3-Ausnahmeregel überdecken)
    shutil.copy(proj + '.kicad_pro', os.path.join(WORK, 'trial.kicad_pro'))
    rpt = os.path.join(WORK, 'drc.json')
    subprocess.run([CLI, 'pcb', 'drc', '--format', 'json', '--severity-error', '-o', rpt, wp],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open(rpt))
    viol = [v for v in d['violations']]
    unc = d.get('unconnected_items', [])
    print(f'DRC (Fehler): {len(viol)} Verletzungen, {len(unc)} offene Verbindungen')
    from collections import Counter
    print('  Verletzungen:', dict(Counter(v['type'] for v in viol)))
    for u in unc: print('  offen:', ' | '.join(i['description'][:70] for i in u['items']))


if __name__ == '__main__':
    if '--stage' in sys.argv:
        i = sys.argv.index('--stage')
        {'prepare': st_prepare, 'export': st_export, 'import': st_import}[sys.argv[i + 1]](*sys.argv[i + 2:])
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '00:05:00', int(sys.argv[3]) if len(sys.argv) > 3 else 2)
