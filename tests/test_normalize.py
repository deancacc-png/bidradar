from bidradar.categorize import categorize
from bidradar.schema import to_iso
from bidradar.sources import grants_gov, sam_gov


def test_dates():
    assert to_iso("12/18/2026") == "2026-12-18"
    assert to_iso("2026-12-30T17:00:00-05:00") == "2026-12-30"
    assert to_iso(None) is None


def test_categorize():
    assert categorize("Roof replacement, Building 12") == "Construction"
    assert categorize("Widget order", naics="541330") == "Professional Services"


def test_grants_normalize():
    o = grants_gov.normalize({"id": 123, "title": "Rural health clinic expansion", "agency": "HRSA",
                              "openDate": "12/01/2026", "closeDate": "02/01/2027", "oppStatus": "posted"})
    d = o.to_dict()
    assert d["kind"] == "grant" and d["due"] == "2027-02-01" and d["category"] == "Healthcare & Social Services"


def test_sam_normalize():
    o = sam_gov.normalize({"noticeId": "abc", "title": "HVAC Repair", "fullParentPathName": "VETERANS AFFAIRS, DEPARTMENT OF.VHA",
                           "postedDate": "2026-12-20", "responseDeadLine": "2027-01-05T14:00:00-05:00",
                           "naicsCode": "238220", "placeOfPerformance": {"state": {"code": "ID"}, "city": {"name": "Boise"}},
                           "typeOfSetAsideDescription": "Total Small Business Set-Aside (FAR 19.5)", "active": "Yes",
                           "uiLink": "https://sam.gov/opp/abc/view"})
    d = o.to_dict()
    assert d["state"] == "ID" and d["category"] == "Construction" and d["due"] == "2027-01-05"


def test_socrata_mappers():
    from bidradar.sources import socrata
    from bidradar.schema import Opportunity
    for domain, _, _, fn in socrata.FEEDS:
        d = fn({"title": "Paving project", "description": "Paving project", "contracttitle": "Paving project",
                "short_title": "PAVING PROJECT", "billed_entity_name": "Lincoln USD", "request_id": "1"})
        assert d["title"]
        Opportunity(source=domain, **d).to_dict()
