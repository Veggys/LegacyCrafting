"""Price history, medians, Daily Flips and the published JSON files, for tools/ah_fetch.py.

History: one value per item per day per auction house: the median of that day's hourly prices
(UTC days), kept for 90 days. It lives in .ahstate/history.json.gz (carried between runs by the
Actions cache) and is mirrored to the repository's `price-history` branch, which holds a single
commit that is replaced each time, so the main branch's history doesn't grow with it.

Published files (all prices in copper):
  data/prices.json                 index of markets + the default market's items (US Normal, Alliance)
  data/prices/<region>-<rule>-<faction>.json   one file per auction house
"""
import datetime, gzip, json, os, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, ".ahstate", "history.json.gz")
KEEP_DAYS = 90
RULE_LABEL = {"PvE": "Normal (PvE)", "PvP": "PvP", "RP": "RP", "RPPvP": "RP-PvP"}
FLIP_SHARE = 0.75       # lowest buyout at or below 75% of the 7-day median
FLIP_MIN_SOLD = 10      # "high volume": sells at least this many a day
FLIP_MIN_DAYS = 3       # need this many days of history for a 7-day median
FLIP_MIN_EACH = 100     # at least 1s profit per item after the cut
FLIP_MIN_TOTAL = 50000  # at least 5g profit across what you could flip in a day
AH_CUT = 0.95


def utc_day(t=None):
    return datetime.datetime.fromtimestamp(t if t is not None else datetime.datetime.now().timestamp(),
                                           datetime.timezone.utc).date().isoformat()


def load():
    try:
        with gzip.open(HIST, "rt", encoding="utf-8") as f:
            h = json.load(f)
        if h.get("v") == 1:
            return h
    except Exception:
        pass
    return {"v": 1, "days": {}, "pulls": {}}


def save(h):
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    with gzip.open(HIST, "wt", encoding="utf-8") as f:
        json.dump(h, f, separators=(",", ":"))


def seed(h, D):
    """First run: start from the 7 days of per-market prices the page already has (D.mh), and the
    longer US Normal daily history (D.history). Those are one price per day already."""
    if h["days"]:
        return
    mh = D.get("mh") or {}
    mix = mh.get("mix") or []
    for key, fv in (mh.get("d") or {}).items():
        for fac, days in fv.items():
            hk = f"{key}/{fac}"
            for day, arr in days.items():
                h["days"].setdefault(hk, {})[day] = {nm: p for nm, p in zip(mix, arr) if p}
    for fac, days in (D.get("history") or {}).items():
        hk = f"US-PvE/{fac}"
        for day, prices in days.items():
            d = h["days"].setdefault(hk, {}).setdefault(day, {})
            for nm, p in prices.items():
                d.setdefault(nm, p)


def record(h, hk, day, prices):
    """Add one snapshot's prices; today's daily value is the median of today's snapshots so far."""
    pulls = h["pulls"].setdefault(hk, {})
    for old in [d for d in pulls if d != day]:
        del pulls[old]
    today = pulls.setdefault(day, {})
    for nm, p in prices.items():
        today.setdefault(nm, []).append(p)
    h["days"].setdefault(hk, {})[day] = {nm: int(statistics.median(v)) for nm, v in today.items()}
    days = h["days"][hk]
    for old in sorted(days)[:-KEEP_DAYS]:
        del days[old]


def median_days(h, hk, name, n):
    """(median of the last n daily values, how many days that used)."""
    days = h["days"].get(hk) or {}
    vals = [days[d][name] for d in sorted(days)[-n:] if name in days[d]]
    return (int(statistics.median(vals)) if vals else None), len(vals)


def series(h, hk, name, n):
    """[[date, price], ...] for the last n days that have a price."""
    days = h["days"].get(hk) or {}
    return [[d, days[d][name]] for d in sorted(days)[-n:] if name in days[d]]


def listing_stats(entries):
    """(lowest unit buyout, quantity-weighted median unit buyout, units listed) from (unit, qty) pairs."""
    ent = sorted((u, q) for u, q in (entries or []) if q > 0)
    units = sum(q for _, q in ent)
    if not units:
        return None, None, 0
    half, run, med = units / 2, 0, ent[-1][0]
    for u, q in ent:
        run += q
        if run >= half:
            med = u
            break
    return int(ent[0][0]), int(med), units


