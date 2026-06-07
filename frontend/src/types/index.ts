// ── Auth ─────────────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  username: string
  is_active: boolean
  created_at: string
}

export interface Token {
  access_token: string
  token_type: string
  user: User
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload {
  email: string
  username: string
  password: string
}

// ── Research ──────────────────────────────────────────────────────────────────

export type ResearchStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
export type ResearchDepth = 'quick' | 'standard' | 'deep'
export type CitationStyle = 'apa' | 'mla' | 'ieee'

export interface ResearchStartPayload {
  topic: string
  depth: ResearchDepth
  citation_style: CitationStyle
}

export interface ResearchSession {
  id: string
  topic: string
  status: ResearchStatus
  progress: number
  depth: ResearchDepth
  citation_style: CitationStyle
  created_at: string
  completed_at: string | null
  error_message: string | null
}

export interface Source {
  id: string
  title: string
  url: string
  domain: string | null
  snippet: string | null
  relevance_score: number
  credibility_score: number
  published_date: string | null
  author: string | null
}

export interface Citation {
  id: string
  style: CitationStyle
  formatted_text: string
  source: Source
}

export interface Report {
  id: string
  content: string
  executive_summary: string | null
  word_count: number
  source_count: number
  confidence_score: number
  created_at: string
}

export interface AgentRun {
  id: string
  agent_name: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped'
  duration_ms: number | null
  error_message: string | null
  started_at: string | null
  completed_at: string | null
}

export interface ResearchDetail extends ResearchSession {
  sources: Source[]
  citations: Citation[]
  agent_runs: AgentRun[]
  report: Report | null
}

// ── WebSocket Events ──────────────────────────────────────────────────────────

export type AgentName =
  | 'planner'
  | 'search'
  | 'retrieval'
  | 'research'
  | 'verification'
  | 'citation'
  | 'report'
  | 'system'

export type AgentStatus = 'pending' | 'running' | 'completed' | 'failed'

export interface ProgressEvent {
  type?: string
  agent: AgentName
  status: AgentStatus
  message: string
  progress: number
  timestamp?: string
  data?: Record<string, unknown>
}

// ── Metrics ───────────────────────────────────────────────────────────────────

export interface Metrics {
  total_sessions: number
  completed_sessions: number
  failed_sessions: number
  running_sessions: number
  total_sources: number
  total_reports: number
  avg_completion_time_ms: number | null
}

export interface AgentMetrics {
  agent_name: string
  total_runs: number
  success_rate: number
  avg_duration_ms: number
}
