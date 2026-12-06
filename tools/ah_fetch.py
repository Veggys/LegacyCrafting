#!/usr/bin/env python3
"""Fetch WoW Forever auction house data from Blizzard's Game Data API.

Probe mode (default for now): records which auction house belongs to which ruleset
and faction, with a few sample prices, in data/probe.json. Uses only the standard library.
Needs BLIZZARD_CLIENT_ID and BLIZZARD_CLIENT_SECRET in the environment.
"""
import base64, json, os, sys, time, urllib.parse, urllib.request

SAMPLE = {"Copper Bar": 2840, "Linen Cloth": 2589, "Thorium Bar": 12359, "Runecloth": 14047,
          "Mithril Bar": 3860, "Iron Ore": 2772, "Light Leather": 2318}

def http(url, data=None, headers=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 401):
                return e.code, None
            time.sleep(2 + i * 3)
        except Exception:
            time.sleep(2 + i * 3)
    return 0, None

def token():
    cid, sec = os.environ["BLIZZARD_CLIENT_ID"], os.environ["BLIZZARD_CLIENT_SECRET"]
    auth = base64.b64encode(f"{cid}:{sec}".encode()).decode()
    st, js = http("https://oauth.battle.net/token", data=b"grant_type=client_credentials",
                  headers={"Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"})
    if not js:
        sys.exit(f"token request failed: {st}")
    return js["access_token"]

def api(tok, region, path):
    q = urllib.parse.urlencode({"namespace": f"dynamic-forever-{region}", "locale": "en_US"})
    return http(f"https://{region}.api.blizzard.com{path}?{q}", headers={"Authorization": "Bearer " + tok})

def cheapest(entries, item_id):
    best = None
    qty = 0
    for e in entries or []:
        if (e.get("item") or {}).get("id") != item_id:
            continue
        unit = e.get("unit_price") or (e.get("buyout") and e["buyout"] // max(1, e.get("quantity", 1)))
        if unit:
            qty += e.get("quantity", 1)
            best = unit if best is None else min(best, unit)
    return best, qty

def probe():
    tok = token()
    out = {"when": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "regions": {}}
    for region in ("us", "eu"):
        R = out["regions"][region] = {}
        st, idx = api(tok, region, "/data/wow/ruleset/index")
        R["ruleset_index_status"] = st
        R["rulesets"] = [{"id": r.get("id"), "name": r.get("name")} for r in (idx or {}).get("rulesets", [])] if idx else idx
        houses_seen = {}
        for rs in R["rulesets"] or []:
            st, h = api(tok, region, f"/data/wow/ruleset/{rs['id']}/auctions/")
            rs["houses_status"] = st
            rs["houses"] = [{"id": x.get("id"), "name": x.get("name")} for x in (h or {}).get("auctions", (h or {}).get("houses", []))] if h else None
            rs["raw_keys"] = list(h.keys()) if isinstance(h, dict) else None
            for x in rs["houses"] or []:
                houses_seen.setdefault(x["id"], (rs["id"], x["name"]))
        R["houses"] = {}
        for hid, (rsid, name) in sorted(houses_seen.items()):
            info = {"name": name, "via_ruleset": rsid}
            st, a = api(tok, region, f"/data/wow/ruleset/{rsid}/auctions/{hid}")
            info["auctions_status"] = st
            if a:
                info["keys"] = [k for k in a.keys() if k != "auctions"]
                info["ruleset_field"] = a.get("ruleset")
                info["n_auctions"] = len(a.get("auctions") or [])
            st, c = api(tok, region, f"/data/wow/ruleset/{rsid}/auctions/{hid}/commodities")
            info["commodities_status"] = st
            ents = (c or {}).get("auctions") or (c or {}).get("commodities") or []
            info["n_commodities"] = len(ents)
            info["commodity_keys"] = list(c.keys()) if isinstance(c, dict) else None
            info["sample"] = {}
            for nm, iid in SAMPLE.items():
                p, q = cheapest(ents, iid)
                if p is None and a:
                    p, q = cheapest(a.get("auctions"), iid)
                info["sample"][nm] = [p, q]
            R["houses"][hid] = info
    os.makedirs("data", exist_ok=True)
    json.dump(out, open("data/probe.json", "w"), indent=1)
    print(json.dumps(out, indent=1)[:4000])

if __name__ == "__main__":
    probe()
