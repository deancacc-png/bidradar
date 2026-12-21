import json
import os
from pathlib import Path

import pytest

from mcp_server import data

SAMPLE = {"updated": "x", "items": [
    {"id": "a1", "kind": "contract", "title": "Roof repair Bldg 3", "agency": "VA", "category": "Construction",
     "state": "ID", "naics": "238160", "set_aside": "Total Small Business Set-Aside", "posted": "2026-12-20", "due": "2099-01-01"},
    {"id": "b2", "kind": "grant", "title": "Rural health clinics", "agency": "HRSA", "category": "Healthcare & Social Services",
     "posted": "2026-11-01", "due": None},
]}


@pytest.fixture(autouse=True)
def sample(tmp_path, monkeypatch):
    p = tmp_path / "o.json"
    p.write_text(json.dumps(SAMPLE))
    monkeypatch.setenv("BIDRADAR_DATA_FILE", str(p))


def test_search_filters():
    assert data.search("roof")["total"] == 1
    assert data.search(kind="grant")["items"][0]["id"] == "b2"
    assert data.search(state="id", naics_prefix="2381")["total"] == 1
    assert data.search(set_aside="small business")["total"] == 1
    assert data.search(due_within_days=3)["total"] == 0


def test_get_and_summary():
    assert data.get("a1")["agency"] == "VA"
    assert data.get("zzz") is None
    assert data.summary()["open"] == 2
