#!/usr/bin/env python3
"""Fetch item icons and rarity for every item the guide shows, from Blizzard's Game Data API.

Also writes data/item_tips.json: each item's in-game tooltip lines (binding, slot, stats, effects,
requirements, flavor text, vendor price), shown when you hover an item on the site.
Writes icons/items/<item id>.jpg (56x56, as Blizzard serves them) and data/item_meta.json:
  { item name: {"id": item id, "q": "COMMON" | "UNCOMMON" | "RARE" | "EPIC" | "POOR" ...} }
Only fetches what's missing, so reruns are cheap. Standard library only.
Needs BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET. Icons are Blizzard's art, served through
their public API; they're used here the way fan sites use them, to show items as they look in game.
"""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ah_fetch import api, token, ROOT

def main():
    items = json.load(open(os.path.join(ROOT, "data", "items.json")))
    names = {}
    for group in ("materials", "products", "vendor", "craft"):
        names.update(items.get(group, {}))
    for grp in (items.get("market") or {}).values():
        names.update(grp)
    names.update(json.load(open(os.path.join(ROOT, "data", "item_ids.json"))))
    meta_path = os.path.join(ROOT, "data", "item_meta.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    tips_path = os.path.join(ROOT, "data", "item_tips.json")
    tips = json.load(open(tips_path)) if os.path.exists(tips_path) else {}
    icon_dir = os.path.join(ROOT, "icons", "items")
    os.makedirs(icon_dir, exist_ok=True)
    tok = token()
    got = miss = 0
    for nm, iid in sorted(names.items()):
        path = os.path.join(icon_dir, f"{iid}.jpg")
        m = meta.get(nm) or {}
        have_tip = str(iid) in tips
        if m.get("q") and os.path.exists(path) and have_tip:
            continue
        js = api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static") or {}
        if js and not have_tip:
            tips[str(iid)] = tooltip(js)
        if m.get("q") and os.path.exists(path):
            continue
        q = (js.get("quality") or {}).get("type")
        api_name = js.get("name")
        if isinstance(api_name, dict):
            api_name = api_name.get("en_US")
        if api_name and api_name != nm:
            print(f"  NAME MISMATCH {iid}: ours {nm!r}, Blizzard {api_name!r}", file=sys.stderr)
        md = api(tok, "us", f"/data/wow/media/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/media/item/{iid}", ns="static") or {}
        url = next((a.get("value") for a in md.get("assets", []) if a.get("key") == "icon"), None)
        if url and not os.path.exists(path):
            try:
                with urllib.request.urlopen(url, timeout=60) as r:
                    open(path, "wb").write(r.read())
            except Exception as e:
                print(f"  icon failed for {nm}: {e}", file=sys.stderr)
        if q or os.path.exists(path):
            meta[nm] = {"id": iid, "q": q or "COMMON"}
            got += 1
        else:
            miss += 1
            print(f"  no data for {nm} ({iid})", file=sys.stderr)
    patterns_media(tok, tips, icon_dir)
    json.dump(dict(sorted(meta.items())), open(meta_path, "w"), indent=0, separators=(",", ":"))
    json.dump(tips, open(tips_path, "w"), separators=(",", ":"), ensure_ascii=False)
    profession_icons(tok)
    print(f"fetched {got}, missing {miss}, total known {len(meta)}")

def patterns_media(tok, tips, icon_dir):
    """Icons and tooltips for the recipe items in data/patterns.json. A pattern's tooltip gets a 4th entry,
    {"makes": crafted item id, "reagents": [[name, count], ...]}, from data/recipes.json, and the crafted
    item's own tooltip is fetched too, so the site can show both, as the game does."""
    import concurrent.futures as cf
    try:
        P = json.load(open(os.path.join(ROOT, "data", "patterns.json"), encoding="utf-8")).get("items") or {}
        R = json.load(open(os.path.join(ROOT, "data", "recipes.json"), encoding="utf-8"))
    except Exception:
        return
    rec = {}
    for prof, recs in R.items():
        for r in recs:
            for k in (r.get("item"), r.get("name")):
                if k:
                    rec.setdefault((prof, k.lower()), r)
    def item_js(iid):
        return api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static") or {}
    def one(nm, v):
        out = {}
        r = rec.get((v.get("profession"), (v.get("teaches") or "").lower()))
        extra = {}
        if r:
            if r.get("itemId"):
                extra["makes"] = r["itemId"]
            extra["reagents"] = [[a[0], a[2]] for a in r.get("reagents") or []]
        for pid in v.get("ids") or []:
            path = os.path.join(icon_dir, f"{pid}.jpg")
            if str(pid) not in tips:
                js = item_js(pid)
                if js:
                    out[str(pid)] = tooltip(js) + ([extra] if extra else [])
            elif extra and tips[str(pid)][3:] != [extra]:  # new, or Blizzard changed the recipe
                out[str(pid)] = tips[str(pid)][:3] + [extra]
            if not os.path.exists(path):
                md = api(tok, "us", f"/data/wow/media/item/{pid}", ns="static-forever") or api(tok, "us", f"/data/wow/media/item/{pid}", ns="static") or {}
                url = next((a.get("value") for a in md.get("assets", []) if a.get("key") == "icon"), None)
                if url:
                    try:
                        with urllib.request.urlopen(url, timeout=60) as resp:
                            open(path, "wb").write(resp.read())
                    except Exception as e:
                        print(f"  icon failed for {nm}: {e}", file=sys.stderr)
        mk = extra.get("makes")
        if mk and str(mk) not in tips:
            js = item_js(mk)
            if js:
                out[str(mk)] = tooltip(js)
        return out
    n = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for out in ex.map(lambda kv: one(*kv), sorted(P.items())):
            tips.update(out)
            n += len(out)
    print(f"patterns: {len(P)} known, {n} tooltips added or updated")

def _s(x):
    if isinstance(x, dict):
        x = x.get("display_string") or x.get("en_US") or x.get("name") or ""
    return x if isinstance(x, str) else ""

def tooltip(js):
    """The item's in-game tooltip, from Blizzard's preview_item: [name, quality, [[text, kind], ...]].
    kind: '' plain, 'g' green (equip/use effects), 'y' yellow (flavor text), 'd' grey."""
    pi = js.get("preview_item") or {}
    nm = js.get("name")
    nm = nm.get("en_US") if isinstance(nm, dict) else nm
    q = (js.get("quality") or {}).get("type") or "COMMON"
    L = []
    add = lambda t, k="": t and L.append([t, k])
    add(_s(pi.get("binding")))
    add(_s(pi.get("unique_equipped")))
    slot, sub = _s(pi.get("inventory_type")), _s(pi.get("item_subclass"))
    if slot and slot not in ("Non-equippable",):
        add(slot + ("\t" + sub if sub and sub not in ("Miscellaneous", "Junk") else ""))
    w = pi.get("weapon") or {}
    if w:
        add(_s(w.get("damage")) + ("\t" + _s(w.get("attack_speed")) if w.get("attack_speed") else ""))
        add(_s(w.get("dps")))
    add(_s((pi.get("armor") or {}).get("display")))
    for st in pi.get("stats") or []:
        add(_s(st.get("display")), "g" if st.get("is_equip_bonus") else "")
    for res in pi.get("resistances") or []:
        add(_s(res.get("display")))
    add(_s((pi.get("durability") or {})))
    req = pi.get("requirements") or {}
    add(_s(req.get("level")))
    add(_s(req.get("skill")))
    add(_s(req.get("playable_classes")))
    for sp in pi.get("spells") or []:
        add(sp.get("description") or "", "g")
    if pi.get("description"):
        add(f'"{pi["description"]}"', "y")
    sp = (pi.get("sell_price") or {}).get("value")
    if sp:
        L.append([sp, "$"])  # vendor sell price in copper
    if pi.get("is_subclass_hidden") is False and not L:
        add(_s(js.get("item_class")), "d")
    return [nm, q, L]

# Profession icons: the icon of each profession's Apprentice spell, as shown in the game's spellbook.
PROF_LINES = {"alchemy": 171, "blacksmithing": 164, "enchanting": 333, "engineering": 202,
              "leatherworking": 165, "tailoring": 197, "cooking": 185, "firstaid": 129,
              "herbalism": 182, "mining": 186, "skinning": 393}
PROF_SPELLS = {"alchemy": 2259, "blacksmithing": 2018, "enchanting": 7411, "engineering": 4036,
               "leatherworking": 2108, "tailoring": 3908, "cooking": 2550, "firstaid": 3273,
               "herbalism": 2366, "mining": 2575, "skinning": 8613}

def profession_icons(tok):
    d = os.path.join(ROOT, "icons", "prof")
    os.makedirs(d, exist_ok=True)
    for pid, sid in PROF_SPELLS.items():
        path = os.path.join(d, f"{pid}.jpg")
        if os.path.exists(path):
            continue
        url = None
        # Classic-style spell icon first, then the profession's own icon from the retail API
        tries = [(f"/data/wow/media/spell/{sid}", ns) for ns in ("static-forever", "static-classic", "static")]
        tries += [(f"/data/wow/media/profession/{PROF_LINES[pid]}", ns) for ns in ("static-forever", "static-classic", "static")]
        for path_, ns in tries:
            md = api(tok, "us", path_, ns=ns) or {}
            url = next((a.get("value") for a in md.get("assets", []) if a.get("key") == "icon"), None)
            print(f"  {pid}: {path_} [{ns}] -> {url}")
            if url:
                break
        if not url:
            print(f"  no icon for {pid}", file=sys.stderr)
            continue
        with urllib.request.urlopen(url, timeout=60) as r:
            open(path, "wb").write(r.read())
        print(f"  {pid}: {url.rsplit('/', 1)[-1]}")

if __name__ == "__main__":
    main()
