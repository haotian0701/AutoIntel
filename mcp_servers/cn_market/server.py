"""MCP Server for Chinese market data sources.

Provides tools for accessing Chinese automotive industry data:
- 36kr / Gasgoo news feeds
- CNIPA patent search
- MIIT policy documents
- Market statistics (CAAM, CPCA)

Run standalone: python -m mcp_servers.cn_market.server
"""

from __future__ import annotations

import json
from datetime import datetime

import httpx
import feedparser
from mcp.server import Server
from mcp.types import Tool, TextContent

server = Server("cn-market")


# ---------------------------------------------------------------------------
# RSS / News feeds
# ---------------------------------------------------------------------------

CN_FEEDS = {
    "36kr_auto": "https://36kr.com/feed/auto",
    "gasgoo": "https://auto.gasgoo.com/rss",
    "d1ev": "https://www.d1ev.com/rss",
}


@server.tool()
async def fetch_cn_news(query: str, source: str = "all", max_results: int = 10) -> list[TextContent]:
    """Fetch recent Chinese automotive news from RSS feeds.

    Args:
        query: Search keywords (Chinese preferred)
        source: Feed source — '36kr_auto', 'gasgoo', 'd1ev', or 'all'
        max_results: Maximum articles to return
    """
    results = []
    feeds = CN_FEEDS if source == "all" else {source: CN_FEEDS.get(source, "")}

    for feed_name, feed_url in feeds.items():
        if not feed_url:
            continue
        try:
            parsed = feedparser.parse(feed_url)
            for entry in parsed.entries[:max_results]:
                title = entry.get("title", "")
                # Simple keyword match (in production: use embeddings)
                if query and not any(kw in title for kw in query):
                    continue
                results.append({
                    "source": feed_name,
                    "title": title,
                    "url": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "summary": entry.get("summary", "")[:500],
                })
        except Exception as e:
            results.append({"source": feed_name, "error": str(e)})

    return [TextContent(type="text", text=json.dumps(results, ensure_ascii=False, indent=2))]


# ---------------------------------------------------------------------------
# CNIPA Patent Search (simplified — production would use official API)
# ---------------------------------------------------------------------------


@server.tool()
async def search_cnipa_patents(
    query: str,
    applicant: str = "",
    year_from: int = 2020,
    max_results: int = 10,
) -> list[TextContent]:
    """Search Chinese patent database (CNIPA) via Google Patents proxy.

    Args:
        query: Technology keywords (Chinese or English)
        applicant: Filter by applicant/assignee name
        year_from: Earliest publication year
        max_results: Maximum results
    """
    # In production: use CNIPA's official API or SooPAT
    search_query = f"{query} country:CN"
    if applicant:
        search_query += f" assignee:{applicant}"
    search_query += f" after:{year_from}-01-01"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                "https://patents.google.com/xhr/query",
                params={"url": f"q={search_query}", "num": max_results},
            )
            # Note: Google Patents XHR is not a stable API
            # This is a placeholder — real implementation needs SooPAT or CNIPA API
            return [TextContent(
                type="text",
                text=json.dumps({
                    "query": search_query,
                    "note": "CNIPA API integration pending — using placeholder",
                    "status_code": resp.status_code,
                }, ensure_ascii=False),
            )]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]


# ---------------------------------------------------------------------------
# MIIT Policy Monitor
# ---------------------------------------------------------------------------


@server.tool()
async def fetch_miit_policies(
    keywords: list[str] | None = None,
    category: str = "automotive",
) -> list[TextContent]:
    """Fetch recent MIIT (Ministry of Industry and IT) policy announcements.

    Args:
        keywords: Filter keywords (e.g., ['新能源汽车', '双积分'])
        category: Policy category — 'automotive', 'battery', 'intelligent_connected'
    """
    # Placeholder — real implementation would scrape miit.gov.cn or use RSS
    placeholder = {
        "source": "MIIT Policy Monitor",
        "note": "Direct MIIT integration pending",
        "category": category,
        "keywords": keywords or [],
        "suggested_search": f"site:miit.gov.cn {' '.join(keywords or ['新能源汽车'])}",
        "last_checked": datetime.now().isoformat(),
    }
    return [TextContent(type="text", text=json.dumps(placeholder, ensure_ascii=False, indent=2))]


# ---------------------------------------------------------------------------
# CAAM / CPCA Sales Statistics
# ---------------------------------------------------------------------------


@server.tool()
async def fetch_cn_auto_statistics(
    metric: str = "sales",
    vehicle_type: str = "nev",
    period: str = "monthly",
) -> list[TextContent]:
    """Fetch Chinese automotive market statistics.

    Args:
        metric: 'sales', 'production', 'exports', 'market_share'
        vehicle_type: 'nev', 'bev', 'phev', 'ice', 'all'
        period: 'monthly', 'quarterly', 'annual'
    """
    # Placeholder — real implementation would scrape CAAM/CPCA
    # or use a data provider like MarkLines
    placeholder = {
        "source": "CAAM/CPCA Statistics",
        "note": "Direct API integration pending — use web search as fallback",
        "metric": metric,
        "vehicle_type": vehicle_type,
        "period": period,
        "suggested_queries": [
            f"中国{vehicle_type}汽车{metric} {datetime.now().year}",
            f"乘联会 {period} 销量数据",
            f"中汽协 新能源汽车 产销数据",
        ],
    }
    return [TextContent(type="text", text=json.dumps(placeholder, ensure_ascii=False, indent=2))]


# ---------------------------------------------------------------------------
# Server entry point
# ---------------------------------------------------------------------------

def get_tools() -> list[Tool]:
    """List all available tools for this MCP server."""
    return [
        Tool(
            name="fetch_cn_news",
            description="Fetch Chinese automotive news from 36kr, Gasgoo, D1EV",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search keywords"},
                    "source": {"type": "string", "enum": ["all", "36kr_auto", "gasgoo", "d1ev"]},
                    "max_results": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="search_cnipa_patents",
            description="Search CNIPA Chinese patent database",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "applicant": {"type": "string", "default": ""},
                    "year_from": {"type": "integer", "default": 2020},
                    "max_results": {"type": "integer", "default": 10},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="fetch_miit_policies",
            description="Fetch MIIT automotive policy announcements",
            inputSchema={
                "type": "object",
                "properties": {
                    "keywords": {"type": "array", "items": {"type": "string"}},
                    "category": {"type": "string", "default": "automotive"},
                },
            },
        ),
        Tool(
            name="fetch_cn_auto_statistics",
            description="Fetch Chinese automotive market statistics (CAAM/CPCA)",
            inputSchema={
                "type": "object",
                "properties": {
                    "metric": {"type": "string", "enum": ["sales", "production", "exports", "market_share"]},
                    "vehicle_type": {"type": "string", "enum": ["nev", "bev", "phev", "ice", "all"]},
                    "period": {"type": "string", "enum": ["monthly", "quarterly", "annual"]},
                },
            },
        ),
    ]


if __name__ == "__main__":
    import asyncio
    from mcp.server.stdio import stdio_server

    async def main():
        async with stdio_server() as (read, write):
            await server.run(read, write)

    asyncio.run(main())
