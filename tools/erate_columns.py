import json, urllib.request
for ds in ["jp7a-89nd", "39tn-hjzv"]:
    meta = json.load(urllib.request.urlopen(f"https://datahub.usac.org/api/views/{ds}.json", timeout=60))
    print(ds, meta["name"], [c["fieldName"] for c in meta["columns"]])
    row = json.load(urllib.request.urlopen(f"https://datahub.usac.org/resource/{ds}.json?$limit=1&funding_year=2027", timeout=60))
    print(json.dumps(row)[:3000])
