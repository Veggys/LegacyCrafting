#!/usr/bin/env python3
"""Find every profession recipe item (plans, patterns, formulas, schematics, recipes, manuals) listed on
WoW: Forever's auction houses and write data/patterns.json, which the price job then tracks.

Reads every listing on all 16 auction houses, asks Blizzard's item data what each listed item is, and
keeps the ones in the Recipe item class (books and fishing excepted). For each it records the
profession and what it teaches, matched by name to data/recipes.json where possible. Items already in
data/patterns.json are kept, so a pattern that is briefly unlisted stays tracked. Needs the Blizzard
secrets. Run weekly; new patterns are picked up by the next price update.
"""
import concurrent.futures as cf
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_fetch as A

OUT = os.path.join(A.ROOT, "data", "patterns.json")
PROFS = {"Alchemy": "alchemy", "Blacksmithing": "blacksmithing", "Enchanting": "enchanting",
         "Engineering": "engineering", "Leatherworking": "leatherworking", "Tailoring": "tailoring",
         "Cooking": "cooking", "First Aid": "firstaid"}


def name_of(x):
    n = (x or {}).get("name")
    return n.get("en_US") if isinstance(n, dict) else n


def item(tok, iid):
    for ns in ("static-forever", "static-classic", "static"):
        js = A.api(tok, "us", f"/data/wow/item/{iid}", ns=ns)
        if js:
            return js
    return None


def teaches_map():
    """profession -> {crafted item or recipe name (lower case): crafted item name}"""
    try:
        R = json.load(open(os.path.join(A.ROOT, "data", "recipes.json")))
    except Exception:
        return {}
    out = {}
    for prof, recs in R.items():
        m = out.setdefault(prof, {})
        for r in recs:
            for k in (r.get("item"), r.get("name")):
                if k:
                    m.setdefault(k.lower(), r.get("item") or r.get("name"))
    return out


def main():
    tok = A.token()
    try:
        old = json.load(open(OUT)).get("items") or {}
    except Exception:
        old = {}
    known = {i for v in old.values() for i in v.get("ids", [])}
    listed = set()
    for region in ("us", "eu"):
        for ha, hh in A.HOUSES.values():
            for house in (ha, hh):
                L, _, _ = A.listings(tok, region, house, set())
                listed.update(L)
    todo = sorted(listed - known)
    print(f"{len(listed)} items listed across all houses; looking up {len(todo)} not already known")
    TM = teaches_map()
    found = dict(old)
    with cf.ThreadPoolExecutor(8) as ex:
        for iid, js in zip(todo, ex.map(lambda i: item(tok, i), todo)):
            if not js or ((js.get("item_class") or {}).get("id") != 9):
                continue
            prof = PROFS.get(name_of(js.get("item_subclass")))
            if not prof:
                continue
            nm = name_of(js)
            if not nm:
                continue
            short = nm.split(": ", 1)[1] if ": " in nm else nm
            teaches = TM.get(prof, {}).get(short.lower()) or short
            pv = js.get("preview_item") or {}
            skill = ((pv.get("requirements") or {}).get("skill") or {}).get("display_string")
            e = found.setdefault(nm, {"ids": [], "profession": prof, "teaches": teaches,
                                      "quality": (js.get("quality") or {}).get("type"), "skill": skill})
            if iid not in e["ids"]:
                e["ids"].append(iid)
    doc = {"updated": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
           "note": "Profession recipe items seen on WoW: Forever auction houses. ids: item ids (a few names have more than one). "
                   "teaches: the item or enchant the recipe makes.",
           "items": dict(sorted(found.items()))}
    json.dump(doc, open(OUT, "w"), indent=0, ensure_ascii=False)
    by = {}
    for v in found.values():
        by[v["profession"]] = by.get(v["profession"], 0) + 1
    print(f"wrote {OUT}: {len(found)} patterns ({len(found) - len(old)} new) {by}")


if __name__ == "__main__":
    main()
