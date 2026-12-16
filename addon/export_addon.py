# Builds LegacyCrafting/Data.lua from the same data as the web guide (gen.py).
import runpy, re, os, io, contextlib, datetime

with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path('/home/claude/build/gen.py')

profs, step_mats, PRODUCES = G['profs'], G['step_mats'], G['PRODUCES']
KEEP, RECIPE, ANVIL, TR, RK, fac_of = G['KEEP'], G['RECIPE'], G['ANVIL'], G['TR'], G['RK'], G['fac_of']
VENDOR_ITEMS = G['VENDOR_ITEMS']

SKILL_LINE = {'alchemy': 171, 'blacksmithing': 164, 'enchanting': 333,
              'engineering': 202, 'leatherworking': 165, 'tailoring': 197,
              'cooking': 185, 'firstaid': 129}

def strip(h):
    h = re.sub(r'<[^>]+>', '', h)
    return (h.replace('&amp;', '&').replace('&#x27;', "'").replace('&quot;', '"')
             .replace('–', '-').replace('—', '-').replace('’', "'").replace('\u00a0', ' ').strip())

def L(v):
    """Python value -> Lua literal."""
    if v is None: return 'nil'
    if v is True: return 'true'
    if v is False: return 'false'
    if isinstance(v, (int, float)): return repr(v)
    if isinstance(v, str):
        s = strip(v) if ('<' in v or '–' in v or '’' in v) else v
        s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
        return '"' + s + '"'
    if isinstance(v, dict):
        return '{' + ','.join(f'[{L(k)}]={L(x)}' for k, x in v.items()) + '}'
    if isinstance(v, (list, tuple)):
        return '{' + ','.join(L(x) for x in v) + '}'
    raise TypeError(v)

def rank_for(level, pid):
    if level == '75': return 'J'
    if level in ('140', '150'): return 'X'
    return 'R'

import sys; sys.path.insert(0, '/home/claude/build')
import sellplan
PRODUCTS = sellplan.PRODUCTS

def sellable_plan(p):
    return {i: q for i, (n, q) in sellplan.plan(p, step_mats, KEEP).items()}

INTER = __import__("json").load(open("/home/claude/build/reagents_inter.json"))

def export_steps(p, step_list):
    pid = p['id']
    steps = []
    plan = sellable_plan(dict(p, steps=step_list))
    for si, st in enumerate(step_list):
        if st[0] == 'T' and len(st) > 3 and isinstance(st[3], dict):
            d = {'t': int(st[1]), 'rank': rank_for(st[1], pid), 'head': st[3]['head'], 'note': st[3].get('note', '')}
            if st[3].get('kicker'): d['kicker'] = st[3]['kicker']
            steps.append(d)
            continue
        if st[0] == 'T':
            raw = st[2]
            head = strip(raw.split(' from ')[0])
            rest = strip(raw.split('</span>.', 1)[1]) if '</span>.' in raw else ''
            steps.append({'t': int(st[1]), 'rank': rank_for(st[1], pid), 'head': head, 'note': rest})
            continue
        a, b = G['rng'](st[0])
        n = int(re.sub(r'[^0-9]', '', st[2]) or 0)
        d = {'s': a, 'e': b, 'r': st[1], 'n': n, 'm': step_mats(p, st)}
        if pid == 'cooking' and a == 225:  # the Artisan quest's ingredients: needed once, before this step
            q = {k: d['m'].pop(k) for k in list(d['m']) if k in G['CK_QUEST_MATS']}
            if q: d['q'] = q
        prod = PRODUCES.get((pid, st[1]))
        if prod: d['prod'] = prod
        if st[1] in KEEP.get(pid, {}): d['keep'] = KEEP[pid][st[1]]
        if st[1] in RECIPE.get(pid, {}):
            f = G['RECIPE_F'].get(pid, {}).get(st[1])
            d['recipe'] = {'a': f[0], 'h': f[1]} if f else RECIPE[pid][st[1]]
            v = G['VENDORS'].get(pid, {}).get(st[1])
            if v:   # several sellers or trainers: the addon names the nearest and lists the rest on hover
                d['rv'] = {'pre': v[0], 'post': v[1] + G['_rest'](RECIPE[pid][st[1]])}
            # the NPCs named, per faction, with map positions (from build/npcs.json) for distance and the arrow
            rn = {}
            for fk, fac in (('a', 'alliance'), ('h', 'horde')):
                rn[fk] = [dict(n=n, p=pl, z=z, **({'x': x, 'y': y} if x is not None else {}))
                          for n, pl, z, x, y in G['recipe_npcs'](pid, st[1], fac)]
            if rn['a'] or rn['h']: d['rn'] = rn
        if st[1] in ANVIL.get(pid, set()): d['anvil'] = True
        if plan.get(si):
            d['sell'] = { PRODUCTS[st[1]]['name']: plan[si] }
        steps.append(d)
    # Intermediates: what each craft uses that an earlier/later step of this route makes
    # (e.g. Small Silk Pack uses 3 Bolt of Silk Cloth each). Lets the addon say "make more bolts first".
    made = set()
    for d in steps:
        if 't' in d: continue
        made.add(d['r'])
        made.update((d.get('prod') or {}).keys())
    for d in steps:
        if 't' in d: continue
        inter = {k: v for k, v in INTER.get(d['r'], {}).items() if k in made and k != d['r'] and k not in d['m']}  # bought ones are in m
        if inter: d['i'] = inter
    return steps

