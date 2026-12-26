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

Sales estimates. Each run keeps the tracked items' auction IDs (in .ahstate/, carried between runs by
the Actions cache, not committed). An auction that vanishes before its last two hours (time left
LONG or VERY_LONG at the previous snapshot), or a commodity listing whose quantity drops, counts as
sold. Snapshots are timed by Blizzard's Last-Modified header, and a snapshot seen twice is only counted
once. Some of those are cancellations, so it's an estimate. Totals over the last 24 hours become
"sold per day" once there are 6+ hours of snapshots. Runs hourly; the page is only rewritten every
3 hours (AH_WRITE=0 in between) so the repository doesn't grow too fast.

Crafting tab. data/items.json "craft" (from tools/craft_list.py) are the products and reagents of the
endgame recipes: today's price in every market (D.mk), listed and sold counts, no daily history.

Market tab. data/items.json "market" lists endgame goods per profession (herbs, ore, leather, salt,
flasks, essences, shards). They get prices in every market (D.mk), listed and sold counts, and daily
history in D.mh like the route materials.

Price: average of the cheapest 15% of listed units (at least 20 units for materials, 3 for gear,
or everything listed if less), so a few lowball listings don't set the price.
"""
import base64, datetime, gzip, json, math, os, re, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_history as HX
import pattern_crafts as PC

HOUSES = {  # ruleset key -> (Alliance house id, Horde house id)
    "PvP": (110, 113),
    "PvE": (111, 114),     # shown as "Normal" on the site
    "RP": (119, 120),
    "RPPvP": (123, 124),
}
RULESET_ID = 2             # any valid ruleset id serves every house
SHARE = 0.15              # price = average of the cheapest 15% of listed units...
COMMODITY_WANT = 20        # ...but at least this many units for materials
ITEM_WANT = 3              # ...and this many for non-stacking items (most crafted gear)
SOLD_TL = ("LONG", "VERY_LONG")   # vanishing from these counts as a sale
MIN_HOURS = 6              # hours of snapshots before "sold per day" is shown
HIST_DAYS = 7              # daily price history kept per market, for trends and deals
STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".ahstate", "state.json.gz")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "index.html")
ITEMS = json.load(open(os.path.join(ROOT, "data", "items.json")))
BLOCK = re.compile(r'(<script type="application/json" id="prices">)(.*?)(</script>)', re.S)

def http(url, data=None, headers=None, tries=4, meta=None):
    """JSON from url. If meta is a dict, it gets the response's Last-Modified and status (304 = unchanged)."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with urllib.request.urlopen(req, timeout=180) as r:
                if meta is not None:
                    meta["lm"], meta["status"] = r.headers.get("Last-Modified") or "", r.status
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 304 and meta is not None:
                meta["lm"], meta["status"] = e.headers.get("Last-Modified") or "", 304
                return None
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

def api(tok, region, path, ns="dynamic-forever", meta=None, since=None):
    q = urllib.parse.urlencode({"namespace": f"{ns}-{region}", "locale": "en_US"})
    h = {"Authorization": "Bearer " + tok}
    if since:
        h["If-Modified-Since"] = since
    return http(f"https://{region}.api.blizzard.com{path}?{q}", headers=h, meta=meta)

def probe(since=""):
    """Print when Blizzard last refreshed the auction data (US Normal, Alliance), as its Last-Modified
    header. With If-Modified-Since the API answers 304 and no body when nothing changed, so the
    workflow can check every few minutes cheaply and fetch everything only right after a refresh."""
    meta = {}
    if since.startswith("clock-"):
        since = ""  # the workflow's hourly fallback marker, not a date
    api(token(), "us", f"/data/wow/ruleset/{RULESET_ID}/auctions/{HOUSES['PvE'][0]}", meta=meta, since=since or None)
    # unchanged (304) -> the same date back; no Last-Modified at all -> empty, and the workflow goes hourly
    print(since if meta.get("status") == 304 else (meta.get("lm") or ""))
    print(f"probe: HTTP {meta.get('status')}, Last-Modified {meta.get('lm')!r}", file=sys.stderr)

