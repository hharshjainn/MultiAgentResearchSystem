"""
Pydantic schemas for API request/response validation
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: str
    username: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Research ──────────────────────────────────────────────────────────────────

class ResearchStartRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=500)
    depth: str = Field(default="standard", pattern="^(quick|standard|deep)$")
    citation_style: str = Field(default="apa", pattern="^(apa|mla|ieee)$")


class ResearchStatusOut(BaseModel):
    id: str
    topic: str
    status: str
    progress: int
    depth: str
    citation_style: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class SourceOut(BaseModel):
    id: str
    title: str
    url: str
    domain: Optional[str] = None
    snippet: Optional[str] = None
    relevance_score: float
    credibility_score: float
    published_date: Optional[str] = None
    author: Optional[str] = None

    class Config:
        from_attributes = True


class CitationOut(BaseModel):
    id: str
    style: str
    formatted_text: str
    source: SourceOut

    class Config:
        from_attributes = True


class ReportOut(BaseModel):
    id: str
    content: str
    executive_summary: Optional[str] = None
    word_count: int
    source_count: int
    confidence_score: float
    created_at: datetime

    class Config:
        from_attributes = True


class AgentRunOut(BaseModel):
    id: str
    agent_name: str
    status: str
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ResearchDetailOut(BaseModel):
    id: str
    topic: str
    status: str
    progress: int
    depth: str
    citation_style: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    sources: List[SourceOut] = []
    citations: List[CitationOut] = []
    agent_runs: List[AgentRunOut] = []
    report: Optional[ReportOut] = None

    class Config:
        from_attributes = True


# ── Metrics ───────────────────────────────────────────────────────────────────

class MetricsOut(BaseModel):
    total_sessions: int
    completed_sessions: int
    failed_sessions: int
    running_sessions: int
    total_sources: int
    total_reports: int
    avg_completion_time_ms: Optional[float] = None


class AgentMetricsOut(BaseModel):
    agent_name: str
    total_runs: int
    success_rate: float
    avg_duration_ms: float


# ── WebSocket Events ──────────────────────────────────────────────────────────

class WSProgressEvent(BaseModel):
    type: str = "progress"
    agent: str
    status: str
    message: str = ""
    progress: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: Optional[Dict[str, Any]] = None
