# Builds LegacyCrafting/Data.lua from the same data as the web guide (gen.py).
import runpy, re, os, io, contextlib, datetime

with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path('/home/claude/build/gen.py')

profs, step_mats, PRODUCES = G['profs'], G['step_mats'], G['PRODUCES']
KEEP, RECIPE, ANVIL, TR, RK, fac_of = G['KEEP'], G['RECIPE'], G['ANVIL'], G['TR'], G['RK'], G['fac_of']
VENDOR_ITEMS = G['VENDOR_ITEMS']

SKILL_LINE = {'alchemy': 171, 'blacksmithing': 164, 'enchanting': 333,
              'engineering': 202, 'leatherworking': 165, 'tailoring': 197}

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

PRODUCTS = _json_p = __import__('json').load(open('/home/claude/build/products_raw.json'))

INTER = __import__('json').load(open('/home/claude/build/reagents_inter.json'))

def sellable_plan(p):
    """Walk the route in order; later steps consume earlier products first. Returns {step_index: qty sellable}."""
    pid = p['id']
    keep_tools = {k for k, v in KEEP.get(pid, {}).items() if 'tool' in strip(v).lower()}
    pool = []   # [step_index, product_name, qty_left]
    made = {}
    for i, st in enumerate(p['steps']):
        if st[0] == 'T': continue
        mats = dict(step_mats(p, st))
        crafts = int(re.sub(r'[^0-9]', '', st[2]) or 0)
        for k, per in INTER.get(st[1], {}).items():
            mats[k] = max(mats.get(k, 0), per * crafts)
        for k, q in mats.items():
            need = q
            for e in pool:
                if need <= 0: break
                if e[1] == k and e[2] > 0:
                    take = min(e[2], need); e[2] -= take; need -= take
        prod = PRODUCTS.get(st[1])
        if prod and not st[1].startswith('Enchant ') and st[1] not in keep_tools:
            n = int(re.sub(r'[^0-9]', '', st[2]) or 0) * prod['n']
            e = [i, prod['name'], n]; pool.append(e); made[i] = e
    return {i: e[2] for i, e in made.items() if e[2] > 0}

out_profs = []
for p in profs:
    pid = p['id']
    steps = []
    plan = sellable_plan(p)
    for si, st in enumerate(p['steps']):
        if st[0] == 'T':
            raw = st[2]
            head = strip(raw.split(' from ')[0])
            rest = strip(raw.split('</span>.', 1)[1]) if '</span>.' in raw else ''
            steps.append({'t': int(st[1]), 'rank': rank_for(st[1], pid), 'head': head, 'note': rest})
            continue
        a, b = G['rng'](st[0])
        n = int(re.sub(r'[^0-9]', '', st[2]) or 0)
        d = {'s': a, 'e': b, 'r': st[1], 'n': n, 'm': step_mats(p, st)}
        prod = PRODUCES.get((pid, st[1]))
        if prod: d['prod'] = prod
        if st[1] in KEEP.get(pid, {}): d['keep'] = KEEP[pid][st[1]]
        if st[1] in RECIPE.get(pid, {}): d['recipe'] = RECIPE[pid][st[1]]
        if st[1] in ANVIL.get(pid, set()): d['anvil'] = True
        if plan.get(si):
            d['sell'] = { PRODUCTS[st[1]]['name']: plan[si] }
        steps.append(d)
    out_profs.append({'id': pid, 'name': p['name'], 'skillLine': SKILL_LINE[pid], 'steps': steps})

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
       ' url="https://veggys.github.io/LegacyCrafting/",',
       ' profs=' + L(out_profs) + ',',
       ' trainers=' + L(trainers) + ',',
       ' vendor=' + L({k: int(G['P'].get(k) or 1) for k in vendor}) + ',',
       ' ids=' + L(ITEM_IDS) + ',',
       ' pids=' + L({v['name']: v['id'] for k, v in PRODUCTS.items() if not k.startswith('Enchant ')}) + ',',
       '}', '']
dst = '/home/claude/addon/LegacyCrafting/Data.lua'
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'w').write('\n'.join(lua))
print('wrote', dst, os.path.getsize(dst), 'bytes;', sum(len(p['steps']) for p in out_profs), 'steps')