def listings(tok, region, house, tracked):
    """item id -> list of (unit price, quantity), and auction id -> [item id, quantity, time left]
    for the tracked items, from commodities and regular auctions."""
    out, raw, lms = {}, {}, []
    base = f"/data/wow/ruleset/{RULESET_ID}/auctions/{house}"
    for path in (base + "/commodities", base):
        meta = {}
        js = api(tok, region, path, meta=meta) or {}
        if meta.get("lm"):
            lms.append(meta["lm"])
        for e in js.get("auctions") or js.get("commodities") or []:
            iid = (e.get("item") or {}).get("id")
            q = max(1, e.get("quantity") or 1)
            unit = e.get("unit_price") or (e.get("buyout") and e["buyout"] / q)
            if iid and unit:
                out.setdefault(iid, []).append((unit, q))
            if iid in tracked and e.get("id"):
                raw[str(e["id"])] = [iid, q, e.get("time_left") or "", round(unit or 0)]
    return out, raw, "|".join(lms)

def lm_time(lm, default):
    """Seconds since 1970 for the newest Last-Modified in 'a|b', else default."""
    import email.utils
    ts = []
    for x in (lm or "").split("|"):
        try:
            ts.append(email.utils.parsedate_to_datetime(x).timestamp())
        except Exception:
            pass
    return max(ts) if ts else default

def sold_between(prev, cur):
    """item id -> units that look sold between two snapshots of the same house.

    A stack that shrank was partly bought. A listing that vanished counts as sold only if it had
    plenty of time left AND nothing cheaper is still listed: buyers take the cheapest first, so a
    pricier listing that disappears while cheaper ones remain was cancelled (usually to repost
    lower), not bought. Without that check, undercutting churn counted as sales."""
    cheapest = {}
    for iid, q, tl, *u in cur.values():
        if u and u[0] and (iid not in cheapest or u[0] < cheapest[iid]):
            cheapest[iid] = u[0]
    sold = {}
    for aid, (iid, q, tl, *u) in prev.items():
        c = cur.get(aid)
        if c:
            if c[1] < q:
                sold[iid] = sold.get(iid, 0) + q - c[1]
        elif tl in SOLD_TL and u and u[0]:
            low = cheapest.get(iid)
            if low is None or u[0] <= low * 1.001:
                sold[iid] = sold.get(iid, 0) + q
    return sold

STATE_V = 2  # 2: listings carry their unit price; sales counted with the cheapest-first check
SALES_RESET = False

