"""Platine aus dem Schaltplan aktualisieren (entspricht „Platine aus Schaltplan aktualisieren“ in KiCad, reproduzierbar).

- Bauteile, die im Schaltplan neu sind, werden aus der Bibliothek geladen (Lage: Parkposition links unterhalb der
  Platine; die endgültige Lage setzt tools/place_v2.py).
- Bauteile mit geändertem Footprint werden ersetzt (Position/Drehung bleiben; Felder aus dem Schaltplan).
- Wert und Felder (LCSC, MPN, Manufacturer, Description ...) werden übernommen, Schaltplan-Verknüpfung (Pfad) gesetzt,
  ebenso die Bestückungsattribute DNP und „nicht in Stückliste“.
- Pad-Netze werden aus der Netzliste gesetzt. Kupfer (Bahnen, Vias, Flächen) eines alten Netzes, dessen Pads
  geschlossen in genau ein neues Netz übergehen, wird umbenannt; Kupfer eines aufgeteilten oder entfallenen Netzes
  wird entfernt (muss neu geroutet werden). Mit --drop NETZ ... wird zusätzlich das freie Kupfer (nicht in einer
  von den Routing-Skripten neu erzeugten Gruppe, also z. B. Freerouting) der genannten Netze entfernt, z. B. weil Bauteile verschoben werden; mit
  --area X0 Y0 X1 Y1 (mm) nur Elemente, die das Rechteck berühren.
Bauteile auf der Platine ohne Gegenstück im Schaltplan werden nur gemeldet (Testpunkte/Löcher sind im Schaltplan).

Aufruf (KiCad-Python, Projektordner): python3 tools/sync_from_schematic.py LandyHeater.kicad_pcb [--area X0 Y0 X1 Y1] [--drop NETZ ...]
"""
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import pcbnew

CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
STD = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL = {'LandyHeater': os.path.join(HERE, '..', 'libraries', 'LandyHeater.pretty')}
SKIP_FIELDS = {'Reference', 'Value', 'Footprint', 'Datasheet', 'Description'}


def netlist(sch):
    out = os.path.join(tempfile.mkdtemp(), 'n.xml')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', out, sch], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = ET.parse(out).getroot()
    comps = {}
    for c in r.iter('comp'):
        comps[c.get('ref')] = {
            'fp': c.findtext('footprint') or '', 'value': c.findtext('value'),
            'datasheet': c.findtext('datasheet') or '', 'desc': c.findtext('description') or '',
            'fields': {f.get('name'): f.text or '' for f in c.iter('field')},
            'path': c.find('sheetpath').get('tstamps') + c.findtext('tstamps').split()[0] if c.find('sheetpath') is not None else None,
            'sheetname': c.find('sheetpath').get('names'),
            # Bestückungsattribute aus dem Schaltplan (Rev C: C4 war in Rev B DNP, ist jetzt bestückt)
            'dnp': any(p.get('name') == 'dnp' for p in c.iter('property')),
            'no_bom': any(p.get('name') == 'exclude_from_bom' for p in c.iter('property')),
        }
    pads = {}
    for n in r.iter('net'):
        for nd in n.iter('node'):
            pads[(nd.get('ref'), nd.get('pin'))] = n.get('name')
    return comps, pads


def unescape(n):
    for k, v in (('{slash}', '/'), ('{backslash}', '\\'), ('{colon}', ':'), ('{lt}', '<'), ('{gt}', '>'), ('{dblquote}', '"')):
        n = n.replace(k, v)
    return n


def load_fp(fpid):
    nick, name = fpid.split(':')
    f = pcbnew.FootprintLoad(LOCAL.get(nick, os.path.join(STD, nick + '.pretty')), name)
    if f is None: sys.exit(f'Footprint nicht gefunden: {fpid}')
    f.SetFPID(pcbnew.LIB_ID(nick, name))
    return f


def apply_fields(f, c, ref):
    f.SetReference(ref); f.SetValue(c['value'])
    for k, v in c['fields'].items():
        if k in SKIP_FIELDS: continue
        f.SetField(k, v); f.GetField(k).SetVisible(False)
    for k, v in (('Datasheet', c['datasheet']), ('Description', c['desc'])):
        if v in ('', '~'): continue
        f.SetField(k, v); f.GetField(k).SetVisible(False)
    if c['desc']: f.SetLibDescription(c['desc'])
    if c['path']: f.SetPath(pcbnew.KIID_PATH(c['path']))
    f.SetDNP(c['dnp']); f.SetExcludedFromBOM(c['no_bom'])


