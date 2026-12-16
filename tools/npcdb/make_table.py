import json, collections, re, runpy, io, contextlib
exec(open('build_npcs.py').read().split("# check against the capitals")[0])
name_ids = collections.defaultdict(list); tmpl = {}
for e, n, sub, fac, flags, vt in X['templates']:
    name_ids[n].append(int(e)); tmpl[int(e)] = (n, sub, int(fac), int(flags), int(vt))
spawns = collections.defaultdict(list)
for i, m, px, py in X['spawns']: spawns[int(i)].append((int(m), float(px), float(py)))
fits = json.load(open('zone_fits.json'))
def in_zone(m, px, py, zone):
    if zone == 'Stormwind City':      # Forever's Stormwind map differs from 1.12: use the fit from Forever trainer data
        f = fits[zone]; x, y = f['kx'] * py + f['bx'], f['ky'] * px + f['by']
        return (zone, round(x, 1), round(y, 1)) if 0 <= x <= 100 and 0 <= y <= 100 else None
    for nm, mm, L, R, T, B, area in zones:
        if nm == zone and mm == m:
            x = (L - py) / (L - R) * 100; y = (T - px) / (T - B) * 100
            if -1 <= x <= 101 and -1 <= y <= 101: return (zone, round(x, 1), round(y, 1))
def locate(m, px, py, prefer=None):
    if prefer:
        r = in_zone(m, px, py, prefer)
        if r: return r
    if m == 0 and in_zone(m, px, py, 'Stormwind City'): return in_zone(m, px, py, 'Stormwind City')
    return to_zone(m, px, py)
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path('/home/claude/build/gen.py')
want = {}   # name -> preferred zone
for pid, lst in G['TR'].items():
    for t in lst: want.setdefault(t[1], t[2])
for pid, d in G['VENDORS'].items():
    for r, (pre, post, al, hl) in d.items():
        for n, pl, z in al + hl: want.setdefault(n, z)
alltext = ' '.join(t for d in G['RECIPE'].values() for t in d.values())
for d in G['RECIPE_F'].values():
    for a, h in d.values(): alltext += ' ' + a + ' ' + h
ZNAMES = sorted({z[0] for z in zones} | {'Stormwind City'}, key=len, reverse=True)
for n in name_ids:
    if len(n) > 3 and re.search(r'(?<![\w\'])' + re.escape(n) + r'(?![\w\'])', alltext):
        m = re.search(r'(?<![\w\'])' + re.escape(n) + r' \(([^)]*)\)', alltext)
        zone = next((zn for zn in ZNAMES if m and zn in m.group(1)), None)
        if want.get(n) is None: want[n] = zone
def faction(fid):
    A = {11, 12, 55, 57, 79, 80, 122, 123, 124, 210, 534, 694, 875, 1076, 1078, 1094, 1096, 1097, 1514, 1575}
    H = {29, 65, 68, 71, 83, 85, 104, 105, 106, 118, 125, 126, 412, 714, 1074, 1154, 1174, 1214, 1215, 1595}
    return 'alliance' if fid in A else 'horde' if fid in H else None
npcs, missing = {}, []
for n, z in sorted(want.items()):
    ids = name_ids.get(n)
    if not ids: missing.append((n, z)); continue
    best = None
    for e in ids:
        for sp in spawns.get(e, []):
            loc = locate(*sp, prefer=z)
            if loc and (best is None or (z and loc[0] == z and best[1][0] != z)): best = (e, loc)
    if not best: missing.append((n, z)); continue
    e, (zone, x, y) = best
    npcs[n] = {'id': e, 'zone': zone, 'x': x, 'y': y, 'fac': faction(tmpl[e][2])}
    if z and zone != z: print(f'  note: {n} is in {zone} ({x}, {y}), the guide says {z}')
print(len(npcs), 'NPCs located;', len(missing), 'not in the Classic data:', missing)
# Forever-only NPCs (not in the Classic data), from published Forever coordinates
MANUAL = {'Alard Schmied': ('Alterac Mountains', 19.6, 63.3, 'alliance'), 'Charles Worth': ('Alterac Mountains', 17.8, 60.6, 'alliance'),
          'Kaylaena Springwhisper': ('Mount Hyjal', 60.2, 61.4, None), 'Master Mycologist Shurome': ('Felwood', 51.5, 81.9, None),
          'Nyalah Brightfire': ('Zephras Isle', None, None, None), 'Super-Seller 680': ('Desolace', None, None, None),
          'Vendor-Tron 1000': ('Desolace', None, None, None), 'Annora': ('Uldaman', None, None, None)}
for n, (z, x, y, f) in MANUAL.items():
    npcs.setdefault(n, {'id': None, 'zone': z, 'x': x, 'y': y, 'fac': f, 'src': 'forever'})
for n in npcs: npcs[n].setdefault('src', 'cmangos')
json.dump(npcs, open('npcs_classic.json', 'w'), indent=0, sort_keys=True)
# vendor cross-check: who sells each recipe item in the Classic data
items = {r[1]: int(r[0]) for r in X['items']}
sells = collections.defaultdict(list)
vt_items = collections.defaultdict(list)
for e, it, mc in X['vendor_tpl']: vt_items[int(e)].append((int(it), int(mc)))
for e, it, mc in X['vendor']: sells[int(it)].append((int(e), int(mc)))
for e, (n, sub, fac, flags, vt) in tmpl.items():
    for it, mc in vt_items.get(vt, []): sells[it].append((e, mc))
print('--- recipe vendors: Classic data vs the guide')
for pid, d in G['VENDORS'].items():
    for r, (pre, post, al, hl) in d.items():
        guide = {n for n, _, _ in al + hl}
        for prefix in ('Recipe: ', 'Formula: ', 'Pattern: ', 'Schematic: ', 'Plans: ', 'Manual: '):
            it = items.get(prefix + r)
            if it: break
        if not it: continue
        cl = {tmpl[e][0] + (' (limited)' if mc else '') for e, mc in sells.get(it, [])}
        extra = sorted(c for c in cl if c.replace(' (limited)', '') not in guide)
        lack = sorted(g for g in guide if g not in {c.replace(' (limited)', '') for c in cl})
        if extra or lack: print(f'  {r}: Classic also has {extra}; guide-only {lack}')
