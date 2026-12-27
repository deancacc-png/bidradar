# BidRadar

Every open government bid and grant, in one free search and one clean data feed, built for people and AI agents.

**Search:** https://deancacc-png.github.io/bidradar/

Sources today:

- **SAM.gov**: federal contract opportunities (solicitations, pre-solicitations, sources sought, combined synopses).
- **Grants.gov**: open and forecasted federal grants.
- **E-Rate (USAC Form 470)**: school districts and libraries in every state asking for bids on internet, network gear and Wi-Fi.
- **State, county and city**: Delaware, Illinois Capital Development Board, Los Angeles, New York City, Montgomery County MD, Baton Rouge.

Next: more state procurement portals, county and city bid boards, and private bid boards.

## Free data

| File | What it is |
| --- | --- |
| [`opportunities.json`](https://deancacc-png.github.io/bidradar/data/opportunities.json) | Everything open right now |
| [`new-this-week.json`](https://deancacc-png.github.io/bidradar/data/new-this-week.json) | First seen in the last 7 days |
| [`closing-soon.json`](https://deancacc-png.github.io/bidradar/data/closing-soon.json) | Due in the next 7 days |
| [`opportunities.csv`](https://deancacc-png.github.io/bidradar/data/opportunities.csv) | Spreadsheet version |
| [`feed.xml`](https://deancacc-png.github.io/bidradar/data/feed.xml) | RSS of new items |
| [`llms.txt`](https://deancacc-png.github.io/bidradar/llms.txt) | Guide for AI agents |

Every item has the same fields: `id, source, kind, level, agency, title, category, naics, set_aside, state, city, posted, due, value, status, url, first_seen`.

## How it works

A GitHub Actions job runs daily, pulls each source, normalizes it into one schema, drops anything closed, and commits the files in `docs/data/`. GitHub Pages serves the site and the files. No servers, no database.

Run it yourself:

```bash
export SAM_API_KEY=...   # free at sam.gov, optional
python -m bidradar.build
```

Always confirm details on the official listing before you bid.

## For AI agents (MCP server)

BidRadar ships an MCP server with five tools: `search_opportunities`, `get_opportunity`, `closing_soon`, `new_opportunities` and `market_summary`.

Add it to Claude Desktop, Claude Code, Cursor or any MCP client:

```json
{
  "mcpServers": {
    "bidradar": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/deancacc-png/bidradar@v0.3.0", "bidradar-mcp"]
    }
  }
}
```

The install is pinned to release v0.3.0. Or run the container instead: `docker run -i --rm ghcr.io/deancacc-png/bidradar:0.3.0`.

**BidRadar Pro** (paid, on MCP Marketplace) adds `past_awards` (who won similar work and for how much), `top_winners` (the competition, by dollars won) and `price_benchmark` (typical award size), live from USAspending.gov.

Example asks: "Find small-business construction contracts in Texas due in the next two weeks", "What rural health grants opened this month?", "List HVAC (NAICS 238220) solicitations closing soon".

<!-- mcp-name: io.github.deancacc-png/bidradar -->
