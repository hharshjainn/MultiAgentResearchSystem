"""
Citation Agent - generates properly formatted citations in APA, MLA, and IEEE
"""
import logging
import re
from datetime import datetime
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

from app.graph.state import ResearchState, FormattedCitation
from app.db.redis_client import get_cache

logger = logging.getLogger(__name__)


def _extract_domain(url: str) -> str:
    try:
        parsed = urlparse(url)
        return parsed.netloc.replace("www.", "")
    except Exception:
        return url[:50]


def _format_date_apa(date_str: Optional[str]) -> str:
    if not date_str:
        return "n.d."
    return date_str


def _format_author(author: Optional[str]) -> Dict[str, str]:
    """Parse author into components."""
    if not author or author.strip() == "":
        return {"full": "", "last_first": "", "last": "", "initials": ""}

    parts = author.strip().split()
    if len(parts) == 1:
        return {"full": author, "last_first": author, "last": author, "initials": author[0]}

    last = parts[-1]
    first_parts = parts[:-1]
    initials = ". ".join(p[0].upper() for p in first_parts) + "."
    first_full = " ".join(first_parts)

    return {
        "full": author,
        "last_first": f"{last}, {first_full}",
        "last": last,
        "initials": f"{last}, {initials}",
    }


def format_apa(title: str, url: str, author: Optional[str] = None,
               date: Optional[str] = None, publisher: Optional[str] = None) -> str:
    """Generate APA 7th edition citation."""
    domain = _extract_domain(url)
    author_info = _format_author(author)
    year = _format_date_apa(date)

    if author_info["last_first"]:
        citation = f"{author_info['initials']} ({year}). {title}. {publisher or domain}. {url}"
    else:
        citation = f"{title}. ({year}). {publisher or domain}. {url}"

    return citation


def format_mla(title: str, url: str, author: Optional[str] = None,
               date: Optional[str] = None, publisher: Optional[str] = None) -> str:
    """Generate MLA 9th edition citation."""
    domain = _extract_domain(url)
    author_info = _format_author(author)
    access_date = datetime.now().strftime("%d %b. %Y")

    if author_info["last_first"]:
        citation = f'{author_info["last_first"]}. "{title}." {publisher or domain}, {date or "n.d."}, {url}. Accessed {access_date}.'
    else:
        citation = f'"{title}." {publisher or domain}, {date or "n.d."}, {url}. Accessed {access_date}.'

    return citation


def format_ieee(title: str, url: str, author: Optional[str] = None,
                date: Optional[str] = None, publisher: Optional[str] = None,
                index: int = 1) -> str:
    """Generate IEEE citation."""
    domain = _extract_domain(url)
    author_info = _format_author(author)
    year = date.split("-")[0] if date and "-" in date else (date or "n.d.")
    access_date = datetime.now().strftime("%b. %d, %Y")

    if author_info["initials"]:
        citation = f'[{index}] {author_info["initials"]}, "{title}," {publisher or domain}, {year}. [Online]. Available: {url}. [Accessed: {access_date}].'
    else:
        citation = f'[{index}] "{title}," {publisher or domain}, {year}. [Online]. Available: {url}. [Accessed: {access_date}].'

    return citation


async def citation_agent(state: ResearchState) -> Dict[str, Any]:
    """Generate citations for all sources in preferred and alternative formats."""
    logger.info("[Citation] Generating citations")
    cache = await get_cache()

    search_results = state.get("search_results", [])
    retrieved_docs = state.get("retrieved_documents", [])

    if not search_results and not retrieved_docs:
        return {
            "citations": [],
            "agent_statuses": {**state.get("agent_statuses", {}), "citation": "completed"},
            "current_agent": "citation",
            "progress": 80,
        }

    await cache.update_progress(state["research_id"], "citation", "running",
                                "Generating citations...", 74)

    # Collect unique sources
    sources_map = {}
    for result in search_results:
        if result["url"] and result["url"] not in sources_map:
            sources_map[result["url"]] = {
                "title": result["title"],
                "url": result["url"],
                "author": None,
                "date": None,
                "publisher": result.get("source", ""),
            }

    citations: List[FormattedCitation] = []
    preferred_style = state.get("citation_style", "apa")

    for i, (url, source_info) in enumerate(sources_map.items()):
        title = source_info["title"] or "Untitled"
        author = source_info.get("author")
        date = source_info.get("date")
        publisher = source_info.get("publisher", "")

        apa = format_apa(title, url, author, date, publisher)
        mla = format_mla(title, url, author, date, publisher)
        ieee = format_ieee(title, url, author, date, publisher, index=i + 1)

        citation = FormattedCitation(
            source_url=url,
            title=title,
            apa=apa,
            mla=mla,
            ieee=ieee,
        )
        citations.append(citation)

    await cache.update_progress(
        state["research_id"], "citation", "completed",
        f"Generated {len(citations)} citations ({preferred_style.upper()})", 80
    )

    logger.info(f"[Citation] Generated {len(citations)} citations")
    return {
        "citations": citations,
        "current_agent": "citation",
        "agent_statuses": {**state.get("agent_statuses", {}), "citation": "completed"},
        "progress": 80,
        "status_message": f"Generated {len(citations)} citations",
    }
