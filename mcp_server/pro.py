"""BidRadar Pro: who wins this kind of work, and for how much. Live from USAspending.gov (no key)."""
from __future__ import annotations

import json
import statistics
import urllib.request
from datetime import date, timedelta

API = "https://api.usaspending.gov/api/v2"
CONTRACT_TYPES = ["A", "B", "C", "D"]
GRANT_TYPES = ["02", "03", "04", "05"]


def _post(path: str, body: dict) -> dict:
    req = urllib.request.Request(f"{API}{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "BidRadar-MCP/0.2"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def build_filters(query: str = "", naics: str | None = None, state: str | None = None, agency: str | None = None,
                  years: int = 3, kind: str = "contract") -> dict:
    end = date.today()
    start = end - timedelta(days=365 * max(1, min(years, 10)))
    f: dict = {
        "award_type_codes": GRANT_TYPES if kind == "grant" else CONTRACT_TYPES,
        "time_period": [{"start_date": start.isoformat(), "end_date": end.isoformat()}],
    }
    words = [w for w in (query or "").split() if len(w) >= 3]
    if words:
        f["keywords"] = [" ".join(words)]
    if naics and kind != "grant":
        f["naics_codes"] = {"require": [str(naics)]}
    if state:
        f["place_of_performance_locations"] = [{"country": "USA", "state": state.upper()}]
    if agency:
        f["agencies"] = [{"type": "awarding", "tier": "toptier", "name": agency}]
    return f


def past_awards(query="", naics=None, state=None, agency=None, years=3, kind="contract", limit=25) -> dict:
    filters = build_filters(query, naics, state, agency, years, kind)
    fields = ["Award ID", "Recipient Name", "Award Amount", "Start Date", "End Date", "Awarding Agency",
              "Awarding Sub Agency", "Description", "generated_internal_id"]
    if kind == "contract":
        fields += ["NAICS", "Place of Performance State Code"]
    resp = _post("/search/spending_by_award/", {
        "filters": filters, "fields": fields, "limit": max(1, min(int(limit), 100)), "page": 1,
        "sort": "Award Amount", "order": "desc", "subawards": False,
    })
    rows = []
    for r in resp.get("results", []):
        rows.append({
            "award_id": r.get("Award ID"), "recipient": r.get("Recipient Name"), "amount": r.get("Award Amount"),
            "start": r.get("Start Date"), "end": r.get("End Date"), "agency": r.get("Awarding Agency"),
            "sub_agency": r.get("Awarding Sub Agency"), "description": (r.get("Description") or "")[:300],
            "naics": r.get("NAICS"), "state": r.get("Place of Performance State Code"),
            "url": f"https://www.usaspending.gov/award/{r.get('generated_internal_id')}" if r.get("generated_internal_id") else None,
        })
    return {"filters": filters, "returned": len(rows), "awards": rows}


def top_winners(query="", naics=None, state=None, agency=None, years=3, kind="contract", limit=15) -> dict:
    filters = build_filters(query, naics, state, agency, years, kind)
    resp = _post("/search/spending_by_category/recipient/", {"filters": filters, "limit": max(1, min(int(limit), 50)), "page": 1})
    winners = [{"recipient": r.get("name"), "total_obligated": r.get("amount"), "uei": r.get("uei") or r.get("code")}
               for r in resp.get("results", [])]
    total = sum((w["total_obligated"] or 0) for w in winners)
    for w in winners:
        w["share_of_top"] = round((w["total_obligated"] or 0) / total, 3) if total else None
    return {"filters": filters, "winners": winners}


def price_benchmark(query="", naics=None, state=None, agency=None, years=3, kind="contract") -> dict:
    data = past_awards(query, naics, state, agency, years, kind, limit=100)
    amounts = sorted(a["amount"] for a in data["awards"] if isinstance(a.get("amount"), (int, float)) and a["amount"] > 0)
    if not amounts:
        return {"filters": data["filters"], "sample": 0, "note": "No past awards matched. Try a broader query."}

    def pct(p):
        k = (len(amounts) - 1) * p
        lo, hi = int(k), min(int(k) + 1, len(amounts) - 1)
        return round(amounts[lo] + (amounts[hi] - amounts[lo]) * (k - lo), 2)

    return {
        "filters": data["filters"], "sample": len(amounts),
        "note": "Sample is the largest matching awards (up to 100), so it skews high.",
        "median": round(statistics.median(amounts), 2), "p25": pct(0.25), "p75": pct(0.75),
        "min": amounts[0], "max": amounts[-1],
    }
