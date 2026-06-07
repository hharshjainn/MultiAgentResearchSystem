"""
LangGraph State - shared state across all agents in the research workflow
"""
from typing import List, Optional, Dict, Any, TypedDict, Annotated
import operator


class SearchResult(TypedDict):
    title: str
    url: str
    source: str
    snippet: str
    relevance_score: float


class RetrievedDocument(TypedDict):
    url: str
    title: str
    content: str
    chunks: List[str]
    chunk_ids: List[str]
    metadata: Dict[str, Any]


class ResearchFinding(TypedDict):
    claim: str
    evidence: str
    source_urls: List[str]
    confidence: float
    category: str  # fact, statistic, opinion, conclusion


class VerifiedFinding(TypedDict):
    claim: str
    confidence_score: float
    supporting_sources: List[str]
    conflicting_sources: List[str]
    verdict: str  # verified, disputed, unverified


class FormattedCitation(TypedDict):
    source_url: str
    title: str
    apa: str
    mla: str
    ieee: str


class ResearchPlan(TypedDict):
    goals: List[str]
    tasks: List[str]
    search_queries: List[str]
    focus_areas: List[str]


class ResearchState(TypedDict):
    # Session metadata
    research_id: str
    topic: str
    depth: str  # quick, standard, deep
    citation_style: str  # apa, mla, ieee
    user_id: str

    # Planner output
    plan: Optional[ResearchPlan]

    # Search output
    search_results: Annotated[List[SearchResult], operator.add]
    search_queries_used: Annotated[List[str], operator.add]

    # Retrieval output
    retrieved_documents: Annotated[List[RetrievedDocument], operator.add]
    vector_doc_ids: Annotated[List[str], operator.add]

    # Research agent output
    findings: Annotated[List[ResearchFinding], operator.add]
    key_statistics: Annotated[List[str], operator.add]

    # Verification output
    verified_findings: Annotated[List[VerifiedFinding], operator.add]
    overall_confidence: float

    # Citation output
    citations: Annotated[List[FormattedCitation], operator.add]

    # Report
    final_report: Optional[str]
    executive_summary: Optional[str]

    # Execution control
    current_agent: str
    agent_statuses: Dict[str, str]
    errors: Annotated[List[str], operator.add]
    retry_count: int
    completed: bool

    # Progress
    progress: int
    status_message: str
