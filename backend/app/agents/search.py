"""
Search Agent - web search using Tavily, DuckDuckGo, or Serper
"""
import hashlib
import logging
from typing import Dict, Any, List, Optional

import httpx

from app.core.config import settings
from app.graph.state import ResearchState, SearchResult
from app.db.redis_client import get_cache

logger = logging.getLogger(__name__)


async def _search_tavily(query: str, max_results: int = 5) -> List[SearchResult]:
    """Search using Tavily API."""
    if not settings.TAVILY_API_KEY:
        raise ValueError("Tavily API key not configured")

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": settings.TAVILY_API_KEY,
                "query": query,
                "search_depth": "basic",
                "max_results": max_results,
                "include_answer": False,
            },
        )
        response.raise_for_status()
        data = response.json()

        results = []
        for r in data.get("results", []):
            results.append(SearchResult(
                title=r.get("title", ""),
                url=r.get("url", ""),
                source=r.get("url", "").split("/")[2] if "/" in r.get("url", "") else "",
                snippet=r.get("content", "")[:300],
                relevance_score=r.get("score", 0.5),
            ))
        return results


async def _search_duckduckgo(query: str, max_results: int = 5) -> List[SearchResult]:
    """Search using DuckDuckGo (free, no API key required)."""
    try:
        from duckduckgo_search import DDGS
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(SearchResult(
                    title=r.get("title", ""),
                    url=r.get("href", ""),
                    source=r.get("href", "").split("/")[2] if r.get("href") else "",
                    snippet=r.get("body", "")[:300],
                    relevance_score=0.5,
                ))
        return results
    except Exception as e:
        logger.warning(f"DuckDuckGo search failed: {e}")
        return []


async def _search_serper(query: str, max_results: int = 5) -> List[SearchResult]:
    """Search using Serper API."""
    if not settings.SERPER_API_KEY:
        raise ValueError("Serper API key not configured")

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": settings.SERPER_API_KEY, "Content-Type": "application/json"},
            json={"q": query, "num": max_results},
        )
        response.raise_for_status()
        data = response.json()

        results = []
        for r in data.get("organic", []):
            results.append(SearchResult(
                title=r.get("title", ""),
                url=r.get("link", ""),
                source=r.get("displayLink", ""),
                snippet=r.get("snippet", "")[:300],
                relevance_score=1.0 - (r.get("position", 10) / 10),
            ))
        return results


async def perform_search(query: str, max_results: int = 5) -> List[SearchResult]:
    """Perform search with fallback chain."""
    # Try Tavily first
    if settings.TAVILY_API_KEY:
        try:
            return await _search_tavily(query, max_results)
        except Exception as e:
            logger.warning(f"Tavily failed: {e}")

    # Try Serper
    if settings.SERPER_API_KEY:
        try:
            return await _search_serper(query, max_results)
        except Exception as e:
            logger.warning(f"Serper failed: {e}")

    # DuckDuckGo free fallback
    if settings.USE_DUCKDUCKGO:
        results = await _search_duckduckgo(query, max_results)
        if results:
            return results

    logger.error(f"All search providers failed for query: {query}")
    return []


async def search_agent(state: ResearchState) -> Dict[str, Any]:
    """Execute web searches based on the research plan."""
    logger.info("[Search] Starting web searches")
    cache = await get_cache()

    plan = state.get("plan")
    if not plan:
        return {
            "errors": ["No plan available for search"],
            "agent_statuses": {**state.get("agent_statuses", {}), "search": "failed"},
            "current_agent": "search",
        }

    queries = plan.get("search_queries", [state["topic"]])
    depth_config = {"quick": 3, "standard": 4, "deep": 6}
    max_results = depth_config.get(state.get("depth", "standard"), 4)

    all_results: List[SearchResult] = []
    used_queries: List[str] = []

    await cache.update_progress(state["research_id"], "search", "running",
                                f"Searching {len(queries)} queries...", 15)

    for i, query in enumerate(queries):
        # Check cache
        query_hash = hashlib.md5(query.encode()).hexdigest()
        cached_results = await cache.get_search_cache(query_hash)

        if cached_results:
            logger.info(f"[Search] Cache hit for: {query}")
            all_results.extend([SearchResult(**r) for r in cached_results])
        else:
            try:
                results = await perform_search(query, max_results)
                all_results.extend(results)
                # Cache results
                await cache.set_search_cache(query_hash, [dict(r) for r in results])
                logger.info(f"[Search] Query '{query[:50]}': {len(results)} results")
            except Exception as e:
                logger.error(f"[Search] Query failed '{query}': {e}")

        used_queries.append(query)
        progress = 15 + int((i + 1) / len(queries) * 15)
        await cache.update_progress(
            state["research_id"], "search", "running",
            f"Completed {i+1}/{len(queries)} searches", progress
        )

    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for r in all_results:
        if r["url"] not in seen_urls and r["url"]:
            seen_urls.add(r["url"])
            unique_results.append(r)

    # Sort by relevance
    unique_results.sort(key=lambda x: x["relevance_score"], reverse=True)

    await cache.update_progress(
        state["research_id"], "search", "completed",
        f"Found {len(unique_results)} unique sources", 30
    )

    logger.info(f"[Search] Complete: {len(unique_results)} unique results")
    return {
        "search_results": unique_results,
        "search_queries_used": used_queries,
        "current_agent": "search",
        "agent_statuses": {**state.get("agent_statuses", {}), "search": "completed"},
        "progress": 30,
        "status_message": f"Found {len(unique_results)} sources",
    }
