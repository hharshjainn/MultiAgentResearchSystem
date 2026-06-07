"""
Unit tests for research agents
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from app.graph.state import ResearchState


def make_state(**kwargs) -> ResearchState:
    defaults = ResearchState(
        research_id="test-123",
        topic="artificial intelligence",
        depth="standard",
        citation_style="apa",
        user_id="user-1",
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
        current_agent="",
        agent_statuses={},
        errors=[],
        retry_count=0,
        completed=False,
        progress=0,
        status_message="",
    )
    defaults.update(kwargs)
    return defaults


class TestPlannerAgent:
    @pytest.mark.asyncio
    async def test_planner_returns_plan(self):
        state = make_state()
        mock_cache = AsyncMock()
        mock_cache.get.return_value = None
        mock_cache.set = AsyncMock()
        mock_cache.update_progress = AsyncMock()

        mock_llm = AsyncMock()
        mock_llm.chat_json.return_value = {
            "goals": ["Understand AI"],
            "tasks": ["Search AI basics", "Analyze sources"],
            "search_queries": ["what is artificial intelligence", "AI applications"],
            "focus_areas": ["machine learning", "deep learning"],
        }

        with patch("app.agents.planner.get_cache", return_value=mock_cache), \
             patch("app.agents.planner.get_llm_client", return_value=mock_llm):
            from app.agents.planner import planner_agent
            result = await planner_agent(state)

        assert result["plan"] is not None
        assert len(result["plan"]["search_queries"]) > 0
        assert result["agent_statuses"]["planner"] == "completed"

    @pytest.mark.asyncio
    async def test_planner_uses_cache(self):
        state = make_state()
        cached_plan = {
            "goals": ["Cached goal"],
            "tasks": ["Cached task"],
            "search_queries": ["cached query"],
            "focus_areas": ["cached area"],
        }
        mock_cache = AsyncMock()
        mock_cache.get.return_value = cached_plan
        mock_cache.update_progress = AsyncMock()

        with patch("app.agents.planner.get_cache", return_value=mock_cache):
            from app.agents.planner import planner_agent
            result = await planner_agent(state)

        assert result["plan"]["goals"] == ["Cached goal"]


class TestSearchAgent:
    @pytest.mark.asyncio
    async def test_search_requires_plan(self):
        state = make_state()  # No plan
        mock_cache = AsyncMock()
        mock_cache.update_progress = AsyncMock()

        with patch("app.agents.search.get_cache", return_value=mock_cache):
            from app.agents.search import search_agent
            result = await search_agent(state)

        assert "No plan available" in result["errors"][0]

    @pytest.mark.asyncio
    async def test_search_deduplicates_urls(self):
        from app.agents.search import search_agent
        state = make_state(
            plan={
                "goals": ["test"],
                "tasks": ["search"],
                "search_queries": ["AI"],
                "focus_areas": ["AI"],
            }
        )
        mock_cache = AsyncMock()
        mock_cache.get.return_value = None
        mock_cache.set = AsyncMock()
        mock_cache.get_search_cache = AsyncMock(return_value=None)
        mock_cache.set_search_cache = AsyncMock()
        mock_cache.update_progress = AsyncMock()

        duplicate_results = [
            {"title": "A", "url": "https://example.com", "source": "example.com", "snippet": "text", "relevance_score": 0.9},
            {"title": "A", "url": "https://example.com", "source": "example.com", "snippet": "text", "relevance_score": 0.9},
        ]

        with patch("app.agents.search.get_cache", return_value=mock_cache), \
             patch("app.agents.search.perform_search", return_value=duplicate_results):
            result = await search_agent(state)

        # Should deduplicate
        urls = [r["url"] for r in result["search_results"]]
        assert len(urls) == len(set(urls))


class TestCitationAgent:
    @pytest.mark.asyncio
    async def test_citation_formats(self):
        from app.agents.citation import format_apa, format_mla, format_ieee

        apa = format_apa("Test Title", "https://example.com", "John Doe", "2024", "Example")
        assert "Test Title" in apa
        assert "https://example.com" in apa

        mla = format_mla("Test Title", "https://example.com", "John Doe", "2024")
        assert "Test Title" in mla

        ieee = format_ieee("Test Title", "https://example.com", "John Doe", "2024", index=1)
        assert "[1]" in ieee
        assert "Test Title" in ieee

    @pytest.mark.asyncio
    async def test_citation_no_sources(self):
        from app.agents.citation import citation_agent
        state = make_state()
        mock_cache = AsyncMock()
        mock_cache.update_progress = AsyncMock()

        with patch("app.agents.citation.get_cache", return_value=mock_cache):
            result = await citation_agent(state)

        assert result["citations"] == []


class TestVerificationAgent:
    @pytest.mark.asyncio
    async def test_verification_empty_findings(self):
        from app.agents.verification import verification_agent
        state = make_state()
        mock_cache = AsyncMock()
        mock_cache.update_progress = AsyncMock()

        with patch("app.agents.verification.get_cache", return_value=mock_cache):
            result = await verification_agent(state)

        assert result["verified_findings"] == []
        assert result["overall_confidence"] == 0.0


class TestWorkflow:
    def test_graph_builds(self):
        from app.graph.workflow import build_research_graph
        graph = build_research_graph()
        compiled = graph.compile()
        assert compiled is not None

    def test_state_schema(self):
        state = make_state()
        assert state["research_id"] == "test-123"
        assert state["topic"] == "artificial intelligence"
        assert isinstance(state["search_results"], list)
