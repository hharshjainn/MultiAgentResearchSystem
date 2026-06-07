"""
Retrieval Agent - fetches web pages, cleans content, chunks documents,
generates embeddings, and stores in ChromaDB
"""
import logging
import re
import uuid
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import settings
from app.graph.state import ResearchState, RetrievedDocument
from app.db.redis_client import get_cache
from app.db.vector_store import get_vector_store

logger = logging.getLogger(__name__)

# Headers to mimic a real browser
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0; +https://research-system.local)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def clean_html(html: str, url: str = "") -> str:
    """Extract clean text from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove noise elements
    for tag in soup(["script", "style", "nav", "footer", "header", "aside",
                     "iframe", "noscript", "form", "button", "input"]):
        tag.decompose()

    # Try to find main content
    main_content = (
        soup.find("article") or
        soup.find("main") or
        soup.find(id=re.compile(r"content|main|article", re.I)) or
        soup.find(class_=re.compile(r"content|main|article|post", re.I)) or
        soup.find("body")
    )

    if main_content:
        text = main_content.get_text(separator="\n", strip=True)
    else:
        text = soup.get_text(separator="\n", strip=True)

    # Clean up whitespace
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    text = "\n".join(lines)

    # Remove very short lines (likely navigation items)
    lines = [l for l in text.split("\n") if len(l) > 20]
    return "\n".join(lines)[:50000]  # Cap at 50k chars


def chunk_text(
    text: str,
    chunk_size: int = settings.MAX_CHUNK_SIZE,
    overlap: int = settings.CHUNK_OVERLAP,
) -> List[str]:
    """Split text into overlapping chunks."""
    if not text:
        return []

    # Split on paragraph boundaries first
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        if len(current_chunk) + len(para) <= chunk_size:
            current_chunk += ("\n\n" if current_chunk else "") + para
        else:
            if current_chunk:
                chunks.append(current_chunk)
                # Overlap: keep last portion
                words = current_chunk.split()[-overlap // 5:]
                current_chunk = " ".join(words) + "\n\n" + para
            else:
                # Paragraph too long, split by sentences
                sentences = re.split(r"(?<=[.!?])\s+", para)
                for sent in sentences:
                    if len(current_chunk) + len(sent) <= chunk_size:
                        current_chunk += (" " if current_chunk else "") + sent
                    else:
                        if current_chunk:
                            chunks.append(current_chunk)
                        current_chunk = sent

    if current_chunk:
        chunks.append(current_chunk)

    return [c for c in chunks if len(c) > 50]  # Filter very short chunks


async def fetch_url(url: str, timeout: int = 20) -> Optional[str]:
    """Fetch a URL and return cleaned text content."""
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            headers=HEADERS,
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "")
                if "text/html" in content_type or "text/plain" in content_type:
                    return clean_html(response.text, url)
    except Exception as e:
        logger.debug(f"Failed to fetch {url}: {e}")
    return None


async def retrieval_agent(state: ResearchState) -> Dict[str, Any]:
    """Fetch, clean, chunk and embed all search results."""
    logger.info("[Retrieval] Starting document retrieval")
    cache = await get_cache()
    vector_store = get_vector_store()

    search_results = state.get("search_results", [])
    if not search_results:
        return {
            "errors": ["No search results to retrieve"],
            "agent_statuses": {**state.get("agent_statuses", {}), "retrieval": "failed"},
            "current_agent": "retrieval",
        }

    # Limit sources based on depth
    depth_limits = {"quick": 4, "standard": 8, "deep": 12}
    limit = depth_limits.get(state.get("depth", "standard"), 8)
    sources_to_fetch = search_results[:limit]

    retrieved_docs: List[RetrievedDocument] = []
    all_chunk_ids: List[str] = []

    await cache.update_progress(state["research_id"], "retrieval", "running",
                                f"Fetching {len(sources_to_fetch)} pages...", 35)

    for i, result in enumerate(sources_to_fetch):
        url = result["url"]
        cache_key = f"doc:{url[:200]}"

        cached_doc = await cache.get(cache_key)
        if cached_doc:
            logger.info(f"[Retrieval] Cache hit: {url[:60]}")
            doc = RetrievedDocument(**cached_doc)
            retrieved_docs.append(doc)
            all_chunk_ids.extend(doc.get("chunk_ids", []))
            continue

        content = await fetch_url(url)
        if not content:
            logger.warning(f"[Retrieval] Could not fetch: {url[:60]}")
            # Use snippet as fallback
            content = result.get("snippet", "")

        if content:
            chunks = chunk_text(content)
            if not chunks:
                chunks = [content[:500]]

            # Generate unique IDs for chunks
            chunk_ids = [f"{state['research_id']}_{uuid.uuid4().hex[:8]}" for _ in chunks]

            # Prepare metadata for each chunk
            chunk_metadatas = [
                {
                    "url": url,
                    "title": result["title"],
                    "source": result["source"],
                    "chunk_index": j,
                }
                for j in range(len(chunks))
            ]

            # Store in ChromaDB
            try:
                stored_ids = vector_store.add_documents(
                    research_id=state["research_id"],
                    documents=chunks,
                    metadatas=chunk_metadatas,
                    ids=chunk_ids,
                )
                all_chunk_ids.extend(stored_ids)
            except Exception as e:
                logger.warning(f"[Retrieval] ChromaDB storage failed: {e}")

            doc = RetrievedDocument(
                url=url,
                title=result["title"],
                content=content[:5000],  # Store summary in state
                chunks=chunks[:3],  # Keep only first 3 chunks in state (rest in vector DB)
                chunk_ids=chunk_ids,
                metadata={
                    "source": result["source"],
                    "relevance_score": result["relevance_score"],
                    "snippet": result.get("snippet", ""),
                },
            )
            retrieved_docs.append(doc)

            # Cache the doc
            await cache.set(cache_key, dict(doc), ttl=3600)

        progress = 35 + int((i + 1) / len(sources_to_fetch) * 20)
        await cache.update_progress(
            state["research_id"], "retrieval", "running",
            f"Retrieved {i+1}/{len(sources_to_fetch)} pages", progress
        )

    await cache.update_progress(
        state["research_id"], "retrieval", "completed",
        f"Retrieved {len(retrieved_docs)} documents, {len(all_chunk_ids)} chunks", 55
    )

    logger.info(f"[Retrieval] Complete: {len(retrieved_docs)} docs, {len(all_chunk_ids)} chunks")
    return {
        "retrieved_documents": retrieved_docs,
        "vector_doc_ids": all_chunk_ids,
        "current_agent": "retrieval",
        "agent_statuses": {**state.get("agent_statuses", {}), "retrieval": "completed"},
        "progress": 55,
        "status_message": f"Retrieved {len(retrieved_docs)} documents",
    }
