"""BidRadar MCP server: search every open U.S. government bid and grant."""
from __future__ import annotations

from typing import Literal

from mcp.server.mcpserver import MCPServer

from . import data, pro

PRO_SLUG = "bidradar"
UPGRADE = "https://mcp-marketplace.io/server/bidradar"


def _require_pro() -> dict | None:
    """Pro tools need a license key in MCP_LICENSE_KEY. Returns an error dict, or None if licensed."""
    try:
        from mcp_marketplace_license import verify_license
    except ImportError:
        return {"error": "premium_required", "message": "Install mcp-marketplace-license to use Pro tools.", "upgrade": UPGRADE}
    result = verify_license(slug=PRO_SLUG)
    if result.get("valid"):
        return None
    return {"error": "premium_required", "reason": result.get("reason"),
            "message": "This is a BidRadar Pro tool. Set MCP_LICENSE_KEY to your Pro key.", "upgrade": UPGRADE}

mcp = MCPServer(
    name="bidradar",
    title="BidRadar: government bids and grants",
    description="Search every open U.S. federal contract (SAM.gov) and grant (Grants.gov), updated daily.",
    instructions=(
        "Use BidRadar to find open government contracts, grants and grant forecasts. "
        "Start with search_opportunities; combine a keyword query with filters. "
        "Always give the user the official url and remind them to confirm details there before bidding."
    ),
    website_url="https://deancacc-png.github.io/bidradar/",
    version="0.2.0",
)

Kind = Literal["contract", "grant", "forecast"]


@mcp.tool()
def search_opportunities(
    query: str = "",
    kind: Kind | None = None,
    category: str | None = None,
    state: str | None = None,
    naics_prefix: str | None = None,
    set_aside: str | None = None,
    due_within_days: int | None = None,
    posted_within_days: int | None = None,
    min_value: float | None = None,
    sort: Literal["newest", "due"] = "newest",
    limit: int = 25,
    offset: int = 0,
) -> dict:
    """Search open government bids and grants.

    query: keywords matched against title, agency, category and NAICS (all words must match), e.g. "roof repair".
    kind: contract (SAM.gov solicitations), grant (open Grants.gov), or forecast (upcoming grants).
    category: e.g. Construction, IT & Telecom, Healthcare & Social Services, Research & Science.
    state: two-letter place-of-performance code, e.g. "TX".
    naics_prefix: NAICS code or prefix, e.g. "2382" for building equipment contractors.
    set_aside: text match, e.g. "Small Business", "8(a)", "SDVOSB", "HUBZone", "WOSB".
    due_within_days / posted_within_days: date windows from today.
    sort: newest (default) or due (closing soonest). limit max 100.
    """
    return data.search(query, kind, category, state, naics_prefix, set_aside, due_within_days,
                       posted_within_days, min_value, sort, limit, offset)


@mcp.tool()
def get_opportunity(opportunity_id: str) -> dict:
    """Get one opportunity by its BidRadar id (from search results)."""
    o = data.get(opportunity_id)
    return o or {"error": f"No open opportunity with id {opportunity_id}. It may have closed."}


@mcp.tool()
def closing_soon(days: int = 7, kind: Kind | None = None, state: str | None = None, query: str = "", limit: int = 25) -> dict:
    """Open opportunities whose response or application deadline falls within the next `days` days, soonest first."""
    return data.search(query, kind, None, state, None, None, days, None, None, "due", limit, 0)


@mcp.tool()
def new_opportunities(days: int = 7, kind: Kind | None = None, category: str | None = None, state: str | None = None,
                      query: str = "", limit: int = 25) -> dict:
    """Opportunities posted in the last `days` days, newest first."""
    return data.search(query, kind, category, state, None, None, None, days, None, "newest", limit, 0)


@mcp.tool()
def market_summary() -> dict:
    """Counts of open opportunities by type, source, category and state, plus when the data was last updated."""
    return data.summary()


Kinds2 = Literal["contract", "grant"]


@mcp.tool()
def past_awards(query: str = "", naics: str | None = None, state: str | None = None, agency: str | None = None,
                years: int = 3, kind: Kinds2 = "contract", limit: int = 25) -> dict:
    """PRO. Past federal awards like this one, largest first: who won, how much, when, and for which agency.

    Use it to size a bid or see what an agency paid before. agency is the full top-tier name,
    e.g. "Department of Veterans Affairs". years looks back up to 10. Source: USAspending.gov.
    """
    return _require_pro() or pro.past_awards(query, naics, state, agency, years, kind, limit)


@mcp.tool()
def top_winners(query: str = "", naics: str | None = None, state: str | None = None, agency: str | None = None,
                years: int = 3, kind: Kinds2 = "contract", limit: int = 15) -> dict:
    """PRO. The companies or organizations that win the most of this kind of work, by dollars obligated.

    Use it to size up the competition, find teaming partners or prime contractors to subcontract under.
    """
    return _require_pro() or pro.top_winners(query, naics, state, agency, years, kind, limit)


@mcp.tool()
def price_benchmark(query: str = "", naics: str | None = None, state: str | None = None, agency: str | None = None,
                    years: int = 3, kind: Kinds2 = "contract") -> dict:
    """PRO. Typical award size for this kind of work (median, 25th and 75th percentile) from past federal awards."""
    return _require_pro() or pro.price_benchmark(query, naics, state, agency, years, kind)


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
