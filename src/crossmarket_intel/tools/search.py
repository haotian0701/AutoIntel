"""Search tools for language-specific researchers.

Each tool wraps Tavily search with region/language-specific configuration.
In production, these would be replaced by or supplemented with MCP servers
that connect to domain-specific APIs (CNIPA, DPMA, KBA, etc.).
"""

from __future__ import annotations

import structlog
from langchain_core.tools import tool
from tavily import TavilyClient

from crossmarket_intel.config import settings

logger = structlog.get_logger()

_tavily = TavilyClient(api_key=settings.tavily_api_key) if settings.tavily_api_key else None


def _search(
    query: str,
    *,
    include_domains: list[str] | None = None,
    exclude_domains: list[str] | None = None,
    max_results: int = 5,
) -> list[dict]:
    """Execute a Tavily search with error handling."""
    if _tavily is None:
        logger.warning("tavily_not_configured", query=query)
        return [{"title": "Search unavailable", "content": "Tavily API key not set", "url": ""}]
    try:
        response = _tavily.search(
            query=query,
            max_results=max_results,
            include_domains=include_domains or [],
            exclude_domains=exclude_domains or [],
        )
        return response.get("results", [])
    except Exception as e:
        logger.error("search_failed", query=query, error=str(e))
        return [{"title": "Search error", "content": str(e), "url": ""}]


# ---------------------------------------------------------------------------
# Chinese market tools
# ---------------------------------------------------------------------------

CN_DOMAINS = [
    "36kr.com",
    "gasgoo.com",
    "auto.gasgoo.com",
    "d1ev.com",
    "cnipa.gov.cn",
    "miit.gov.cn",
    "news.sina.com.cn",
    "finance.sina.com.cn",
    "cls.cn",
    "yicai.com",
]


@tool
def search_cn_market(query: str) -> list[dict]:
    """Search Chinese automotive market sources.
    Optimized for: 36kr, Gasgoo (盖世汽车), D1EV, MIIT, CNIPA, Sina Finance.
    Query should be in Chinese for best results.
    """
    return _search(query, include_domains=CN_DOMAINS, max_results=settings.max_search_results_per_query)


@tool
def search_cn_policy(query: str) -> list[dict]:
    """Search Chinese government policy sources specifically.
    For MIIT regulations, NDRC announcements, local government NEV policies.
    """
    policy_domains = ["miit.gov.cn", "ndrc.gov.cn", "gov.cn", "mof.gov.cn"]
    return _search(query, include_domains=policy_domains, max_results=5)


@tool
def search_cn_patents(query: str) -> list[dict]:
    """Search for Chinese patent information.
    Placeholder — in production, this would call the CNIPA API directly.
    """
    return _search(f"{query} patent CNIPA site:cnipa.gov.cn OR site:patents.google.com", max_results=5)


# ---------------------------------------------------------------------------
# German market tools
# ---------------------------------------------------------------------------

DE_DOMAINS = [
    "handelsblatt.com",
    "automobilwoche.de",
    "vda.de",
    "kba.de",
    "dpma.de",
    "manager-magazin.de",
    "wiwo.de",
    "automobil-produktion.de",
    "electrive.net",
    "springerprofessional.de",
]


@tool
def search_de_market(query: str) -> list[dict]:
    """Search German automotive market sources.
    Optimized for: Handelsblatt, Automobilwoche, VDA, KBA, DPMA.
    Query should be in German for best results.
    """
    return _search(query, include_domains=DE_DOMAINS, max_results=settings.max_search_results_per_query)


@tool
def search_de_regulations(query: str) -> list[dict]:
    """Search EU and German regulatory sources.
    For EU AI Act, UNECE regulations, German StVZO, emissions standards.
    """
    reg_domains = ["eur-lex.europa.eu", "bmwk.de", "bmdv.bund.de", "unece.org"]
    return _search(query, include_domains=reg_domains, max_results=5)


@tool
def search_de_patents(query: str) -> list[dict]:
    """Search German/European patent databases.
    Placeholder — in production, use DPMA DEPATIS and EPO OPS APIs.
    """
    return _search(f"{query} patent site:dpma.de OR site:worldwide.espacenet.com", max_results=5)


# ---------------------------------------------------------------------------
# Global / English tools
# ---------------------------------------------------------------------------

EN_DOMAINS = [
    "reuters.com",
    "bloomberg.com",
    "ft.com",
    "mckinsey.com",
    "iea.org",
    "oica.net",
    "spglobal.com",
    "just-auto.com",
    "electrive.com",
    "insideevs.com",
]


@tool
def search_en_market(query: str) -> list[dict]:
    """Search global English-language market sources.
    Optimized for: Reuters, Bloomberg, FT, McKinsey, IEA, OICA.
    """
    return _search(query, include_domains=EN_DOMAINS, max_results=settings.max_search_results_per_query)


@tool
def search_academic(query: str) -> list[dict]:
    """Search academic and research sources.
    Placeholder — in production, use Semantic Scholar API.
    """
    academic_domains = ["arxiv.org", "scholar.google.com", "semanticscholar.org", "sciencedirect.com"]
    return _search(query, include_domains=academic_domains, max_results=5)


@tool
def search_patents_global(query: str) -> list[dict]:
    """Search global patent databases (USPTO, EPO).
    Placeholder — in production, use EPO OPS and USPTO APIs.
    """
    return _search(f"{query} patent site:patents.google.com OR site:worldwide.espacenet.com", max_results=5)


# ---------------------------------------------------------------------------
# Tool registry
# ---------------------------------------------------------------------------

CN_TOOLS = [search_cn_market, search_cn_policy, search_cn_patents]
DE_TOOLS = [search_de_market, search_de_regulations, search_de_patents]
EN_TOOLS = [search_en_market, search_academic, search_patents_global]

ALL_TOOLS = CN_TOOLS + DE_TOOLS + EN_TOOLS

TOOLS_BY_REGION = {
    "cn": CN_TOOLS,
    "de": DE_TOOLS,
    "en": EN_TOOLS,
}
