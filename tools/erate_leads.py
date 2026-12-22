"""Build the E-Rate bid-lead workbook: every open FCC Form 470 with services requested and contacts."""
import collections, json, sys, urllib.parse, urllib.request
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE = "https://datahub.usac.org/resource/"
TODAY = date.today().isoformat()
FY = sys.argv[1] if len(sys.argv) > 1 else "2027"


def soql(ds, where, limit=50000):
    q = urllib.parse.urlencode({"$where": where, "$limit": limit})
    return json.load(urllib.request.urlopen(f"{BASE}{ds}.json?{q}", timeout=120))


forms = soql("jp7a-89nd", f"funding_year='{FY}' AND f470_status='Certified'")
services = soql("39tn-hjzv", f"funding_year='{FY}'")
by_app = collections.defaultdict(list)
for s in services:
    by_app[s.get("application_number")].append(s)


def svc_text(rows):
    parts = []
    for s in rows:
        bit = s.get("function") or s.get("service_type") or ""
        if s.get("quantity"):
            bit += f" x{s['quantity']}{(' ' + s['unit']) if s.get('unit') and s['unit'] != 'Each' else ''}"
        if s.get("manufacturer") and s["manufacturer"] not in ("Any", "No Preference"):
            bit += f" ({s['manufacturer']})"
        if s.get("minimum_capacity"):
            bit += f" {s['minimum_capacity']}-{s.get('maximum_capacity') or ''}"
        parts.append(bit.strip())
    return "; ".join(dict.fromkeys(p for p in parts if p))


def cats(rows):
    return ", ".join(sorted({s.get("service_category") or "" for s in rows} - {""}))


rows = []
for f in forms:
    sv = by_app.get(f.get("application_number"), [])
    deadline = (f.get("allowable_contract_date") or "")[:10]
    pdf = f.get("f470_number", {}).get("url") if isinstance(f.get("f470_number"), dict) else None
    rows.append({
        "Status": "OPEN" if deadline >= TODAY else "Closed (may still be evaluating)",
        "Bid deadline (allowable contract date)": deadline,
        "Applicant": f.get("billed_entity_name"),
        "Type": f.get("applicant_type"),
        "City": (f.get("billed_entity_city") or "").title(),
        "State": f.get("billed_entity_state"),
        "Schools/libraries covered": f.get("number_of_eligible_entities"),
        "Categories": cats(sv),
        "Services requested": svc_text(sv),
        "Has RFP": "Yes" if any((s.get("rfp_identifier") or "No") != "No" for s in sv) else "No",
        "Bid contact": f.get("technical_contact_name") or f.get("contact_name"),
        "Bid contact email": f.get("technical_contact_email") or f.get("contact_email"),
        "Bid contact phone": f.get("technical_contact_phone") or f.get("contact_phone"),
        "Applicant phone": f.get("billed_entity_phone"),
        "Website": f.get("website_url"),
        "Form 470 #": f.get("application_number"),
        "Form 470 PDF": pdf,
        "Certified": (f.get("certified_datetime") or "")[:10],
    })
rows.sort(key=lambda r: (r["Status"] != "OPEN", r["Bid deadline (allowable contract date)"]))
open_rows = [r for r in rows if r["Status"] == "OPEN"]
print("forms", len(forms), "services", len(services), "open", len(open_rows))

wb = Workbook()
ws0 = wb.active
ws0.title = "Read me"
info = [
    [f"E-Rate FY{FY} Bid Leads: every school and library asking for bids"],
    [f"Built {TODAY} from USAC's public FCC Form 470 data."],
    [f"{len(open_rows):,} open requests (deadline today or later) and {len(rows) - len(open_rows):,} recently closed ones."],
    [""],
    ["How to use it"],
    ["1. Filter the Open Bids tab by State and Categories (Category 1 = internet access, Category 2 = Wi-Fi, switches, cabling, firewalls)."],
    ["2. Email the Bid contact before the deadline. Put the applicant name and Form 470 # in the subject line."],
    ["3. Open the Form 470 PDF for full requirements. If Has RFP = Yes, ask the contact for the RFP documents."],
    ["4. You must have a SPIN (E-Rate service provider ID) to be paid by E-Rate. Get one free from USAC (FCC Form 498)."],
    [""],
    ["Closed requests can still be worth a call: many applicants evaluate bids for weeks after the deadline."],
    ["Always confirm details on the Form 470 itself. This workbook is a convenience copy of public records."],
]
for line in info:
    ws0.append(line)
ws0["A1"].font = Font(bold=True, size=14)
ws0["A5"].font = Font(bold=True)
ws0.column_dimensions["A"].width = 120


def sheet(title, data):
    ws = wb.create_sheet(title)
    heads = list(rows[0].keys())
    ws.append(heads)
    for r in data:
        ws.append([r[h] for h in heads])
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=1, column=i)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0B6E4F")
        width = {"Services requested": 70, "Applicant": 36, "Bid contact email": 32, "Form 470 PDF": 40}.get(h, 16)
        ws.column_dimensions[get_column_letter(i)].width = width
    for row in ws.iter_rows(min_row=2):
        row[heads.index("Services requested")].alignment = Alignment(wrap_text=False)
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions


sheet("Open bids", open_rows)
sheet("Recently closed", [r for r in rows if r["Status"] != "OPEN"])
st = wb.create_sheet("By state")
st.append(["State", "Open requests", "Category 1", "Category 2"])
cnt = collections.Counter(r["State"] for r in open_rows)
for s_, n in cnt.most_common():
    c1 = sum(1 for r in open_rows if r["State"] == s_ and "Category 1" in r["Categories"])
    c2 = sum(1 for r in open_rows if r["State"] == s_ and "Category 2" in r["Categories"])
    st.append([s_, n, c1, c2])
wb.save(f"out/erate-fy{FY}-bid-leads.xlsx")

# Free sample: 15 open rows, contacts masked
sample = Workbook()
ws = sample.active
ws.title = "Sample"
heads = [h for h in rows[0] if h not in ("Bid contact email", "Bid contact phone", "Applicant phone")]
ws.append(heads)
for r in open_rows[:15]:
    ws.append([r[h] for h in heads])
ws.append([])
ws.append([f"Full version: {len(open_rows):,} open requests with bid contact names, emails and phones."])
sample.save(f"out/erate-fy{FY}-bid-leads-SAMPLE.xlsx")
json.dump({"open": len(open_rows), "closed": len(rows) - len(open_rows), "by_state": cnt.most_common(),
           "cat1": sum("Category 1" in r["Categories"] for r in open_rows),
           "cat2": sum("Category 2" in r["Categories"] for r in open_rows)}, open("out/summary.json", "w"))

# State editions: one workbook per state with at least 60 open requests
for st_code, n in cnt.most_common():
    if not st_code or n < 60:
        continue
    swb = Workbook()
    s0 = swb.active
    s0.title = "Read me"
    for line in [[f"E-Rate FY{FY} Bid Leads: {st_code} edition"],
                 [f"Built {TODAY} from USAC's public FCC Form 470 data."],
                 [f"{n:,} open requests in {st_code} (deadline today or later)."], [""]] + info[4:]:
        s0.append(line)
    s0["A1"].font = Font(bold=True, size=14)
    s0.column_dimensions["A"].width = 120
    wb, keep = swb, wb
    sheet("Open bids", [r for r in open_rows if r["State"] == st_code])
    sheet("Recently closed", [r for r in rows if r["Status"] != "OPEN" and r["State"] == st_code])
    swb.save(f"out/erate-fy{FY}-bid-leads-{st_code}.xlsx")
    wb = keep
