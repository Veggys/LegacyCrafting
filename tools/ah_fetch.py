#!/usr/bin/env python3
"""Refresh the guide's auction house prices from Blizzard's Game Data API (WoW: Forever).

Reads every listing on the Alliance and Horde auction houses for each US/EU ruleset,
works out a price per item, and rewrites only the prices JSON block in index.html.
Standard library only. Needs BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET.

House groups. The API names the rulesets (/data/wow/ruleset/{id}: 1 PvP, 2 Normal,
3 Roleplay, 15 Roleplay PvP), but every ruleset lists all 15 houses and a house's "ruleset"
link only echoes the URL used, so the house -> ruleset mapping isn't in the API. It follows
the ID layout (110-118 = Alliance/Horde/Blackwater for three slots, then 119-121 and
123-125), and was confirmed against wow.gg's per-ruleset prices on 2026-12-06 in US and EU.
Houses 112/115/118 are an empty, unused slot.
"""
import base64, datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

HOUSES = {  # ruleset key -> (Alliance house id, Horde house id)
    "PvP": (110, 113),
    "PvE": (111, 114),     # shown as "Normal" on the site
    "RP": (119, 120),
    "RPPvP": (123, 124),
}
RULESET_ID = 2             # any valid ruleset id serves every house
COMMODITY_WANT = 50        # price = average of the cheapest listings covering this many units
ITEM_WANT = 3              # same, for non-stacking items (most crafted gear)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "index.html")
ITEMS = json.load(open(os.path.join(ROOT, "data", "items.json")))
BLOCK = re.compile(r'(<script type="application/json" id="prices">)(.*?)(</script>)', re.S)

def http(url, data=None, headers=None, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:
            last = repr(e)
        time.sleep(3 + i * 5)
    print(f"  failed: {url.split('?')[0]} ({last})", file=sys.stderr)
    return None

def token():
    cid, sec = os.environ["BLIZZARD_CLIENT_ID"], os.environ["BLIZZARD_CLIENT_SECRET"]
    auth = base64.b64encode(f"{cid}:{sec}".encode()).decode()
    js = http("https://oauth.battle.net/token", data=b"grant_type=client_credentials",
              headers={"Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"})
    if not js:
        sys.exit("Could not get a Blizzard API token. Check the BLIZZARD_CLIENT_ID / BLIZZARD_CLIENT_SECRET secrets.")
    return js["access_token"]

def api(tok, region, path, ns="dynamic-forever"):
    q = urllib.parse.urlencode({"namespace": f"{ns}-{region}", "locale": "en_US"})
    return http(f"https://{region}.api.blizzard.com{path}?{q}", headers={"Authorization": "Bearer " + tok})

def listings(tok, region, house):
    """item id -> list of (unit price, quantity), from commodities and regular auctions."""
    out = {}
    base = f"/data/wow/ruleset/{RULESET_ID}/auctions/{house}"
    for path in (base + "/commodities", base):
        js = api(tok, region, path) or {}
        for e in js.get("auctions") or js.get("commodities") or []:
            iid = (e.get("item") or {}).get("id")
            q = max(1, e.get("quantity") or 1)
            unit = e.get("unit_price") or (e.get("buyout") and e["buyout"] / q)
            if iid and unit:
                out.setdefault(iid, []).append((unit, q))
    return out

def price_of(entries, want):
    if not entries:
        return None, 0
    entries.sort()
    listed = sum(q for _, q in entries)
    want = min(want, listed)
    got = cost = 0
    for unit, q in entries:
        take = min(q, want - got)
        got += take
        cost += take * unit
        if got >= want:
            break
    return int(round(cost / got)), listed

def main():
    tok = token()
    page = open(PAGE, encoding="utf-8").read()
    m = BLOCK.search(page)
    D = json.loads(m.group(2))
    names = dict(ITEMS["materials"]); names.update(ITEMS["products"])
    commodity_like = set(ITEMS["materials"].values())
    markets = D.setdefault("markets", {})
    listed_out = {}
    report = []
    for region in ("us", "eu"):
        for rule, (ha, hh) in HOUSES.items():
            key = f"{region.upper()}-{rule}"
            for fac, house in (("alliance", ha), ("horde", hh)):
                L = listings(tok, region, house)
                if not L:
                    report.append(f"{key} {fac}: no data, kept previous prices")
                    continue
                got = {}
                for nm, iid in names.items():
                    p, q = price_of(L.get(iid), COMMODITY_WANT if iid in commodity_like else ITEM_WANT)
                    if p:
                        got[nm] = p
                        listed_out.setdefault(key, {}).setdefault(fac, {})[nm] = q
                mats = {k: v for k, v in got.items() if k in ITEMS["materials"]}
                prods = {k: v for k, v in got.items() if k in ITEMS["products"]}
                if key == "US-PvE":
                    base = D["auction"] if fac == "alliance" else D["auctionHorde"]
                    base.update(mats)  # items with no listing keep their last price
                    markets.setdefault(key, {})[fac] = prods  # crafted items: only what's listed now
                else:
                    markets.setdefault(key, {})[fac] = got
                report.append(f"{key} {fac}: {len(mats)}/{len(ITEMS['materials'])} materials, {len(prods)}/{len(ITEMS['products'])} crafted items")
    # Vendor sell prices for crafted items (fixed per item; only fetch the missing ones)
    pv = D.setdefault("productVendor", {})
    for nm, iid in ITEMS["products"].items():
        if nm in pv:
            continue
        js = api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static")
        sp = (js or {}).get("sell_price")
        if isinstance(sp, int) and sp > 0:
            pv[nm] = sp
    # What vendors charge for vendor-bought materials (fixed per item), from Blizzard's item data
    vb = D.setdefault("vendorBuy", {})
    for nm, iid in ITEMS.get("vendor", {}).items():
        if nm in vb:
            continue
        js = api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static")
        pp, pq = (js or {}).get("purchase_price"), (js or {}).get("purchase_quantity") or 1
        if isinstance(pp, int) and pp > 0:
            vb[nm] = max(1, round(pp / max(1, pq)))
    # Dates, estimates, history (US Normal)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8))).date().isoformat()
    D["asOf"] = today
    D["hordeAsOf"] = today
    D["source"] = "Blizzard Game Data API (WoW: Forever)"
    D["estimates"] = [x for x in D.get("estimates", []) if x not in D["auction"]]
    D["hordePending"] = [x for x in D.get("hordePending", []) if x not in D["auctionHorde"]]
    H = D.setdefault("history", {"alliance": {}, "horde": {}})
    H.setdefault("alliance", {})[today] = {k: v for k, v in D["auction"].items() if k not in D["estimates"]}
    H.setdefault("horde", {})[today] = {k: v for k, v in D["auctionHorde"].items() if k not in D["hordePending"]}
    for fac in ("alliance", "horde"):
        for old in sorted(H[fac])[:-30]:
            del H[fac][old]
    D["listed"] = listed_out
    blk = json.dumps(D, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    page = page[:m.start(2)] + blk + page[m.end(2):]
    open(PAGE, "w", encoding="utf-8").write(page)
    print("\n".join(report))
    print(f"vendor sell prices known: {len(pv)}/{len(ITEMS['products'])}")
    print(f"vendor buy prices known: {len(vb)}/{len(ITEMS.get('vendor', {}))}")

if __name__ == "__main__":
    main()
