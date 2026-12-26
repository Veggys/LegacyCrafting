"""What each tracked recipe item (plan, pattern, formula...) lets you craft, and whether it pays.

recipes(PAT) joins data/patterns.json to Blizzard's recipe data (data/recipes.json). Each pattern gets
either the craft (item, quantity, materials, cooldown) or the reason there's nothing to sell:
  enchant    it teaches an enchant, not an item
  soulbound  the crafted item binds when picked up
  unknown    Blizzard's recipe data doesn't have it
payoff() works out the profit of one craft on one auction house, buying every material. Other reasons:
  nosell     the crafted item isn't listed there now
  nomat      a material isn't listed there now ("missing" names it)
  high       the crafted item's price is 3+ times what it is on the other auction houses
Standard library only.
"""
import json, math, os, re
from craft_list import cooldown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUT = 0.95  # the auction house keeps 5%

def _load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, "data", name), encoding="utf-8"))
    except Exception:
        return default

def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())

def vendor_ids():
    return dict(_load("vendor_mats.json", {}).get("items") or {})

def recipes(PAT):
    R, tips = _load("recipes.json", {}), _load("item_tips.json", {})
    idx = {}
    for prof, recs in R.items():
        for k in ("name", "item"):  # recipe names first
            for r in recs:
                if r.get(k):
                    idx.setdefault((prof, norm(r[k])), r)
    out = {}
    for nm, v in PAT.items():
        prof = v.get("profession")
        r = idx.get((prof, norm(v.get("teaches")))) or idx.get((prof, norm(nm.split(": ", 1)[-1])))
        if not r:
            out[nm] = {"why": "unknown"}
        elif not r.get("item"):
            out[nm] = {"why": "enchant" if prof == "enchanting" else "unknown"}
        elif not r.get("reagents"):
            out[nm] = {"why": "unknown"}
        elif any("picked up" in str(l[0]) for l in (tips.get(str(r["itemId"])) or [0, 0, []])[2]):
            out[nm] = {"why": "soulbound"}
        else:
            out[nm] = {"item": r["item"], "id": r["itemId"], "qty": r.get("qty") or 1,
                       "mats": [tuple(x) for x in r["reagents"]], "cd": cooldown(r["name"])}
    return out

def payoff(rec, price, others, sold):
    """price(name, id) -> copper or None; others: the item's price on the other auction houses;
    sold: how many sell per day here (None = not known yet)."""
    if "why" in rec:
        return dict(rec)
    out = {"item": rec["item"]}
    if rec["cd"]:
        out["cd"] = rec["cd"]
    if sold is not None:
        out["soldPerDay"] = sold
    sell = price(rec["item"], rec["id"])
    if not sell:
        return dict(out, why="nosell")
    cost = 0
    for n, i, q in rec["mats"]:
        p = price(n, i)
        if not p:
            return dict(out, why="nomat", missing=n)
        cost += p * q
    if len(others) >= 2:
        o = sorted(others)
        med = o[len(o) // 2] if len(o) % 2 else (o[len(o) // 2 - 1] + o[len(o) // 2]) / 2
        if sell >= 3 * med:
            return dict(out, why="high")
    out["profit"] = int(math.floor(math.floor(sell * CUT) * rec["qty"] - cost))
    return out
