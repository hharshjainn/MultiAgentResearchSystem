"""
Research Agent - analyzes retrieved documents to extract structured findings
"""
import logging
from typing import Dict, Any, List

from app.graph.state import ResearchState, ResearchFinding
from app.agents.llm_client import get_llm_client
from app.db.redis_client import get_cache
from app.db.vector_store import get_vector_store

logger = logging.getLogger(__name__)

RESEARCH_SYSTEM = """You are an expert research analyst. Extract structured findings from documents.
Focus on facts, statistics, concrete claims, and key conclusions. Be precise and evidence-based."""


async def research_agent(state: ResearchState) -> Dict[str, Any]:
    """Analyze retrieved documents and extract structured research findings."""
    logger.info("[Research] Starting analysis")
    cache = await get_cache()
    llm = get_llm_client()
    vector_store = get_vector_store()

    topic = state["topic"]
    plan = state.get("plan", {})
    retrieved_docs = state.get("retrieved_documents", [])

    if not retrieved_docs:
        return {
            "errors": ["No documents to analyze"],
            "agent_statuses": {**state.get("agent_statuses", {}), "research": "failed"},
            "current_agent": "research",
        }

    await cache.update_progress(state["research_id"], "research", "running",
                                "Analyzing documents...", 58)

    all_findings: List[ResearchFinding] = []
    all_statistics: List[str] = []

    # Query vector store for most relevant chunks
    focus_areas = plan.get("focus_areas", [topic])

    for area in focus_areas[:5]:  # Process up to 5 focus areas
        try:
            relevant_chunks = vector_store.query_similar(
                query=area,
                research_id=state["research_id"],
                n_results=6,
            )

            if not relevant_chunks:
                continue

            # Combine chunks into context
            context_parts = []
            source_urls = []
            for chunk in relevant_chunks:
                context_parts.append(chunk["content"])
                url = chunk["metadata"].get("url", "")
                if url and url not in source_urls:
                    source_urls.append(url)

            context = "\n\n---\n\n".join(context_parts[:4])  # Use top 4 chunks

            response = await llm.chat_json(
                messages=[{
                    "role": "user",
                    "content": f"""Analyze these research documents about "{topic}" focusing on "{area}".

DOCUMENTS:
{context[:6000]}

Extract findings in this JSON format:
{{
  "findings": [
    {{
      "claim": "specific factual claim or finding",
      "evidence": "direct supporting evidence from text",
      "confidence": 0.8,
      "category": "fact|statistic|opinion|conclusion"
    }}
  ],
  "key_statistics": ["stat 1", "stat 2"],
  "summary": "2-3 sentence summary of this area"
}}

Extract 3-7 findings. Be specific and fact-based."""
                }],
                system=RESEARCH_SYSTEM,
            )

            for finding_data in response.get("findings", []):
                finding = ResearchFinding(
                    claim=finding_data.get("claim", ""),
                    evidence=finding_data.get("evidence", ""),
                    source_urls=source_urls[:3],
                    confidence=float(finding_data.get("confidence", 0.5)),
                    category=finding_data.get("category", "fact"),
                )
                if finding["claim"]:
                    all_findings.append(finding)

            all_statistics.extend(response.get("key_statistics", []))

        except Exception as e:
            logger.error(f"[Research] Analysis failed for area '{area}': {e}")

    # Also analyze document snippets directly
    if retrieved_docs and len(all_findings) < 5:
        try:
            snippets = []
            for doc in retrieved_docs[:4]:
                snippet = f"Source: {doc['title']}\n{doc['content'][:1500]}"
                snippets.append(snippet)

            context = "\n\n---\n\n".join(snippets)
            response = await llm.chat_json(
                messages=[{
                    "role": "user",
                    "content": f"""Extract key findings about "{topic}" from these sources:

{context[:5000]}

Return JSON:
{{
  "findings": [
    {{
      "claim": "specific claim",
      "evidence": "supporting text",
      "confidence": 0.7,
      "category": "fact|statistic|opinion|conclusion"
    }}
  ],
  "key_statistics": ["statistic 1", "statistic 2"]
}}"""
                }],
                system=RESEARCH_SYSTEM,
            )

            for finding_data in response.get("findings", []):
                if finding_data.get("claim"):
                    all_findings.append(ResearchFinding(
                        claim=finding_data["claim"],
                        evidence=finding_data.get("evidence", ""),
                        source_urls=[d["url"] for d in retrieved_docs[:2]],
                        confidence=float(finding_data.get("confidence", 0.5)),
                        category=finding_data.get("category", "fact"),
                    ))
            all_statistics.extend(response.get("key_statistics", []))

        except Exception as e:
            logger.error(f"[Research] Fallback analysis failed: {e}")

    # Deduplicate findings
    seen_claims = set()
    unique_findings = []
    for f in all_findings:
        claim_key = f["claim"][:100].lower()
        if claim_key not in seen_claims:
            seen_claims.add(claim_key)
            unique_findings.append(f)

    # Deduplicate statistics
    unique_stats = list(dict.fromkeys(all_statistics))[:15]

    await cache.update_progress(
        state["research_id"], "research", "completed",
        f"Extracted {len(unique_findings)} findings", 65
    )

    logger.info(f"[Research] Complete: {len(unique_findings)} findings, {len(unique_stats)} stats")
    return {
        "findings": unique_findings,
        "key_statistics": unique_stats,
        "current_agent": "research",
        "agent_statuses": {**state.get("agent_statuses", {}), "research": "completed"},
        "progress": 65,
        "status_message": f"Extracted {len(unique_findings)} research findings",
    }
