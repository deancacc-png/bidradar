FROM python:3.12-slim
LABEL io.modelcontextprotocol.server.name="io.github.deancacc-png/bidradar"
LABEL org.opencontainers.image.source="https://github.com/deancacc-png/bidradar"
LABEL org.opencontainers.image.description="BidRadar MCP server: search every open U.S. government bid and grant."
LABEL org.opencontainers.image.licenses="MIT"
WORKDIR /app
COPY pyproject.toml README.md ./
COPY mcp_server ./mcp_server
RUN pip install --no-cache-dir .
ENTRYPOINT ["bidradar-mcp"]
