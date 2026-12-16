import json, collections
X = json.load(open('cmangos_extract.json'))
name_ids = collections.defaultdict(list)
for e, n, sub, fac, flags, vt in X['templates']: name_ids[n].append(int(e))
spawns = collections.defaultdict(list)
for i, m, px, py in X['spawns']: spawns[int(i)].append((int(m), float(px), float(py)))
# known map positions: Forever trainer data used by the site, plus a few published pins
known = []
T = json.load(open('/home/claude/build/trainers_forever.json'))
for pid, ranks in T.items():
    for lst in ranks.values():
        for nm, zone, x, y in lst: known.append((nm, zone, float(x), float(y)))
known += [('Alard Schmied', 'Alterac Mountains', 19.6, 63.3), ('Charles Worth', 'Alterac Mountains', 17.8, 60.6),
          ('Kaylaena Springwhisper', 'Mount Hyjal', 60.2, 61.4), ('Buzzek Bracketswing', 'Tanaris', 52.2, 27.6),
          ('Drakk Stonehand', 'The Hinterlands', 13.4, 43.4), ('Hahrana Ironhide', 'Feralas', 74.4, 43.1),
          ('Brikk Keencraft', 'Stranglethorn Vale', 29.0, 75.5), ('Timothy Worthington', 'Dustwallow Marsh', 66.2, 51.6),
          ('Daryl Stack', 'Hillsbrad Foothills', 63.6, 20.8), ('Kylanna Windwhisper', 'Feralas', 32.6, 43.7),
          ('Rogvar', 'Swamp of Sorrows', 48.3, 55.5), ('Kitta Firewind', 'Elwynn Forest', 64.9, 70.7), ('Hgarth', 'Stonetalon Mountains', 49.2, 57.2)]
pts = collections.defaultdict(list)
for nm, zone, x, y in known:
    for e in name_ids.get(nm, []):
        sp = spawns.get(e, [])
        if len(sp) == 1:
            m, px, py = sp[0]; pts[zone].append((nm, x, y, m, px, py))
fits = {}
def lsq(a, b):
    n = len(a); ma = sum(a)/n; mb = sum(b)/n
    var = sum((u-ma)**2 for u in a)
    if var < 1: return None
    k = sum((u-ma)*(v-mb) for u, v in zip(a, b)) / var
    return k, mb - k*ma
for zone, P in sorted(pts.items()):
    P = list({p[0]: p for p in P}.values())
    m = P[0][3]
    fx = lsq([p[5] for p in P], [p[1] for p in P])   # map x  <- world y
    fy = lsq([p[4] for p in P], [p[2] for p in P])   # map y  <- world x
    err = None
    if fx and fy:
        err = max(max(abs(fx[0]*p[5]+fx[1]-p[1]), abs(fy[0]*p[4]+fy[1]-p[2])) for p in P)
        fits[zone] = {'map': m, 'kx': fx[0], 'bx': fx[1], 'ky': fy[0], 'by': fy[1], 'n': len(P), 'err': round(err, 2)}
    print(f'{zone:24s} n={len(P):2d} map={m} fit={"yes" if fx and fy else "NO"} maxerr={err and round(err,2)}')
json.dump(fits, open('zone_fits.json', 'w'), indent=1)