out_profs = []
for p in profs:
    pid = p['id']
    entry = {'id': pid, 'name': p['name'], 'skillLine': SKILL_LINE[pid], 'steps': export_steps(p, p['steps'])}
    if p.get('secondary'): entry['secondary'] = True
    if p.get('alt'):
        entry['routes'] = [{'name': p['route'], 'steps': entry['steps']},
                           {'name': p['alt']['name'], 'steps': export_steps(p, p['alt']['steps'])}]
    out_profs.append(entry)

trainers = {}
for pid, ts in TR.items():
    trainers[pid] = [{'rank': RK[t[0]], 'name': t[1], 'zone': t[2], 'area': t[3],
                      'x': float(t[4]) if t[4] else None, 'y': float(t[5]) if t[5] else None,
                      'fac': fac_of(t)} for t in ts]

vendor = sorted(VENDOR_ITEMS)
import json as _json
ITEM_IDS = _json.load(open('/home/claude/build/item_ids.json'))  # from GearQuestForever + NeedRoll data on the Forever client
ver = datetime.date.today().isoformat()
lua = ['-- Generated from the Crafting to 300 Guide data. Do not edit by hand.',
       'local _, ns = ...',
       'ns.DATA = {',
       f' version={L(ver)},',
       ' url="https://legacycraftingguide.com/",',
       ' profs=' + L(out_profs) + ',',
       ' trainers=' + L(trainers) + ',',
       ' vendor=' + L({k: int(G['P'].get(k) or 1) for k in vendor}) + ',',
       ' ids=' + L(ITEM_IDS) + ',',
       ' pids=' + L({v['name']: v['id'] for k, v in PRODUCTS.items() if not k.startswith('Enchant ')}) + ',',
       ' qual=' + L({k: {'UNCOMMON': 2, 'RARE': 3, 'EPIC': 4}[v['q']] for k, v in _json.load(open('/home/claude/legacycrafting/data/item_meta.json')).items() if v.get('q') in ('UNCOMMON', 'RARE', 'EPIC')}) + ',',  # rarity, so names are colored before the game caches them
       '}', '']
dst = '/home/claude/addon/LegacyCrafting/Data.lua'
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'w').write('\n'.join(lua))
print('wrote', dst, os.path.getsize(dst), 'bytes;', sum(len(p['steps']) for p in out_profs), 'steps')
