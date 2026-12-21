from mcp_server import pro, server


def test_filters():
    f = pro.build_filters("roof repair", naics="238160", state="id", years=2)
    assert f["keywords"] == ["roof repair"] and f["naics_codes"] == {"require": ["238160"]}
    assert f["place_of_performance_locations"][0]["state"] == "ID"
    assert "naics_codes" not in pro.build_filters(naics="1", kind="grant")


def test_pro_gated_without_key(monkeypatch):
    monkeypatch.delenv("MCP_LICENSE_KEY", raising=False)
    r = server.past_awards("roof")
    assert r["error"] == "premium_required"
