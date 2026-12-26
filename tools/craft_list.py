#!/usr/bin/env python3
"""Pick the Crafting tab's recipes and the items to price for them.

From data/recipes.json (Blizzard's Forever recipe data) keep the recipes whose result is in the
market scan (data/ah_scan.json: the items that really trade on Forever's auction houses), add the
Salt Shaker, and write data/craft.json for the site. Every product and reagent goes in
data/items.json "craft" (priced by the price job) or "vendor" (fixed vendor price).
Cooldowns are Forever's, from its tooltips (transmutes 47 h / 23 h, Mooncloth 95 h, Salt Shaker 71 h).
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = {"Crystal Vial", "Empty Vial", "Leaded Vial", "Imbued Vial", "Rune Thread", "Heavy Silken Thread",
          "Black Dye", "Red Dye", "Purple Dye", "Simple Wood"}
COOLDOWN_H = {"Transmute: Arcanite": 47, "Transmute: Legionite": 47, "Mooncloth": 95,
              "Transmute: Iron to Gold": 1, "Transmute: Mithril to Truesilver": 1,
              "Transmute: Elemental Fire": 1 / 6}
ESSENCES = {"Fire", "Water", "Earth", "Air", "Undeath", "Life"}

def cooldown(name):
    if name in COOLDOWN_H:
        return COOLDOWN_H[name]
    m = re.match(r"Transmute: (\w+) to (\w+)$", name)
    if m and m.group(1) in ESSENCES and m.group(2) in ESSENCES:
        return 23
    return None

def main():
    R = json.load(open(os.path.join(ROOT, "data", "recipes.json")))
    scan = {x["name"] for x in json.load(open(os.path.join(ROOT, "data", "ah_scan.json")))["items"] if x["name"]}
    items = json.load(open(os.path.join(ROOT, "data", "items.json")))
    ids = {}
    out = {}
    for pid, recs in R.items():
        if pid in ("cooking", "firstaid"):
            continue  # not on the Crafting tab
        keep = []
        for r in recs:
            if not r["item"] or r["item"] not in scan:
                continue
            ids[r["item"]] = r["itemId"]
            for n, i, q in r["reagents"]:
                ids[n] = i
            keep.append({"n": r["name"], "item": r["item"], "qty": r["qty"] or 1,
                         "mats": [[n, q] for n, i, q in r["reagents"]], "cd": cooldown(r["name"])})
        out[pid] = keep
    # Refined Deeprock Salt comes from using an Engineering item, not a recipe
    out["leatherworking"].insert(0, {"n": "Salt Shaker", "item": "Refined Deeprock Salt", "qty": 1,
                                     "mats": [["Deeprock Salt", 1]], "cd": 71, "note": "Use a Salt Shaker (needs Leatherworking 250)"})
    ids["Deeprock Salt"] = 8150
    ids["Refined Deeprock Salt"] = 15409
    items["vendor"] = dict(items.get("vendor", {}))
    for n in VENDOR:
        if n in ids:
            items["vendor"][n] = ids[n]
    items["craft"] = {n: i for n, i in sorted(ids.items()) if n not in VENDOR and i}
    json.dump(items, open(os.path.join(ROOT, "data", "items.json"), "w"), indent=1)
    json.dump(out, open(os.path.join(ROOT, "data", "craft.json"), "w"), indent=0, ensure_ascii=False)
    print({k: len(v) for k, v in out.items()}, "items to price:", len(items["craft"]))

if __name__ == "__main__":
    main()
