#!/usr/bin/env python3
"""Fetch item icons and rarity for every item the guide shows, from Blizzard's Game Data API.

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
    icon_dir = os.path.join(ROOT, "icons", "items")
    os.makedirs(icon_dir, exist_ok=True)
    tok = token()
    got = miss = 0
    for nm, iid in sorted(names.items()):
        path = os.path.join(icon_dir, f"{iid}.jpg")
        m = meta.get(nm) or {}
        if m.get("q") and os.path.exists(path):
            continue
        js = api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static") or {}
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
    json.dump(dict(sorted(meta.items())), open(meta_path, "w"), indent=0, separators=(",", ":"))
    profession_icons(tok)
    print(f"fetched {got}, missing {miss}, total known {len(meta)}")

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
