"""E-Rate bid leads: open FCC Form 470 requests from USAC's public data, with services and contacts."""
import collections
import json
import urllib.parse
import urllib.request
from datetime import date

from apify import Actor

BASE = "https://datahub.usac.org/resource/"


def soql(ds, where, limit=50000):
    q = urllib.parse.urlencode({"$where": where, "$limit": limit})
    with urllib.request.urlopen(f"{BASE}{ds}.json?{q}", timeout=180) as r:
        return json.load(r)


def svc_text(rows):
    parts = []
    for s in rows:
        bit = s.get("function") or s.get("service_type") or ""
        if s.get("quantity"):
            bit += f" x{s['quantity']}{(' ' + s['unit']) if s.get('unit') and s['unit'] != 'Each' else ''}"
        if s.get("manufacturer") and s["manufacturer"] not in ("Any", "No Preference"):
            bit += f" ({s['manufacturer']})"
        parts.append(bit.strip())
    return "; ".join(dict.fromkeys(p for p in parts if p))


async def main():
    async with Actor:
        inp = await Actor.get_input() or {}
        fy = str(inp.get("fundingYear") or "2027")
        states = {s.strip().upper() for s in inp.get("states") or [] if s.strip()}
        cat = inp.get("category") or "any"
        only_open = inp.get("onlyOpen", True)
        kw = (inp.get("keyword") or "").lower().strip()
        max_items = int(inp.get("maxItems") or 500)
        today = date.today().isoformat()

        where = f"funding_year='{fy}' AND f470_status='Certified'"
        if len(states) == 1:
            where += f" AND billed_entity_state='{next(iter(states))}'"
        Actor.log.info(f"Fetching Form 470s: {where}")
        forms = soql("jp7a-89nd", where)
        services = soql("39tn-hjzv", f"funding_year='{fy}'")
        by_app = collections.defaultdict(list)
        for s in services:
            by_app[s.get("application_number")].append(s)

        out = []
        for f in forms:
            st = f.get("billed_entity_state")
            if states and st not in states:
                continue
            deadline = (f.get("allowable_contract_date") or "")[:10]
            if only_open and deadline < today:
                continue
            sv = by_app.get(f.get("application_number"), [])
            cats = sorted({s.get("service_category") or "" for s in sv} - {""})
            if cat != "any" and not any(cat in c for c in cats):
                continue
            text = svc_text(sv)
            if kw and kw not in text.lower():
                continue
            pdf = f.get("f470_number", {}).get("url") if isinstance(f.get("f470_number"), dict) else None
            out.append({
                "deadline": deadline,
                "applicant": f.get("billed_entity_name"),
                "applicantType": f.get("applicant_type"),
                "city": (f.get("billed_entity_city") or "").title(),
                "state": st,
                "entitiesCovered": f.get("number_of_eligible_entities"),
                "categories": ", ".join(cats),
                "services": text,
                "hasRfp": any((s.get("rfp_identifier") or "No") != "No" for s in sv),
                "contactName": f.get("technical_contact_name") or f.get("contact_name"),
                "contactEmail": f.get("technical_contact_email") or f.get("contact_email"),
                "contactPhone": f.get("technical_contact_phone") or f.get("contact_phone"),
                "applicantPhone": f.get("billed_entity_phone"),
                "website": f.get("website_url"),
                "form470Number": f.get("application_number"),
                "form470Url": pdf,
                "certified": (f.get("certified_datetime") or "")[:10],
                "fundingYear": fy,
            })
        out.sort(key=lambda r: r["deadline"])
        out = out[:max_items]
        Actor.log.info(f"Pushing {len(out)} results")
        for i in range(0, len(out), 200):
            await Actor.push_data(out[i:i + 200])
