"""
Verification Agent - cross-verifies findings, detects contradictions,
assigns confidence scores
"""
import logging
from typing import Dict, Any, List

from app.graph.state import ResearchState, VerifiedFinding
from app.agents.llm_client import get_llm_client
from app.db.redis_client import get_cache

logger = logging.getLogger(__name__)

VERIFICATION_SYSTEM = """You are a fact-checking expert. Analyze research findings for accuracy,
consistency, and potential contradictions. Assign confidence scores based on evidence quality
and source agreement. Be critical and objective."""


def _calculate_source_credibility(url: str) -> float:
    """Estimate source credibility based on domain."""
    high_credibility = [
        ".gov", ".edu", "wikipedia.org", "nature.com", "science.org",
        "reuters.com", "apnews.com", "bbc.com", "arxiv.org", "pubmed.ncbi",
        "who.int", "un.org", "nytimes.com", "wsj.com", "economist.com",
    ]
    medium_credibility = [
        ".org", "techcrunch.com", "wired.com", "theguardian.com",
        "forbes.com", "bloomberg.com", "cnbc.com",
    ]

    url_lower = url.lower()
    for domain in high_credibility:
        if domain in url_lower:
            return 0.9
    for domain in medium_credibility:
        if domain in url_lower:
            return 0.7
    return 0.5


async def verification_agent(state: ResearchState) -> Dict[str, Any]:
    """Verify findings, detect contradictions, assign confidence scores."""
    logger.info("[Verification] Starting cross-verification")
    cache = await get_cache()
    llm = get_llm_client()

    findings = state.get("findings", [])
    if not findings:
        return {
            "verified_findings": [],
            "overall_confidence": 0.0,
            "agent_statuses": {**state.get("agent_statuses", {}), "verification": "completed"},
            "current_agent": "verification",
            "progress": 72,
        }

    await cache.update_progress(state["research_id"], "verification", "running",
                                f"Verifying {len(findings)} findings...", 67)

    # Group findings by similarity for comparison
    findings_text = "\n".join([
        f"{i+1}. [{f['category'].upper()}] {f['claim']} (confidence: {f['confidence']:.1f})"
        for i, f in enumerate(findings[:20])
    ])

    try:
        response = await llm.chat_json(
            messages=[{
                "role": "user",
                "content": f"""Analyze these research findings about "{state['topic']}" for consistency:

FINDINGS:
{findings_text}

Identify:
1. Which findings are well-supported and consistent
2. Which findings contradict each other  
3. Overall confidence in the research

Return JSON:
{{
  "verified": [
    {{
      "finding_index": 1,
      "confidence_score": 0.85,
      "verdict": "verified|disputed|unverified",
      "notes": "brief explanation"
    }}
  ],
  "contradictions": [
    {{
      "finding_a": 1,
      "finding_b": 3,
      "description": "how they conflict"
    }}
  ],
  "overall_confidence": 0.75,
  "summary": "brief verification summary"
}}"""
            }],
            system=VERIFICATION_SYSTEM,
        )

        verification_map = {
            v["finding_index"] - 1: v
            for v in response.get("verified", [])
        }
        contradictions = response.get("contradictions", [])
        overall_confidence = float(response.get("overall_confidence", 0.6))

    except Exception as e:
        logger.error(f"[Verification] LLM error: {e}")
        verification_map = {}
        contradictions = []
        overall_confidence = 0.6

    # Build verified findings
    verified_findings: List[VerifiedFinding] = []
    for i, finding in enumerate(findings):
        verification = verification_map.get(i, {})

        # Calculate source credibility
        source_credibility = sum(
            _calculate_source_credibility(url)
            for url in finding.get("source_urls", [])
        )
        if finding.get("source_urls"):
            source_credibility /= len(finding["source_urls"])
        else:
            source_credibility = 0.4

        # Combined confidence
        base_confidence = finding.get("confidence", 0.5)
        verified_confidence = float(verification.get("confidence_score", base_confidence))
        final_confidence = (verified_confidence * 0.6) + (source_credibility * 0.4)

        verdict = verification.get("verdict", "unverified")

        # Find conflicting sources
        conflicting = []
        for contradiction in contradictions:
            fa, fb = contradiction.get("finding_a", 0) - 1, contradiction.get("finding_b", 0) - 1
            if fa == i:
                other = findings[fb] if 0 <= fb < len(findings) else None
                if other:
                    conflicting.extend(other.get("source_urls", []))
            elif fb == i:
                other = findings[fa] if 0 <= fa < len(findings) else None
                if other:
                    conflicting.extend(other.get("source_urls", []))

        verified_finding = VerifiedFinding(
            claim=finding["claim"],
            confidence_score=round(final_confidence, 3),
            supporting_sources=finding.get("source_urls", []),
            conflicting_sources=list(set(conflicting)),
            verdict=verdict,
        )
        verified_findings.append(verified_finding)

    # Sort by confidence
    verified_findings.sort(key=lambda x: x["confidence_score"], reverse=True)

    await cache.update_progress(
        state["research_id"], "verification", "completed",
        f"Verified {len(verified_findings)} findings (confidence: {overall_confidence:.0%})", 72
    )

    logger.info(f"[Verification] Complete: overall confidence {overall_confidence:.2f}")
    return {
        "verified_findings": verified_findings,
        "overall_confidence": overall_confidence,
        "current_agent": "verification",
        "agent_statuses": {**state.get("agent_statuses", {}), "verification": "completed"},
        "progress": 72,
        "status_message": f"Verified findings - {overall_confidence:.0%} confidence",
    }
