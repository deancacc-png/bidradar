"""Plain-English categories from NAICS codes and title keywords."""
from __future__ import annotations

import re

NAICS_SECTORS = {
    "11": "Agriculture & Natural Resources", "21": "Energy & Mining", "22": "Utilities & Energy",
    "23": "Construction", "31": "Manufacturing & Products", "32": "Manufacturing & Products",
    "33": "Manufacturing & Products", "42": "Supplies & Equipment", "44": "Supplies & Equipment",
    "45": "Supplies & Equipment", "48": "Transportation & Logistics", "49": "Transportation & Logistics",
    "51": "IT & Telecom", "52": "Finance & Insurance", "53": "Real Estate & Leasing",
    "54": "Professional Services", "55": "Professional Services", "56": "Facilities & Support Services",
    "61": "Education & Training", "62": "Healthcare & Social Services", "71": "Arts & Recreation",
    "72": "Food & Lodging", "81": "Repair & Maintenance", "92": "Public Administration",
}

# Order matters: first match wins.
KEYWORDS = [
    ("Construction", r"construct|renovat|repair of build|roof|paving|asphalt|bridge|hvac|electrical|plumb|demolition|concrete|excavat|design[- ]build|general contractor|a-e services|architect"),
    ("IT & Telecom", r"software|cyber|cloud|network|it services|information technology|data center|telecom|computer|license|saas|digital"),
    ("Healthcare & Social Services", r"health|medical|clinic|hospital|nursing|pharma|behavioral|substance|opioid|mental|patient|dental|vaccine"),
    ("Research & Science", r"research|scien|laborator|study|r&d|innovation|stem|biomedical|nsf|sbir|sttr"),
    ("Education & Training", r"education|school|student|training|teacher|curriculum|workforce|apprentice|scholarship|fellowship"),
    ("Energy & Environment", r"energy|solar|wind|battery|electric vehicle|ev charg|climate|environment|water quality|conservation|wildlife|forest|wildfire|resilien"),
    ("Transportation & Logistics", r"transport|transit|freight|shipping|aviation|airport|vehicle|fleet|highway|rail|port"),
    ("Facilities & Support Services", r"janitorial|custodial|grounds|landscap|security guard|snow removal|pest|waste|facility|facilities|maintenance services"),
    ("Supplies & Equipment", r"supply|supplies|equipment|parts|furniture|uniform|purchase of|procure|brand name|spare"),
    ("Professional Services", r"consult|advisory|audit|legal|engineering services|program support|management support|translation|staffing"),
    ("Community & Economic Development", r"community|housing|economic development|small business|rural|tribal|arts|museum|library|humanities"),
    ("Public Safety & Defense", r"law enforcement|police|fire|emergency|homeland|defense|ammunition|weapon|military|justice"),
    ("Agriculture & Food", r"agricultur|farm|food|nutrition|crop|livestock|fisher"),
]
_KW = [(c, re.compile(p, re.I)) for c, p in KEYWORDS]


def categorize(title: str = "", naics: str | None = None, hint: str | None = None) -> str:
    text = f"{title} {hint or ''}"
    for cat, rx in _KW:
        if rx.search(text):
            return cat
    if naics:
        sector = NAICS_SECTORS.get(str(naics)[:2])
        if sector:
            return sector
    return "Other"
