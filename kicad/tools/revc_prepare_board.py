"""Rev C, Phase 3 – Platine für die vollständige Neuplatzierung vorbereiten (Freigabe Auftraggeber 17.10.2026:
„Full re-place and re-route“).

- entfernt sämtliches Routing (Bahnen, Bögen, Vias) – wird nach freigegebener Platzierung neu geroutet,
- entfernt Footprints, die im Rev-C-Schaltplan nicht mehr vorkommen (z. B. eFuse U2, Supervisor U5, TXU0202 U7),
  außer Befestigungslöchern (H*) und Passermarken (FID*),
- entfernt die lokalen Routing-Kupferflächen von Rev B (Zonenname „R: …“) und den Rev-B-Bestückungsdruck
  (Gruppe aus tools/silkscreen.py), die an die alte Lage gebunden sind,
- lässt Kontur, Lagenaufbau, Netzklassen, Regeln, Lagenflächen (GND L1/L2/L4, L3) und Sperrflächen unverändert.
Danach: tools/sync_from_schematic.py (neue Footprints, Werte, Felder, Netze).

Aufruf (KiCad-Python, Projektordner): python3 tools/revc_prepare_board.py LandyHeater.kicad_pcb
"""
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import pcbnew

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'


def sch_refs(sch):
    out = os.path.join(tempfile.mkdtemp(), 'n.xml')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', out, sch], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {c.get('ref') for c in ET.parse(out).getroot().iter('comp')}


def main(path):
    refs = sch_refs(os.path.splitext(path)[0] + '.kicad_sch')
    b = pcbnew.LoadBoard(path)
    tracks = list(b.GetTracks())
    gone = [f for f in b.GetFootprints()
            if f.GetReference() not in refs and not f.GetReference().startswith(('H', 'FID'))]
    print(f'Routing entfernt: {len(tracks)} Elemente (Bahnen/Bögen/Vias)')
    print('Footprints entfernt (nicht mehr im Schaltplan):', ', '.join(sorted(f.GetReference() for f in gone)) or '–')
    for g in list(b.Groups()):
        for t in tracks:
            if t.GetParentGroup() is not None and t.GetParentGroup() == g: g.RemoveItem(t)
    silk = [g for g in b.Groups() if g.GetName() == 'Bestückungsdruck (tools/silkscreen.py)']
    silk_items = [it for g in silk for it in g.GetItems()]
    print(f'Bestückungsdruck Rev B entfernt: {len(silk_items)} Elemente (wird nach dem Routing neu erzeugt, E-02)')
    rzones = [z for z in b.Zones() if z.GetZoneName().startswith('R: ')]
    print('Routing-Flächen entfernt:', ', '.join(z.GetZoneName() for z in rzones) or '–')
    for t in tracks: b.Remove(t)
    for z in rzones: b.Remove(z)
    for f in gone: b.Remove(f)
    for it in silk_items + silk: b.Remove(it)
    b.Save(path)
    sys.stdout.flush()
    os._exit(0)


if __name__ == '__main__':
    main(sys.argv[1])
