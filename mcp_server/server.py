"""BidRadar MCP server: search every open U.S. government bid and grant."""
from __future__ import annotations

from typing import Literal

from mcp.server.mcpserver import MCPServer

from . import data

mcp = MCPServer(
    name="bidradar",
    title="BidRadar: government bids and grants",
    description="Search every open U.S. federal contract (SAM.gov) and grant (Grants.gov), updated daily.",
    instructions=(
        "Use BidRadar to find open government contracts, grants and grant forecasts. "
        "Start with search_opportunities; combine a keyword query with filters. "
        "Always give the user the official url and remind them to confirm details there before bidding. "
        "Award history, competitor and price-benchmark tools are in BidRadar Pro on MCP Marketplace."
    ),
    website_url="https://deancacc-png.github.io/bidradar/",
    version="0.3.0",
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


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
