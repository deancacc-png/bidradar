"""Grants.gov public search API (no key needed).

Docs: https://grants.gov/api/common/search2
"""
from __future__ import annotations

from ..categorize import categorize
from ..http import request_json
from ..schema import Opportunity, to_iso

URL = "https://api.grants.gov/v1/api/search2"
PAGE = 250


def fetch(max_records: int = 10000) -> list[Opportunity]:
    out: list[Opportunity] = []
    start = 0
    while start < max_records:
        resp = request_json(URL, {"rows": PAGE, "startRecordNum": start, "oppStatuses": "forecasted|posted"})
        data = resp.get("data") or {}
        hits = data.get("oppHits") or []
        for h in hits:
            out.append(normalize(h))
        start += len(hits)
        if not hits or start >= int(data.get("hitCount") or 0):
            break
    return out


def normalize(h: dict) -> Opportunity:
    status = (h.get("oppStatus") or "posted").lower()
    title = h.get("title") or ""
    return Opportunity(
        source="grants.gov",
        source_id=str(h.get("id")),
        kind="forecast" if status == "forecasted" else "grant",
        level="federal",
        agency=h.get("agency") or h.get("agencyCode") or "",
        title=title,
        url=f"https://www.grants.gov/search-results-detail/{h.get('id')}",
        posted=to_iso(h.get("openDate")),
        due=to_iso(h.get("closeDate")),
        category=categorize(title, hint=" ".join(h.get("alnist") or h.get("cfdaList") or [])),
        status="forecast" if status == "forecasted" else "open",
    )
