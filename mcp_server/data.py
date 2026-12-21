"""Load and query the BidRadar dataset. Pure Python, no MCP imports, so it is easy to test."""
from __future__ import annotations

import json
import os
import time
import urllib.request
from datetime import date, timedelta

SOURCES = [
    os.environ.get("BIDRADAR_DATA_URL", "https://deancacc-png.github.io/bidradar/data/opportunities.json"),
    "https://raw.githubusercontent.com/deancacc-png/bidradar/main/docs/data/opportunities.json",
]
TTL = int(os.environ.get("BIDRADAR_CACHE_SECONDS", "3600"))
_cache: dict = {"at": 0.0, "data": None}


def load() -> dict:
    local = os.environ.get("BIDRADAR_DATA_FILE")
    if local:
        with open(local, encoding="utf-8") as f:
            return json.load(f)
    if _cache["data"] is not None and time.time() - _cache["at"] < TTL:
        return _cache["data"]
    last = None
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BidRadar-MCP/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            _cache.update(at=time.time(), data=data)
            return data
        except Exception as e:  # try the next mirror
            last = e
    if _cache["data"] is not None:
        return _cache["data"]
    raise RuntimeError(f"BidRadar data unavailable: {last}")


def _match(o: dict, words: list[str]) -> bool:
    hay = f"{o.get('title','')} {o.get('agency','')} {o.get('naics') or ''} {o.get('category','')}".lower()
    return all(w in hay for w in words)


def search(query: str = "", kind: str | None = None, category: str | None = None, state: str | None = None,
           naics_prefix: str | None = None, set_aside: str | None = None, due_within_days: int | None = None,
           posted_within_days: int | None = None, min_value: float | None = None, sort: str = "newest",
           limit: int = 25, offset: int = 0) -> dict:
    items = load()["items"]
    today = date.today()
    words = [w for w in (query or "").lower().split() if w]
    due_cut = (today + timedelta(days=due_within_days)).isoformat() if due_within_days is not None else None
    post_cut = (today - timedelta(days=posted_within_days)).isoformat() if posted_within_days is not None else None
    out = []
    for o in items:
        if kind and o.get("kind") != kind.lower():
            continue
        if category and category.lower() not in (o.get("category") or "").lower():
            continue
        if state and (o.get("state") or "").upper() != state.upper():
            continue
        if naics_prefix and not str(o.get("naics") or "").startswith(str(naics_prefix)):
            continue
        if set_aside and set_aside.lower() not in (o.get("set_aside") or "").lower():
            continue
        if due_cut and not (o.get("due") and o["due"] <= due_cut):
            continue
        if post_cut and (o.get("posted") or "") < post_cut:
            continue
        if min_value is not None and (o.get("value") or 0) < min_value:
            continue
        if words and not _match(o, words):
            continue
        out.append(o)
    if sort == "due":
        out.sort(key=lambda o: o.get("due") or "9999-12-31")
    limit = max(1, min(int(limit), 100))
    return {"total": len(out), "offset": offset, "returned": len(out[offset:offset + limit]),
            "items": out[offset:offset + limit]}


def get(opportunity_id: str) -> dict | None:
    for o in load()["items"]:
        if o["id"] == opportunity_id:
            return o
    return None


def summary() -> dict:
    data = load()
    items = data["items"]
    count = lambda key: _top(items, key)
    return {"updated": data.get("updated"), "open": len(items), "by_kind": count("kind"),
            "by_source": count("source"), "by_category": count("category"), "top_states": count("state")[:15]}


def _top(items, key):
    c: dict = {}
    for o in items:
        v = o.get(key)
        if v:
            c[v] = c.get(v, 0) + 1
    return sorted(c.items(), key=lambda kv: -kv[1])
