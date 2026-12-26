#!/usr/bin/env python3
"""Fetch WoW: Forever's crafting recipes from Blizzard's Game Data API into data/recipes.json.

For each crafting profession: its skill tiers, every recipe in them, and for each recipe the item it
makes (and how many) and its reagents. Used by the site's Crafting tab, so recipe materials come from
Blizzard's data for Forever rather than from Classic memory. Needs the Blizzard secrets.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_fetch as A

PROFS = {"alchemy": 171, "blacksmithing": 164, "enchanting": 333, "engineering": 202,
         "leatherworking": 165, "tailoring": 197,
         "cooking": 185, "firstaid": 129}  # these two only for pattern profits; craft_list.py skips them
NS = ("static-forever", "static-classic", "static")

def get(tok, path):
    for ns in NS:
        js = A.api(tok, "us", path, ns=ns)
        if js:
            return js, ns
    return None, None

def name_of(x):
    n = (x or {}).get("name")
    return n.get("en_US") if isinstance(n, dict) else n

def main():
    tok = A.token()
    out = {}
    for pid, sl in PROFS.items():
        prof, ns = get(tok, f"/data/wow/profession/{sl}")
        if not prof:
            print(f"{pid}: no profession data", file=sys.stderr)
            continue
        tiers = prof.get("skill_tiers") or []
        print(f"{pid}: {ns}, tiers {[name_of(t) for t in tiers]}")
        recs = []
        for t in tiers:
            tier, _ = get(tok, f"/data/wow/profession/{sl}/skill-tier/{t['id']}")
            for cat in (tier or {}).get("categories") or []:
                for r in cat.get("recipes") or []:
                    rj, _ = get(tok, f"/data/wow/recipe/{r['id']}")
                    if not rj:
                        continue
                    item = rj.get("crafted_item") or rj.get("alliance_crafted_item") or {}
                    q = rj.get("crafted_quantity") or {}
                    recs.append({
                        "id": r["id"], "name": name_of(rj), "category": name_of(cat),
                        "item": name_of(item), "itemId": item.get("id"),
                        "qty": q.get("value") or q.get("minimum") or 1,
                        "reagents": [[name_of(x.get("reagent")), (x.get("reagent") or {}).get("id"), x.get("quantity")]
                                     for x in rj.get("reagents") or []],
                        "rank": rj.get("rank"),
                    })
        out[pid] = recs
        print(f"  {len(recs)} recipes")
    path = os.path.join(A.ROOT, "data", "recipes.json")
    json.dump(out, open(path, "w"), indent=0, ensure_ascii=False)
    print("wrote", path)

if __name__ == "__main__":
    main()
