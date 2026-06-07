"""
Planner Agent - analyzes research topic and creates an execution plan
"""
import logging
from typing import Dict, Any

from app.graph.state import ResearchState, ResearchPlan
from app.agents.llm_client import get_llm_client
from app.db.redis_client import get_cache

logger = logging.getLogger(__name__)

DEPTH_CONFIG = {
    "quick": {"queries": 3, "sources": 5, "detail": "concise"},
    "standard": {"queries": 5, "sources": 10, "detail": "thorough"},
    "deep": {"queries": 8, "sources": 15, "detail": "comprehensive and exhaustive"},
}

PLANNER_SYSTEM = """You are a research planning expert. Your job is to analyze a research topic
and create a structured research plan. Break the topic into logical subtasks and generate
effective search queries that will yield comprehensive, diverse information."""


async def planner_agent(state: ResearchState) -> Dict[str, Any]:
    """Break the research topic into a structured execution plan."""
    logger.info(f"[Planner] Starting for topic: {state['topic']}")
    cache = await get_cache()
    llm = get_llm_client()

    config = DEPTH_CONFIG.get(state.get("depth", "standard"), DEPTH_CONFIG["standard"])

    # Check cache
    cache_key = f"plan:{state['research_id']}"
    cached = await cache.get(cache_key)
    if cached:
        logger.info("[Planner] Using cached plan")
        return {
            "plan": cached,
            "current_agent": "planner",
            "agent_statuses": {**state.get("agent_statuses", {}), "planner": "completed"},
            "progress": 10,
            "status_message": "Research plan created (cached)",
        }

    try:
        await cache.update_progress(state["research_id"], "planner", "running", "Analyzing topic...", 5)

        response = await llm.chat_json(
            messages=[{
                "role": "user",
                "content": f"""Create a research plan for: "{state['topic']}"

Depth: {state['depth']} ({config['detail']} coverage)
Generate exactly {config['queries']} search queries.

Return JSON:
{{
  "goals": ["goal 1", "goal 2", "goal 3"],
  "tasks": ["task 1", "task 2", ...],
  "search_queries": ["query 1", "query 2", ...],
  "focus_areas": ["area 1", "area 2", "area 3"]
}}"""
            }],
            system=PLANNER_SYSTEM,
        )

        plan: ResearchPlan = {
            "goals": response.get("goals", [f"Research {state['topic']}"]),
            "tasks": response.get("tasks", []),
            "search_queries": response.get("search_queries", [state["topic"]]),
            "focus_areas": response.get("focus_areas", []),
        }

        await cache.set(cache_key, plan, ttl=3600)
        await cache.update_progress(state["research_id"], "planner", "completed", "Research plan ready", 10)

        logger.info(f"[Planner] Created plan with {len(plan['search_queries'])} queries")
        return {
            "plan": plan,
            "current_agent": "planner",
            "agent_statuses": {**state.get("agent_statuses", {}), "planner": "completed"},
            "progress": 10,
            "status_message": f"Plan created: {len(plan['search_queries'])} search queries",
        }

    except Exception as e:
        logger.error(f"[Planner] Error: {e}")
        # Fallback plan
        fallback_plan: ResearchPlan = {
            "goals": [f"Research {state['topic']}"],
            "tasks": ["Search for information", "Analyze sources", "Generate report"],
            "search_queries": [state["topic"], f"{state['topic']} overview", f"{state['topic']} recent"],
            "focus_areas": [state["topic"]],
        }
        await cache.update_progress(state["research_id"], "planner", "completed", "Basic plan created", 10)
        return {
            "plan": fallback_plan,
            "current_agent": "planner",
            "agent_statuses": {**state.get("agent_statuses", {}), "planner": "completed"},
            "errors": [f"Planner LLM error: {str(e)}"],
            "progress": 10,
            "status_message": "Fallback plan created",
        }