def load_state():
    try:
        with gzip.open(STATE, "rt", encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        st = {"houses": {}, "sales": {}}
    if st.get("v") != STATE_V:  # older sales counts included cancel-and-repost churn: start them over
        global SALES_RESET
        SALES_RESET = True
        st = {"houses": st.get("houses", {}), "sales": {}, "v": STATE_V}
    return st

def save_state(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with gzip.open(STATE, "wt", encoding="utf-8") as f:
        json.dump(st, f, separators=(",", ":"))

def price_of(entries, want):
    if not entries:
        return None, 0
    entries.sort()
    listed = sum(q for _, q in entries)
    want = min(max(want, math.ceil(listed * SHARE)), listed)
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
    now = time.time()
    state = load_state()
    page = open(PAGE, encoding="utf-8").read()
    m = BLOCK.search(page)
    D = json.loads(m.group(2))
    names = dict(ITEMS["materials"]); names.update(ITEMS["products"])
    MARKET = {}  # endgame goods for the Market tab (herbs, ore, leather, flasks, essences...)
    for grp in (ITEMS.get("market") or {}).values():
        MARKET.update(grp)
    names.update(MARKET)
    CRAFT = dict(ITEMS.get("craft") or {})  # Crafting tab: recipe products and reagents (today's price only)
    names.update(CRAFT)
    commodity_like = set(ITEMS["materials"].values()) | set(MARKET.values()) | set(CRAFT.values())
    mk_out = {}
    markets = D.setdefault("markets", {})
    listed_out, sold_out, sold_hours = {}, {}, {}
    # Profession recipe items (plans, patterns...) from tools/patterns_fetch.py: tracked separately so
    # they don't enter the page's price blocks; published with daily history in data/prices/*.json
    try:
        PAT = json.load(open(os.path.join(ROOT, "data", "patterns.json"), encoding="utf-8")).get("items") or {}
    except Exception:
        PAT = {}
    pat_id = {i: nm for nm, v in PAT.items() for i in v.get("ids") or []}
    id_name = {iid: nm for nm, iid in names.items()}
    id_name.update({i: nm for i, nm in pat_id.items() if i not in id_name})
    # What each pattern crafts (tools/pattern_crafts.py), to work out when it pays for itself
    PCR = PC.recipes(PAT) if PAT else {}
    pc_ids = {r["id"]: r["item"] for r in PCR.values() if r.get("id")}
    pc_new = {i: nm for i, nm in pc_ids.items() if i not in id_name}  # crafts nothing else tracks
    id_name.update(pc_new)
    if pc_new:
        state.setdefault("pc_since", now)
    pc_px, pc_sold = {}, {}
    tracked = set(id_name)
    psold_out = {}
    if PAT:
        state.setdefault("pat_since", now)
    report = []
    phist = HX.load()  # daily price history (90 days); 'hist' below is the page's 7-day block
    HX.seed(phist, D)
    pub, flips_out = {}, {}
    for region in ("us", "eu"):
        for rule, (ha, hh) in HOUSES.items():
            key = f"{region.upper()}-{rule}"
            for fac, house in (("alliance", ha), ("horde", hh)):
                L, raw, lm = listings(tok, region, house, tracked)
                if not L:
                    report.append(f"{key} {fac}: no data, kept previous prices")
                    continue
                hk = f"{key}/{fac}"
                prev = state["houses"].get(hk)
                buckets = state["sales"].setdefault(hk, [])
                t = lm_time(lm, now)  # when Blizzard took this snapshot
                if key == "US-PvE" and fac == "alliance":
                    D["blizzardLM"] = lm or "none"  # Blizzard's refresh time, to check the job keeps up
                same = bool(prev and lm and prev.get("lm") == lm)
                if same:
                    report.append(f"{key} {fac}: same snapshot as last time, sales not counted again")
                else:
                    if prev and 0 < t - prev["t"] <= 6 * 3600:
                        s = sold_between(prev["auc"], raw)
                        buckets.append([t, (t - prev["t"]) / 3600, {id_name[i]: n for i, n in s.items()}])
                    state["houses"][hk] = {"t": t, "auc": raw, "lm": lm}
                buckets[:] = [b for b in buckets if b[0] > now - 24 * 3600 - 300]
                hours = sum(b[1] for b in buckets)
                if hours >= MIN_HOURS:
                    tot = {}
                    for b in buckets:
                        for nm, n in b[2].items():
                            tot[nm] = tot.get(nm, 0) + n
                    sold_out.setdefault(key, {})[fac] = {nm: round(tot.get(nm, 0) * 24 / hours) for nm in names}
                    ph = min(hours, (now - state.setdefault("pat_since", now)) / 3600)  # patterns tracked since then
                    if PAT and ph >= MIN_HOURS:
                        psold_out.setdefault(key, {})[fac] = {nm: round(tot.get(nm, 0) * 24 / ph) for nm in PAT}
                    ch = min(hours, (now - state.get("pc_since", now)) / 3600)
                    pc_sold[(key, fac)] = {i: round(tot.get(nm, 0) * 24 / (ch if i in pc_new else hours))
                                           for i, nm in pc_ids.items() if i not in pc_new or ch >= MIN_HOURS}
                    sold_hours.setdefault(key, {})[fac] = round(min(hours, 24), 1)
                got = {}
                for nm, iid in names.items():
                    ent = L.get(iid) or []
                    stacks = iid in commodity_like and any(q > 1 for _, q in ent)  # bags and gear don't stack
                    p, q = price_of(ent, COMMODITY_WANT if stacks else ITEM_WANT)
                    if p:
                        got[nm] = p
                        listed_out.setdefault(key, {}).setdefault(fac, {})[nm] = q
                px = pc_px[(key, fac)] = {}
                for r in PCR.values():
                    for nm, iid in ([(r["item"], r["id"])] + [(a, b) for a, b, _ in r["mats"]]) if r.get("id") else []:
                        if iid not in px:
                            ent = L.get(iid) or []
                            px[iid] = got.get(nm) if names.get(nm) == iid else price_of(ent, COMMODITY_WANT if any(q > 1 for _, q in ent) else ITEM_WANT)[0]
                mk_out.setdefault(key, {})[fac] = {k: v for k, v in got.items() if k in MARKET or k in CRAFT}
                # Daily history, medians, flips and the published JSON for this auction house
                pent, pgot = {}, {}
                for nm, v in PAT.items():
                    ent = [e for i in v.get("ids") or [] for e in (L.get(i) or [])]
                    pent[nm] = ent
                    p, _ = price_of(list(ent), 1)
                    if p:
                        pgot[nm] = p
                if not same:
                    HX.record(phist, hk, HX.utc_day(t), {**got, **pgot})
                sold_here = (sold_out.get(key) or {}).get(fac) or {}
                ents = {nm: (L.get(iid) or []) for nm, iid in names.items()}
                items = {}
                for nm in names:
                    lo, med, units = HX.listing_stats(ents[nm])
                    m7, n7 = HX.median_days(phist, hk, nm, 7)
                    m30, n30 = HX.median_days(phist, hk, nm, 30)
                    if not (got.get(nm) or lo or m7):
                        continue
                    items[nm] = {"price": got.get(nm), "min": lo, "median": med, "listed": units,
                                 "median7": m7, "days7": n7, "median30": m30, "days30": n30,
                                 "soldPerDay": sold_here.get(nm)}
                fl = HX.flips(phist, hk, ents, sold_here)
                psold = (psold_out.get(key) or {}).get(fac) or {}
                pats = {}
                for nm, v in PAT.items():
                    lo, med, units = HX.listing_stats(pent[nm])
                    m7, n7 = HX.median_days(phist, hk, nm, 7)
                    m30, n30 = HX.median_days(phist, hk, nm, 30)
                    if not (pgot.get(nm) or m30):
                        continue
                    pats[nm] = {"ids": v.get("ids"), "profession": v.get("profession"), "teaches": v.get("teaches"),
                                "quality": v.get("quality"), "price": pgot.get(nm), "min": lo, "median": med,
                                "listed": units, "median7": m7, "days7": n7, "median30": m30, "days30": n30,
                                "soldPerDay": psold.get(nm), "history": HX.series(phist, hk, nm, 30)}
                pub[(key, fac)] = {"items": items, "flips": fl, "patterns": pats}
                flips_out.setdefault(key, {})[fac] = fl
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
    # Compact per-market data, aligned to D["ix"] (item names): listed now, sold per day (-1 = unknown)
    ix = sorted(names)
    D["ix"] = ix
    D["lst"] = {k: {f: [v.get(nm, -1) for nm in ix] for f, v in fv.items()} for k, fv in listed_out.items()}
    old_sold = {} if SALES_RESET else (D.get("sold") or {})
    if SALES_RESET:
        D["soldH"] = {}
    D["sold"] = {k: {f: [v.get(nm, -1) for nm in ix] for f, v in fv.items()} for k, fv in sold_out.items()} or old_sold
    D["soldH"] = sold_hours or D.get("soldH", {})
    D.pop("listed", None)
    # Market tab prices, every market (items with no listing keep their last price)
    old_mk = D.get("mk") or {}
    for k, fv in mk_out.items():
        for f, prices in fv.items():
            merged = dict((old_mk.get(k) or {}).get(f) or {})
            merged.update(prices)
            old_mk.setdefault(k, {})[f] = {nm: p for nm, p in merged.items() if nm in MARKET or nm in CRAFT}
    D["mk"] = old_mk
    # Daily material prices per market (last HIST_DAYS days), aligned to D["mh"]["mix"]
    mix = sorted(set(ITEMS["materials"]) | set(MARKET))
    oldmh = D.get("mh") or {}
    omix = oldmh.get("mix") or []
    hist = {}
    for k, fv in (oldmh.get("d") or {}).items():
        for f, days in fv.items():
            for day, arr in days.items():
                hist.setdefault(k, {}).setdefault(f, {})[day] = {omix[i]: p for i, p in enumerate(arr) if p and i < len(omix)}
    for k, fv in markets.items():
        for f, prices in fv.items():
            cur = dict(prices)
            if k == "US-PvE":
                cur = dict(D["auction"] if f == "alliance" else D["auctionHorde"])
            cur.update((D["mk"].get(k) or {}).get(f) or {})
            hist.setdefault(k, {}).setdefault(f, {})[today] = {nm: p for nm, p in cur.items() if nm in ITEMS["materials"] or nm in MARKET}
    D["mh"] = {"mix": mix, "d": {k: {f: {day: [days[day].get(nm, 0) for nm in mix] for day in sorted(days)[-HIST_DAYS:]}
                                     for f, days in fv.items()} for k, fv in hist.items()}}
    save_state(state)
    HX.save(phist)
    if os.environ.get("AH_WRITE", "1") == "0":
        print("\n".join(report))
        print("Snapshot kept for sales tracking; page not rewritten this hour.")
        return
    updated = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    D["updated"] = updated  # UTC time of this page update
    D["flips"] = flips_out
    # Each pattern's lowest price on the other auction houses, to spot listings priced far above the norm
    mins = {}
    for hk2, v in pub.items():
        for nm, pr in (v.get("patterns") or {}).items():
            if pr.get("min"):
                mins.setdefault(nm, []).append((hk2, pr["min"]))
    for hk2, v in pub.items():
        for nm, pr in (v.get("patterns") or {}).items():
            others = sorted(m for h, m in mins.get(nm, []) if h != hk2)
            if others:
                k = len(others)
                pr["otherMarketsMedian"] = others[k // 2] if k % 2 else (others[k // 2 - 1] + others[k // 2]) // 2
                pr["otherMarkets"] = k
    # When each pattern pays for itself: profit of one craft on this auction house
    vids, vpx = PC.vendor_ids(), state.setdefault("vbuy", {})
    for nm, iid in vids.items():
        if nm in vb or nm in vpx:
            continue
        js = api(tok, "us", f"/data/wow/item/{iid}", ns="static-forever") or api(tok, "us", f"/data/wow/item/{iid}", ns="static")
        pp, pq = (js or {}).get("purchase_price"), (js or {}).get("purchase_quantity") or 1
        if isinstance(pp, int) and pp > 0:
            vpx[nm] = max(1, round(pp / max(1, pq)))
    why = {}
    for hk2, v in pub.items():
        px, sold2 = pc_px.get(hk2) or {}, pc_sold.get(hk2) or {}
        price = lambda nm, iid: vb.get(nm) or (vpx.get(nm) if nm in vids else None) or px.get(iid)
        for nm, pr in (v.get("patterns") or {}).items():
            r = PCR.get(nm)
            if not r:
                continue
            oth = [q[r["id"]] for h, q in pc_px.items() if h != hk2 and q.get(r["id"])] if r.get("id") else []
            pr["craft"] = PC.payoff(r, price, oth, sold2.get(r.get("id")))
            if hk2 == ("US-PvE", "alliance"):
                w = pr["craft"].get("why") or ("profit" if pr["craft"]["profit"] > 0 else "loss")
                why[w] = why.get(w, 0) + 1
    print(f"pattern payback (US Normal Alliance): {why}")
    save_state(state)  # keeps the vendor prices just looked up
    HX.write_files(pub, updated, names)
    blk = json.dumps(D, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    page = page[:m.start(2)] + blk + page[m.end(2):]
    open(PAGE, "w", encoding="utf-8").write(page)
    print("\n".join(report))
    print(f"vendor sell prices known: {len(pv)}/{len(ITEMS['products'])}")
    print(f"vendor buy prices known: {len(vb)}/{len(ITEMS.get('vendor', {}))}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--probe":
        probe(sys.argv[2] if len(sys.argv) > 2 else "")
    else:
        main()
