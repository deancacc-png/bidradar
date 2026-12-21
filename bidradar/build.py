"""Fetch every source, merge into the rolling store, and write the public data files."""
from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from .schema import FIELDS
from .sources import grants_gov, sam_gov, socrata

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
SITE = os.environ.get("BIDRADAR_SITE", "https://deancacc-png.github.io/bidradar")
STALE_NO_DUE_DAYS = 90
# Sources that return their full open set each run, so "no due date" still means open.
FULL_REFRESH = {"grants.gov"} | {d for d, *_ in socrata.FEEDS}


def load_store() -> dict[str, dict]:
    path = DATA / "opportunities.json"
    if not path.exists():
        return {}
    items = json.loads(path.read_text()).get("items", [])
    return {o["id"]: o for o in items}


def still_open(o: dict, today: str) -> bool:
    if o.get("status") == "closed":
        return False
    if o.get("due"):
        return o["due"] >= today
    if o.get("source") in FULL_REFRESH:
        return True
    posted = o.get("posted") or today
    cutoff = (date.fromisoformat(today) - timedelta(days=STALE_NO_DUE_DAYS)).isoformat()
    return posted >= cutoff


def _socrata(errors: dict):
    rows, errs = socrata.fetch()
    errors.update(errs)
    return rows


def run(sources: list[str] | None = None) -> dict:
    today = date.today().isoformat()
    store = load_store()
    had_sam = any(o["source"] == "sam.gov" for o in store.values())
    fetched: dict[str, int] = {}
    errors: dict[str, str] = {}

    jobs = {
        "grants.gov": lambda: grants_gov.fetch(),
        "sam.gov": lambda: sam_gov.fetch(days_back=2 if had_sam else 14),
        "state-local": lambda: _socrata(errors),
    }
    for name, job in jobs.items():
        if sources and name not in sources:
            continue
        try:
            rows = job()
        except Exception as e:  # one bad source must not sink the rest
            errors[name] = f"{type(e).__name__}: {e}"
            print(f"{name}: FAILED {errors[name]}", file=sys.stderr)
            continue
        fetched[name] = len(rows)
        refreshed = {o.source for o in rows} & FULL_REFRESH
        if refreshed:
            # These sources return their full open set, so it replaces what we had.
            store = {k: v for k, v in store.items() if v["source"] not in refreshed}
        for o in rows:
            d = o.to_dict()
            prev = store.get(d["id"])
            d["first_seen"] = prev.get("first_seen", today) if prev else today
            store[d["id"]] = d
        print(f"{name}: {len(rows)} fetched")

    items = sorted(
        (o for o in store.values() if still_open(o, today)),
        key=lambda o: (o.get("posted") or "", o["id"]),
        reverse=True,
    )
    write_outputs(items, today, fetched, errors)
    return {"count": len(items), "fetched": fetched, "errors": errors}


def write_outputs(items: list[dict], today: str, fetched: dict, errors: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    week_ago = (date.fromisoformat(today) - timedelta(days=7)).isoformat()
    new = [o for o in items if (o.get("first_seen") or "") >= week_ago]
    closing = sorted(
        (o for o in items if o.get("due") and o["due"] <= (date.fromisoformat(today) + timedelta(days=7)).isoformat()),
        key=lambda o: o["due"],
    )

    def dump(name, payload):
        (DATA / name).write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False))

    dump("opportunities.json", {"updated": now, "count": len(items), "fields": FIELDS + ["first_seen"], "items": items})
    dump("new-this-week.json", {"updated": now, "count": len(new), "items": new})
    dump("closing-soon.json", {"updated": now, "count": len(closing), "items": closing})

    stats = {
        "updated": now,
        "open": len(items),
        "new_this_week": len(new),
        "closing_7_days": len(closing),
        "by_source": Counter(o["source"] for o in items),
        "by_kind": Counter(o["kind"] for o in items),
        "by_level": Counter(o["level"] for o in items),
        "by_category": Counter(o["category"] for o in items).most_common(),
        "by_state": Counter(o["state"] for o in items if o.get("state")).most_common(),
        "last_run": {"fetched": fetched, "errors": errors},
    }
    (DATA / "stats.json").write_text(json.dumps(stats, indent=1))

    with open(DATA / "opportunities.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS + ["first_seen"], extrasaction="ignore")
        w.writeheader()
        w.writerows(items)

    write_feed(new[:200], now)


def write_feed(items: list[dict], now: str) -> None:
    entries = []
    for o in items:
        desc = f"{o['agency']} | {o['kind']} | {o['category']}" + (f" | due {o['due']}" if o.get("due") else "")
        entries.append(
            f"<item><title>{escape(o['title'])}</title><link>{escape(o['url'])}</link>"
            f"<guid isPermaLink=\"false\">{o['id']}</guid><description>{escape(desc)}</description></item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>BidRadar: new bids and grants</title><link>{SITE}</link>"
        f"<description>New open government bids and grants, updated daily.</description>"
        f"<lastBuildDate>{now}</lastBuildDate>{''.join(entries)}</channel></rss>"
    )
    (DATA / "feed.xml").write_text(xml, encoding="utf-8")


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1:] or None), indent=1))