def flips(h, hk, entries_by_name, sold):
    """High-volume items whose lowest buyout is at or below 75% of their 7-day median.
    Each: [name, lowest buyout, 7-day median, sold per day, units at or below the 75% line, profit each]."""
    out = []
    for nm, ent in entries_by_name.items():
        sd = (sold or {}).get(nm)
        if sd is None or sd < FLIP_MIN_SOLD:
            continue
        m7, n = median_days(h, hk, nm, 7)
        if not m7 or n < FLIP_MIN_DAYS:
            continue
        lo, _, _ = listing_stats(ent)
        line = m7 * FLIP_SHARE
        if lo is None or lo > line:
            continue
        cheap = sum(q for u, q in ent if u <= line)
        profit = int(m7 * AH_CUT) - lo
        if profit < FLIP_MIN_EACH or profit * min(cheap, sd) < FLIP_MIN_TOTAL:
            continue
        out.append([nm, lo, m7, sd, cheap, profit])
    out.sort(key=lambda r: -r[5] * min(r[4], r[3]))
    return out[:15]


def market_label(key, fac):
    region, rule = key.split("-", 1)
    return f"{region} · {RULE_LABEL.get(rule, rule)} · {fac.capitalize()}"


def file_name(key, fac):
    return f"{key.lower()}-{fac}.json"


def write_files(pub, updated_iso, ids, default=("US-PvE", "alliance")):
    """pub[(key, fac)] = {"items": {name: {...}}, "flips": [...]}. Writes data/prices*.json."""
    out_dir = os.path.join(ROOT, "data", "prices")
    os.makedirs(out_dir, exist_ok=True)
    index = []
    note = ("Prices are in copper (1 gold = 100 silver = 10000 copper). price: average of the cheapest 15% of "
            "units listed (at least 20 for stackable items, 3 for gear), the price the site uses. min: lowest unit "
            "buyout. median: median unit buyout of everything listed. median7 / median30: median of daily prices "
            "(each day's value is the median of that day's hourly prices) over 7 / 30 days, with the number of days "
            "available. soldPerDay: estimated from hourly snapshots (listings bought, not cancelled), over the last "
            "24 hours. patterns: profession recipe items, priced from the cheapest 15% of listings (at least 1), with "
            "history: the daily price for up to 30 days. otherMarketsMedian: the median lowest listing for that pattern on the other auction houses that list it (otherMarkets: how many). craft: what the pattern makes and the profit of one craft here (buying every material, after the 5% cut), or why there is none. Source: Blizzard Game Data API for WoW: Forever.")
    for (key, fac), v in sorted(pub.items()):
        rows = []
        for nm in sorted(v["items"]):
            it = v["items"][nm]
            rows.append(dict(id=ids.get(nm), name=nm, **it))
        doc = {"market": market_label(key, fac), "region": key.split("-")[0], "ruleset": key.split("-", 1)[1],
               "faction": fac, "updated": updated_iso, "units": "copper", "note": note,
               "flips": [dict(zip(("name", "min", "median7", "soldPerDay", "unitsAtOrBelow75pct", "profitEach"), f)) for f in v["flips"]],
               "items": rows,
               "patterns": [dict(name=nm, **v["patterns"][nm]) for nm in sorted(v.get("patterns") or {})]}
        fn = file_name(key, fac)
        with open(os.path.join(out_dir, fn), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        index.append({"market": doc["market"], "region": doc["region"], "ruleset": doc["ruleset"],
                      "faction": fac, "file": f"data/prices/{fn}", "items": len(rows), "patterns": len(doc["patterns"])})
        if (key, fac) == default:
            default_doc = doc
    top = {"site": "https://legacycraftingguide.com", "updated": updated_iso, "units": "copper",
           "default": market_label(*default), "markets": index}
    if "default_doc" in locals():
        top.update({"note": default_doc["note"], "flips": default_doc["flips"], "items": default_doc["items"],
                    "patterns": [{k: v for k, v in p.items() if k != "history"} for p in default_doc["patterns"]]})
    with open(os.path.join(ROOT, "data", "prices.json"), "w", encoding="utf-8") as f:
        json.dump(top, f, ensure_ascii=False, separators=(",", ":"))
