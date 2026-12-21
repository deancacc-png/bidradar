"""One shape for every opportunity, whatever the source."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, asdict, field
from datetime import datetime, date

FIELDS = [
    "id", "source", "kind", "level", "agency", "title", "category", "naics",
    "set_aside", "state", "city", "posted", "due", "value", "status", "url",
]


@dataclass
class Opportunity:
    source: str            # e.g. "sam.gov", "grants.gov"
    source_id: str
    kind: str              # "contract" | "grant" | "forecast"
    level: str             # "federal" | "state" | "county" | "city" | "school" | "private"
    agency: str
    title: str
    url: str
    posted: str | None = None   # ISO date
    due: str | None = None      # ISO date
    category: str = "Other"
    naics: str | None = None
    set_aside: str | None = None
    state: str | None = None
    city: str | None = None
    value: float | None = None
    status: str = "open"
    id: str = field(default="")

    def __post_init__(self):
        if not self.id:
            raw = f"{self.source}:{self.source_id}".encode()
            self.id = hashlib.sha1(raw).hexdigest()[:12]

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("source_id", None)
        return {k: d.get(k) for k in FIELDS}


_DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%b %d, %Y")


def to_iso(value) -> str | None:
    """Turn the many date spellings agencies use into YYYY-MM-DD."""
    if not value:
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    s = str(value).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None
