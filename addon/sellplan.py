"""Shared by gen.py (web page) and export_addon.py (addon): which crafted items are left over to sell."""
import json, re

PRODUCTS = json.load(open('/home/claude/build/products_raw.json'))
INTER = json.load(open('/home/claude/build/reagents_inter.json'))

def _strip(h):
    return re.sub(r'<[^>]+>', '', h or '')

def plan(p, step_mats, KEEP):
    """Walk the route in order; later steps consume earlier products first.
    Returns {step_index: (product_name, qty_left_to_sell)}."""
    pid = p['id']
    keep_tools = {k for k, v in KEEP.get(pid, {}).items() if 'tool' in _strip(v).lower()}
    pool, made = [], {}
    for i, st in enumerate(p['steps']):
        if st[0] == 'T':
            continue
        mats = dict(step_mats(p, st))
        crafts = int(re.sub(r'[^0-9]', '', st[2]) or 0)
        for k, per in INTER.get(st[1], {}).items():
            mats[k] = max(mats.get(k, 0), per * crafts)
        for k, q in mats.items():
            need = q
            for e in pool:
                if need <= 0:
                    break
                if e[1] == k and e[2] > 0:
                    take = min(e[2], need); e[2] -= take; need -= take
        prod = PRODUCTS.get(st[1])
        if prod and not st[1].startswith('Enchant ') and st[1] not in keep_tools:
            e = [i, prod['name'], crafts * prod['n']]
            pool.append(e); made[i] = e
    return {i: (e[1], e[2]) for i, e in made.items() if e[2] > 0}

def product_names():
    return sorted({v['name'] for k, v in PRODUCTS.items() if not k.startswith('Enchant ')})
