"""State, county, city and school bid feeds published on Socrata open-data portals.

Each feed is one entry in FEEDS: where it lives, a SoQL filter for open items,
and a function that maps a row into an Opportunity.
"""
from __future__ import annotations

import urllib.parse
from datetime import date

from ..categorize import categorize
from ..http import request_json
from ..schema import Opportunity, to_iso

TODAY = lambda: date.today().isoformat()


def _url(v):
    if isinstance(v, dict):
        return v.get("url")
    return v or None


def la_city(r):
    title = r.get("title") or ""
    return dict(source_id=r.get("rampid") or title, kind="contract", level="city",
                agency=f"City of Los Angeles, {r.get('department') or ''}".strip(", "), title=title,
                url=_url(r.get("url")) or "https://www.rampla.org/", posted=to_iso(r.get("bidpost")),
                due=to_iso(r.get("closedate")), state="CA", city="Los Angeles",
                category=categorize(title, hint=r.get("category")))


def montgomery_md(r):
    title = r.get("description") or r.get("number") or ""
    return dict(source_id=r.get("number") or title, kind="contract", level="county",
                agency=f"Montgomery County, MD, {r.get('department') or ''}".strip(", "), title=title,
                url="https://www.montgomerycountymd.gov/PRO/solicitations.html", posted=to_iso(r.get("issuancedate")),
                due=to_iso(r.get("closingdate")), state="MD", city="Rockville",
                category="Construction" if str(r.get("construction", "")).lower() in ("yes", "y", "true") else categorize(title))


def delaware(r):
    title = r.get("contracttitle") or ""
    return dict(source_id=r.get("contractnumber") or title, kind="contract", level="state",
                agency=f"State of Delaware, {r.get('agencycode') or ''}".strip(", "), title=title,
                url=_url(r.get("bidurl")) or "https://mmp.delaware.gov/Bids/", posted=to_iso(r.get("opendate")),
                due=to_iso(r.get("deadlinedate")), state="DE", category=categorize(title))


def nyc_city_record(r):
    title = r.get("short_title") or ""
    amount = r.get("contract_amount")
    try:
        amount = float(amount) if amount else None
    except ValueError:
        amount = None
    return dict(source_id=r.get("request_id") or title, kind="contract", level="city",
                agency=f"New York City, {(r.get('agency_name') or '').title()}".strip(", "), title=title.title() if title.isupper() else title,
                url=f"https://a856-cityrecord.nyc.gov/RequestDetail/{r.get('request_id')}",
                posted=to_iso(r.get("start_date")), due=to_iso(r.get("due_date")), state="NY", city="New York",
                value=amount, category=categorize(title))


def illinois_cdb(r):
    title = r.get("description") or ""
    cost = r.get("approximate_cost")
    try:
        cost = float(str(cost).replace("$", "").replace(",", "")) if cost else None
    except ValueError:
        cost = None
    return dict(source_id=r.get("project_number") or title, kind="forecast", level="state",
                agency="State of Illinois, Capital Development Board", title=f"{title} ({r.get('location_name') or ''})".replace(" ()", ""),
                url="https://cdb.illinois.gov/business/bidding.html", posted=None, due=to_iso(r.get("estimated_bid_date")),
                state="IL", value=cost, category="Construction", status="forecast")


def baton_rouge(r):
    title = r.get("description") or ""
    return dict(source_id=r.get("unique_id") or title, kind="contract", level="city",
                agency=f"City of Baton Rouge / East Baton Rouge Parish, {r.get('department_name') or ''}".strip(", "),
                title=title, url="https://www.brla.gov/1255/Purchasing", posted=None, due=to_iso(r.get("bid_date")),
                state="LA", city="Baton Rouge", category=categorize(title))


def erate_470(r):
    name = r.get("billed_entity_name") or ""
    kind = r.get("applicant_type") or "School"
    nick = (r.get("form_nickname") or "").upper()
    service = ("internet access" if "C1" in nick and "C2" not in nick
               else "network equipment and Wi-Fi" if "C2" in nick and "C1" not in nick
               else "internet, network equipment and Wi-Fi")
    title = f"{name} ({r.get('billed_entity_city', '').title()}, {r.get('billed_entity_state', '')}): E-Rate bid for {service}".replace(" (, )", "")
    return dict(source_id=r.get("application_number") or name, kind="contract", level="school",
                agency=f"{name} ({kind})", title=title,
                url=_url(r.get("f470_number")) or f"https://datahub.usac.org/resource/jp7a-89nd.json?application_number={r.get('application_number')}",
                posted=to_iso(r.get("certified_datetime") or r.get("created_datetime")),
                due=to_iso(r.get("allowable_contract_date")), state=r.get("billed_entity_state"),
                city=(r.get("billed_entity_city") or "").title() or None, category="IT & Telecom")


FEEDS = [
    ("data.lacity.org", "hf3r-utnq", "closedate >= '{today}'", la_city),
    ("data.montgomerycountymd.gov", "eeq6-nnwe", "closingdate >= '{today}'", montgomery_md),
    ("data.delaware.gov", "2hnj-zwix", "deadlinedate >= '{today}'", delaware),
    ("data.cityofnewyork.us", "dg92-zbpx", "section_name = 'Procurement' AND due_date >= '{today}'", nyc_city_record),
    ("illinois-edp.data.socrata.com", "6rb8-ntpm", None, illinois_cdb),
    ("data.brla.gov", "u9zk-8nix", "bid_date >= '{today}'", baton_rouge),
    ("datahub.usac.org", "jp7a-89nd", "allowable_contract_date >= '{today}' AND f470_status = 'Certified'", erate_470),
]


def fetch_feed(domain, dataset, where, mapper, limit=5000) -> list[Opportunity]:
    params = {"$limit": limit}
    if where:
        params["$where"] = where.format(today=TODAY())
    rows = request_json(f"https://{domain}/resource/{dataset}.json?{urllib.parse.urlencode(params)}")
    out = []
    for r in rows:
        d = mapper(r)
        if not d.get("title"):
            continue
        out.append(Opportunity(source=domain, **d))
    return out


def fetch() -> tuple[list[Opportunity], dict]:
    out, errors = [], {}
    for domain, dataset, where, mapper in FEEDS:
        try:
            rows = fetch_feed(domain, dataset, where, mapper)
            print(f"  {domain}/{dataset}: {len(rows)}")
            out.extend(rows)
        except Exception as e:
            errors[f"{domain}/{dataset}"] = f"{type(e).__name__}: {e}"
            print(f"  {domain}/{dataset}: FAILED {e}")
    return out, errors
