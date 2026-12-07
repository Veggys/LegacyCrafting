#!/usr/bin/env python3
"""One-off market scan: which items are worth the most on WoW: Forever's auction houses.

Reads every listing on the US Normal Alliance and Horde houses, adds up each item's units, price
(average of the cheapest 15%, like the price job) and total value listed (price x units), looks up
the top items' names and classes in Blizzard's item data, and writes data/ah_scan.json. Used to pick
the Market tab's items from real Forever prices instead of guesses. Needs the Blizzard secrets.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_fetch as A

TOP = 400

def main():
    tok = A.token()
    agg = {}
    for fac, house in (("alliance", A.HOUSES["PvE"][0]), ("horde", A.HOUSES["PvE"][1])):
        L, _, _ = A.listings(tok, "us", house, set())
        for iid, entries in L.items():
            p, q = A.price_of(list(entries), 20)
            if not p:
                continue
            a = agg.setdefault(iid, {"units": 0, "value": 0, "price": {}, "listings": 0})
            a["units"] += q
            a["value"] += p * q
            a["price"][fac] = p
            a["listings"] += len(entries)
    ranked = sorted(agg.items(), key=lambda kv: -kv[1]["value"])[:TOP]
    out = []
    for iid, a in ranked:
        js = A.api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or A.api(tok, "us", f"/data/wow/item/{iid}", ns="static") or {}
        nm = js.get("name")
        if isinstance(nm, dict):
            nm = nm.get("en_US")
        out.append({"id": iid, "name": nm, "class": ((js.get("item_class") or {}).get("name")),
                    "subclass": ((js.get("item_subclass") or {}).get("name")),
                    "quality": ((js.get("quality") or {}).get("type")), "level": js.get("level"),
                    "stack": js.get("max_count") or js.get("stackable"), "units": a["units"],
                    "listings": a["listings"], "price": a["price"], "value": a["value"]})
    path = os.path.join(A.ROOT, "data", "ah_scan.json")
    json.dump({"market": "US Normal", "items": out}, open(path, "w"), indent=0, ensure_ascii=False)
    print(f"{len(agg)} items listed; wrote top {len(out)} by value to {path}")

if __name__ == "__main__":
    main()
