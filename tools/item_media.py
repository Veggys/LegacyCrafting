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
    for group in ("materials", "products", "vendor"):
        names.update(items.get(group, {}))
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
    print(f"fetched {got}, missing {miss}, total known {len(meta)}")

if __name__ == "__main__":
    main()
