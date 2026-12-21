"""SAM.gov Contract Opportunities API (free key in SAM_API_KEY).

Docs: https://open.gsa.gov/api/get-opportunities-public-api/
Public keys with no role get a small daily quota, so we fetch only recent
postings each run and keep a rolling store of everything still open.
"""
from __future__ import annotations

import os
import urllib.parse
from datetime import date, timedelta

from ..categorize import categorize
from ..http import request_json
from ..schema import Opportunity, to_iso

URL = "https://api.sam.gov/opportunities/v2/search"
PAGE = 1000
SKIP_TYPES = {"Award Notice", "Justification", "Sale of Surplus Property"}


def fetch(days_back: int = 2, max_calls: int = 8) -> list[Opportunity]:
    key = os.environ.get("SAM_API_KEY")
    if not key:
        print("sam.gov: SAM_API_KEY not set, skipping")
        return []
    today = date.today()
    params = {
        "api_key": key,
        "postedFrom": (today - timedelta(days=days_back)).strftime("%m/%d/%Y"),
        "postedTo": today.strftime("%m/%d/%Y"),
        "limit": PAGE,
    }
    out: list[Opportunity] = []
    offset = 0
    for _ in range(max_calls):
        params["offset"] = offset
        resp = request_json(f"{URL}?{urllib.parse.urlencode(params)}")
        rows = resp.get("opportunitiesData") or []
        for r in rows:
            if r.get("type") in SKIP_TYPES or r.get("baseType") in SKIP_TYPES:
                continue
            out.append(normalize(r))
        offset += len(rows)
        if not rows or offset >= int(resp.get("totalRecords") or 0):
            break
    return out


def normalize(r: dict) -> Opportunity:
    pop = r.get("placeOfPerformance") or {}
    # Place of performance only: the office address is often far from the work.
    state = (pop.get("state") or {}).get("code")
    city = ((pop.get("city") or {}).get("name") or "").title() or None
    title = r.get("title") or ""
    naics = r.get("naicsCode")
    award = r.get("award") or {}
    value = award.get("amount")
    try:
        value = float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        value = None
    path = r.get("fullParentPathName") or ""
    agency = path.split(".")[0].strip() if path else (r.get("department") or "")
    return Opportunity(
        source="sam.gov",
        source_id=str(r.get("noticeId")),
        kind="contract",
        level="federal",
        agency=agency.title() if agency.isupper() else agency,
        title=title,
        url=f"https://sam.gov/opp/{r.get('noticeId')}/view",  # public page, no login
        posted=to_iso(r.get("postedDate")),
        due=to_iso(r.get("responseDeadLine")),
        category=categorize(title, naics=naics),
        naics=naics,
        set_aside=r.get("typeOfSetAsideDescription") or None,
        state=state,
        city=city,
        value=value,
        status="open" if str(r.get("active", "Yes")).lower() in ("yes", "true") else "closed",
    )
