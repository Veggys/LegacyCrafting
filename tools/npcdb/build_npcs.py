import json, csv, collections, re, runpy, io, contextlib
X = json.load(open('cmangos_extract.json'))
W = [r for r in csv.DictReader(open('WorldMapArea.csv')) if r['AreaID'] != '0']
NAMEFIX = {'Elwynn': 'Elwynn Forest', 'Stormwind': 'Stormwind City', 'StormwindCity': 'Stormwind City', 'Ogrimmar': 'Orgrimmar', 'ThunderBluff': 'Thunder Bluff',
           'Darnassis': 'Darnassus', 'Undercity': 'Undercity', 'Ironforge': 'Ironforge', 'DunMorogh': 'Dun Morogh', 'LochModan': 'Loch Modan',
           'Tirisfal': 'Tirisfal Glades', 'Silverpine': 'Silverpine Forest', 'Alterac': 'Alterac Mountains', 'Hilsbrad': 'Hillsbrad Foothills',
           'Arathi': 'Arathi Highlands', 'Stranglethorn': 'Stranglethorn Vale', 'Hinterlands': 'The Hinterlands', 'Barrens': 'The Barrens',
           'Durotar': 'Durotar', 'Feralas': 'Feralas', 'Tanaris': 'Tanaris', 'Dustwallow': 'Dustwallow Marsh', 'Desolace': 'Desolace',
           'Ashenvale': 'Ashenvale', 'Silithus': 'Silithus', 'Winterspring': 'Winterspring', 'Moonglade': 'Moonglade', 'Teldrassil': 'Teldrassil',
           'Mulgore': 'Mulgore', 'Westfall': 'Westfall', 'Duskwood': 'Duskwood', 'Redridge': 'Redridge Mountains', 'Wetlands': 'Wetlands',
           'Badlands': 'Badlands', 'SearingGorge': 'Searing Gorge', 'BurningSteppes': 'Burning Steppes', 'SwampOfSorrows': 'Swamp of Sorrows',
           'BlastedLands': 'Blasted Lands', 'DeadwindPass': 'Deadwind Pass', 'WesternPlaguelands': 'Western Plaguelands',
           'EasternPlaguelands': 'Eastern Plaguelands', 'Darkshore': 'Darkshore', 'Felwood': 'Felwood', 'Azshara': 'Azshara',
           'StonetalonMountains': 'Stonetalon Mountains', 'ThousandNeedles': 'Thousand Needles', 'UngoroCrater': "Un'Goro Crater",
           'Aszhara': 'Azshara', 'Hilsbrad': 'Hillsbrad Foothills', 'Kalimdor': None, 'Azeroth': None}
zones = []
for r in W:
    nm = NAMEFIX.get(r['AreaName'], r['AreaName'])
    if not nm: continue
    L, R, T, B = (float(r[k]) for k in ('LocLeft', 'LocRight', 'LocTop', 'LocBottom'))
    zones.append((nm, int(r['MapID']), L, R, T, B, (L - R) * (T - B)))
def to_zone(m, px, py):
    best = None
    for nm, mm, L, R, T, B, area in zones:
        if mm != m: continue
        x = (L - py) / (L - R) * 100; y = (T - px) / (T - B) * 100
        depth = min(x, 100 - x, y, 100 - y)   # how far inside the zone's map the point sits
        if depth >= 0 and (best is None or depth > best[3]):
            best = (nm, round(x, 1), round(y, 1), depth)
    return best and best[:3]
# check against the capitals' known trainer positions
T = json.load(open('/home/claude/build/trainers_forever.json'))
name_ids = collections.defaultdict(list); tmpl = {}
for e, n, sub, fac, flags, vt in X['templates']:
    name_ids[n].append(int(e)); tmpl[int(e)] = (n, sub, int(fac), int(flags), int(vt))
spawns = collections.defaultdict(list)
for i, m, px, py in X['spawns']: spawns[int(i)].append((int(m), float(px), float(py)))
errs = []
for pid, ranks in T.items():
    for lst in ranks.values():
        for nm, zone, x, y in lst:
            for e in name_ids.get(nm, []):
                if len(spawns[e]) == 1:
                    z = to_zone(*spawns[e][0])
                    if z and z[0] == zone: errs.append(max(abs(z[1]-x), abs(z[2]-y)))
                    elif z: print('zone mismatch', nm, zone, z)
print('checked', len(errs), 'trainers; max error', max(errs), 'mean', round(sum(errs)/len(errs), 3))
json.dump({'zones': zones}, open('zones.json', 'w'))

print('--- single-point zones: 1.12 bounds vs published Forever positions')
known = [('Alard Schmied', 'Alterac Mountains', 19.6, 63.3), ('Charles Worth', 'Alterac Mountains', 17.8, 60.6),
         ('Buzzek Bracketswing', 'Tanaris', 52.2, 27.6), ('Drakk Stonehand', 'The Hinterlands', 13.4, 43.4),
         ('Hahrana Ironhide', 'Feralas', 74.4, 43.1), ('Brikk Keencraft', 'Stranglethorn Vale', 29.0, 75.5),
         ('Timothy Worthington', 'Dustwallow Marsh', 66.2, 51.6), ('Daryl Stack', 'Hillsbrad Foothills', 63.6, 20.8),
         ('Kylanna Windwhisper', 'Feralas', 32.6, 43.7), ('Rogvar', 'Swamp of Sorrows', 48.3, 55.5),
         ('Kitta Firewind', 'Elwynn Forest', 64.9, 70.7), ('Hgarth', 'Stonetalon Mountains', 49.2, 57.2)]
for nm, zone, x, y in known:
    for e in name_ids.get(nm, []):
        for sp in spawns[e]:
            print(f'  {nm:22s} known {zone} {x},{y}  ->  1.12: {to_zone(*sp)}')
