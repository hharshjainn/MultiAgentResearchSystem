"""
LangGraph Research Workflow
Orchestrates all agents in a directed graph with conditional routing,
retry logic, state persistence, and checkpointing.
"""
import logging
from typing import Dict, Any, Literal

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

from app.graph.state import ResearchState
from app.agents.planner import planner_agent
from app.agents.search import search_agent
from app.agents.retrieval import retrieval_agent
from app.agents.research_analyst import research_agent
from app.agents.verification import verification_agent
from app.agents.citation import citation_agent
from app.agents.report_synthesis import report_synthesis_agent

logger = logging.getLogger(__name__)

# In-memory checkpointer (replace with Redis-backed for production persistence)
checkpointer = MemorySaver()

MAX_RETRIES = 3


def should_retry_or_fail(state: ResearchState) -> Literal["retry", "continue", "fail"]:
    """Determine if we should retry the current agent or proceed."""
    errors = state.get("errors", [])
    retry_count = state.get("retry_count", 0)

    if not errors:
        return "continue"

    if retry_count < MAX_RETRIES:
        return "retry"

    return "fail"


def has_search_results(state: ResearchState) -> Literal["has_results", "no_results"]:
    """Check if search produced results."""
    results = state.get("search_results", [])
    return "has_results" if results else "no_results"


def has_documents(state: ResearchState) -> Literal["has_docs", "no_docs"]:
    """Check if retrieval got documents."""
    docs = state.get("retrieved_documents", [])
    return "has_docs" if docs else "no_docs"


def is_completed(state: ResearchState) -> Literal["done", "not_done"]:
    return "done" if state.get("completed") else "not_done"


async def handle_retry(state: ResearchState) -> Dict[str, Any]:
    """Increment retry counter."""
    return {
        "retry_count": state.get("retry_count", 0) + 1,
        "errors": [],  # Clear errors for retry
    }


async def handle_terminal_error(state: ResearchState) -> Dict[str, Any]:
    """Handle unrecoverable errors."""
    from app.db.redis_client import get_cache
    cache = await get_cache()
    await cache.update_progress(
        state["research_id"], "system", "failed",
        f"Research failed after {state.get('retry_count', 0)} retries", state.get("progress", 0)
    )
    return {
        "completed": True,
        "status_message": "Research failed - see error log",
    }


async def finalize_research(state: ResearchState) -> Dict[str, Any]:
    """Final cleanup and progress update."""
    from app.db.redis_client import get_cache
    cache = await get_cache()
    await cache.update_progress(
        state["research_id"], "system", "completed",
        "Research complete!", 100
    )
    return {
        "progress": 100,
        "status_message": "Research completed successfully",
        "current_agent": "completed",
    }


def build_research_graph() -> StateGraph:
    """Build and compile the research workflow graph."""
    graph = StateGraph(ResearchState)

    # Add all agent nodes
    graph.add_node("planner", planner_agent)
    graph.add_node("search", search_agent)
    graph.add_node("retrieval", retrieval_agent)
    graph.add_node("research", research_agent)
    graph.add_node("verification", verification_agent)
    graph.add_node("citation", citation_agent)
    graph.add_node("report", report_synthesis_agent)
    graph.add_node("finalize", finalize_research)
    graph.add_node("retry_handler", handle_retry)
    graph.add_node("error_handler", handle_terminal_error)

    # Main flow: START → planner → search → retrieval → research → verification → citation → report → finalize → END
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "search")

    # After search: check if we have results
    graph.add_conditional_edges(
        "search",
        has_search_results,
        {
            "has_results": "retrieval",
            "no_results": "error_handler",
        }
    )

    # After retrieval: check if we got documents
    graph.add_conditional_edges(
        "retrieval",
        has_documents,
        {
            "has_docs": "research",
            "no_docs": "research",  # Continue even with no docs (uses snippets)
        }
    )

    graph.add_edge("research", "verification")
    graph.add_edge("verification", "citation")
    graph.add_edge("citation", "report")

    # After report: check completion
    graph.add_conditional_edges(
        "report",
        is_completed,
        {
            "done": "finalize",
            "not_done": "error_handler",
        }
    )

    graph.add_edge("finalize", END)
    graph.add_edge("error_handler", END)
    graph.add_edge("retry_handler", "search")

    return graph


# Compile the graph with checkpointing
_compiled_graph = None


def get_research_graph():
    global _compiled_graph
    if _compiled_graph is None:
        graph = build_research_graph()
        _compiled_graph = graph.compile(checkpointer=checkpointer)
    return _compiled_graph


async def run_research_workflow(
    research_id: str,
    topic: str,
    depth: str = "standard",
    citation_style: str = "apa",
    user_id: str = "",
) -> ResearchState:
    """Execute the complete research workflow."""
    logger.info(f"Starting research workflow for: {topic}")

    initial_state = ResearchState(
        research_id=research_id,
        topic=topic,
        depth=depth,
        citation_style=citation_style,
        user_id=user_id,
        plan=None,
        search_results=[],
        search_queries_used=[],
        retrieved_documents=[],
        vector_doc_ids=[],
        findings=[],
        key_statistics=[],
        verified_findings=[],
        overall_confidence=0.0,
        citations=[],
        final_report=None,
        executive_summary=None,
        current_agent="starting",
        agent_statuses={},
        errors=[],
        retry_count=0,
        completed=False,
        progress=0,
        status_message="Initializing research...",
    )

    graph = get_research_graph()
    config = {"configurable": {"thread_id": research_id}}

    final_state = await graph.ainvoke(initial_state, config=config)
    logger.info(f"Research workflow complete for: {topic}")
    return final_state
