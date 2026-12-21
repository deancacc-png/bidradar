"""Find open-data datasets that publish current bids/solicitations (run in CI)."""
import json, urllib.parse, urllib.request

seen = {}
for q in ["bid opportunities", "solicitations", "open bids", "procurement opportunities", "rfp", "city record", "contract opportunities", "bids"]:
    url = "https://api.us.socrata.com/api/catalog/v1?" + urllib.parse.urlencode({"q": q, "only": "dataset", "limit": 100})
    try:
        data = json.load(urllib.request.urlopen(url, timeout=60))
    except Exception as e:
        print("ERR", q, e); continue
    for r in data.get("results", []):
        res = r["resource"]; dom = r["metadata"]["domain"]
        key = (dom, res["id"])
        if key in seen: continue
        seen[key] = 1
        upd = res.get("data_updated_at") or res.get("updatedAt") or ""
        if upd < "2026-10-01": continue
        cols = res.get("columns_field_name", [])[:25]
        print(json.dumps({"domain": dom, "id": res["id"], "name": res["name"], "updated": upd[:10], "cols": cols}))