def stage_footprints(path, comps, state):
    """Stufe 1: Footprints hinzufügen/ersetzen; alte Pad-Netze sichern. BOARD.Remove() erst ganz am Ende
    (danach verliert die SWIG-Bindung die Typen der übrigen Objekte), Netze in Stufe 2 in einem neuen Prozess."""
    b = pcbnew.LoadBoard(path)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    log = []
    old_pad = {f'{f.GetReference()}|{p.GetNumber()}': p.GetNetname() for f in fps.values() for p in f.Pads() if p.GetNumber()}
    gone = []
    park = [100.0, 155.0]
    for ref, c in sorted(comps.items()):
        if not c['fp']: continue
        cur = fps.get(ref)
        curid = (cur.GetFPID().GetLibNickname().wx_str() + ':' + cur.GetFPID().GetLibItemName().wx_str()) if cur is not None else None
        if cur is not None and curid == c['fp']:
            if cur.GetValue() != c['value']: log.append(f'{ref}: Wert {cur.GetValue()} -> {c["value"]}')
            apply_fields(cur, c, ref); continue
        new = load_fp(c['fp']); new.SetParent(b); apply_fields(new, c, ref)
        b.Add(new)
        if cur is None:
            new.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(park[0]), pcbnew.FromMM(park[1]))); park[0] += 6
            log.append(f'{ref}: neu ({c["fp"]})')
        else:
            new.SetPosition(cur.GetPosition()); new.SetOrientation(cur.GetOrientation())
            if cur.GetLayer() != new.GetLayer(): new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
            log.append(f'{ref}: Footprint {curid} -> {c["fp"]}')
            gone.append(cur)
        fps[ref] = new
    for f in gone: b.Remove(f)
    b.Save(path)
    json.dump({'old_pad': old_pad, 'log': log}, open(state, 'w'))


def in_area(t, area):
    if area is None: return True
    x0, y0, x1, y1 = area
    pts = [t.GetStart(), t.GetEnd()] if t.GetClass() != 'PCB_VIA' else [t.GetPosition()]
    if len(pts) == 2:     # Segment: auch Mittelpunkte prüfen (lange Bahnen durch das Rechteck)
        a, b_ = pts; pts = [pcbnew.VECTOR2I(int(a.x + (b_.x - a.x) * k / 20), int(a.y + (b_.y - a.y) * k / 20)) for k in range(21)]
    return any(x0 <= pcbnew.ToMM(p.x) <= x1 and y0 <= pcbnew.ToMM(p.y) <= y1 for p in pts)


def stage_nets(path, comps, want, state, drop, area=None):
    st = json.load(open(state)); log = st['log']
    old_pad = {tuple(k.split('|', 1)): v for k, v in st['old_pad'].items()}
    b = pcbnew.LoadBoard(path)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    # 2. Pad-Netze aus der Netzliste
    netinfo = {}
    # Netzliste (XML) liefert Namen unmaskiert ("/" statt "{slash}" in Pin-Namen); vorhandene Platinennetze zuordnen
    esc = {unescape(str(n)): str(n) for n in b.GetNetsByName().keys()}
    want = {k: esc.get(v, v) for k, v in want.items()}
    def net(name):
        if name not in netinfo:
            n = b.FindNet(name)
            if n is None:
                n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); n = b.FindNet(name)
            netinfo[name] = n
        return netinfo[name]
    for ref, f in fps.items():
        if ref not in comps: continue
        for p in f.Pads():
            k = (ref, p.GetNumber())
            if k in want: p.SetNet(net(want[k]))
            elif p.GetNumber(): p.SetNet(net(''))          # Pad ohne Netz im Schaltplan
    # 3. Kupfer: Umbenennung bei geschlossenem Übergang, sonst entfernen
    by_old = {}
    for k, o in old_pad.items():
        if o: by_old.setdefault(o, set()).add(want.get(k, ''))
    rename, dead = {}, set()
    for o, news in by_old.items():
        news.discard('')
        if len(news) == 1:
            n = news.pop()
            if n != o: rename[o] = n
        else:
            dead.add(o)
    # geschützt: Gruppen, die ein Routing-Skript bei jedem Lauf neu erzeugt; die Freerouting-Gruppe ist einmaliges Ergebnis
    groups = {it.m_Uuid.AsString() for g in b.Groups() if not g.GetName().startswith('Freerouting') for it in g.GetItems()}
    rm = []
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n in dead or (n in drop and t.m_Uuid.AsString() not in groups and in_area(t, area)): rm.append(t)
        elif n in rename: t.SetNet(net(rename[n]))
    for z in list(b.Zones()):
        n = z.GetNetname()
        if n in rename: z.SetNet(net(rename[n]))
        elif n in dead and not z.GetIsRuleArea(): log.append(f'WARNUNG Fläche {z.GetZoneName()} auf aufgeteiltem Netz {n}')
    for t in rm:
        g = t.GetParentGroup()
        if g is not None: g.RemoveItem(t)
    for t in rm: b.Remove(t)
    for o, n in sorted(rename.items()): log.append(f'Netz {o} -> {n} (Kupfer umbenannt)')
    for o in sorted(dead): log.append(f'Netz {o} aufgeteilt/entfallen: Kupfer entfernt')
    log.append(f'{len(rm)} Bahnen/Vias entfernt')
    for ref in sorted(set(fps) - set(comps)): pass   # Testpunkte, Löcher, Passermarken: im Schaltplan vorhanden oder board-only
    b.Save(path)
    print('\n'.join(log), flush=True)
    os._exit(0)


if __name__ == '__main__':
    a = sys.argv[1:]
    drop = set(a[a.index('--drop') + 1:]) if '--drop' in a else set()
    area = [float(x) for x in a[a.index('--area') + 1:a.index('--area') + 5]] if '--area' in a else None
    comps, want = netlist(os.path.splitext(a[0])[0] + '.kicad_sch')
    if '--nets' in a:
        stage_nets(a[0], comps, want, a[a.index('--nets') + 1], drop, area)
    else:
        state = os.path.join(tempfile.mkdtemp(), 'state.json')
        stage_footprints(a[0], comps, state)
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), *a[:1], '--nets', state] + (['--area', *map(str, area)] if area else []) + (['--drop', *sorted(drop)] if drop else []))
