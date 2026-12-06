#!/usr/bin/env python3
"""One-off: dump raw ruleset and auction house metadata (no listings) to data/probe_rulesets.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import ah_fetch as A

def strip(js):
    if isinstance(js, dict):
        return {k: (f"<{len(v)} entries>" if k in ("auctions", "commodities") and isinstance(v, list) else strip(v)) for k, v in js.items()}
    if isinstance(js, list):
        return [strip(x) for x in js[:40]]
    return js

tok = A.token()
out = {}
for region in ("us", "eu"):
    R = out[region] = {}
    R["ruleset_index"] = A.api(tok, region, "/data/wow/ruleset/index")
    ids = [r.get("id") for r in (R["ruleset_index"] or {}).get("rulesets", [])]
    for rid in ids:
        R[f"ruleset_{rid}"] = A.api(tok, region, f"/data/wow/ruleset/{rid}")
        R[f"ruleset_{rid}_houses"] = A.api(tok, region, f"/data/wow/ruleset/{rid}/auctions/")
        for hid in (110, 111, 119, 123, 112):
            js = A.api(tok, region, f"/data/wow/ruleset/{rid}/auctions/{hid}")
            R[f"ruleset_{rid}_house_{hid}"] = strip(js)
    for hid in (110, 111, 119, 123):
        R[f"commodities_{hid}_meta"] = strip(A.api(tok, region, f"/data/wow/ruleset/2/auctions/{hid}/commodities"))
    for path in ("/data/wow/auction-house/index", "/data/wow/connected-realm/index", "/data/wow/realm/index", "/data/wow/region/index"):
        R[path] = strip(A.api(tok, region, path))
os.makedirs("data", exist_ok=True)
json.dump(out, open("data/probe_rulesets.json", "w"), indent=1)
