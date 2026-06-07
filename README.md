# ResearchOS — Multi-Agent Research Platform

> A production-grade multi-agent AI system that performs deep research on any topic using a collaborative pipeline of specialized AI agents.

[![CI](https://github.com/your-org/research-system/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/research-system/actions)
[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61dafb)](https://react.dev)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-orange)](https://langchain-ai.github.io/langgraph/)

---

## Project Overview

ResearchOS orchestrates **seven specialized AI agents** to collaboratively research any topic, cross-verify sources, and synthesize a comprehensive report with proper citations. It uses **LangGraph** for stateful agent orchestration, **Redis** for async progress streaming, **ChromaDB** for vector similarity search, and **PostgreSQL** for persistent storage.

### Key Features

- 🤖 **7 Specialized Agents** — Planner, Search, Retrieval, Research Analyst, Verification, Citation, Report Synthesis
- 🔍 **Multi-provider Search** — Tavily, Serper, DuckDuckGo (free fallback)
- 🧠 **LLM-agnostic** — OpenRouter (DeepSeek, Llama, Qwen) or local Ollama
- 📊 **Vector Search** — ChromaDB with BAAI/bge-small-en-v1.5 embeddings
- ⚡ **Real-time Progress** — WebSocket streaming of agent execution
- 🗄️ **Full persistence** — PostgreSQL + Redis caching + vector store
- 📝 **Citation formats** — APA 7th, MLA 9th, IEEE
- 🐳 **Docker-ready** — Complete Docker Compose stack

---

## Architecture Diagram

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite)"]
        UI["Dashboard / New Research / History"]
        WS_CLIENT["WebSocket Client"]
        STORE["Zustand Store"]
    end

    subgraph API["Backend (FastAPI)"]
        REST["REST API Routes"]
        WS_SERVER["WebSocket Server"]
        AUTH["JWT Auth"]
    end

    subgraph Queue["Task Queue"]
        CELERY["Celery Worker"]
        REDIS_Q["Redis Broker"]
    end

    subgraph Graph["LangGraph Workflow"]
        PLANNER["🧠 Planner Agent"]
        SEARCH["🔍 Search Agent"]
        RETRIEVAL["📥 Retrieval Agent"]
        RESEARCH["🔬 Research Agent"]
        VERIFY["✅ Verification Agent"]
        CITATION["📝 Citation Agent"]
        REPORT["📄 Report Synthesis"]
    end

    subgraph Storage["Storage Layer"]
        PG["PostgreSQL\n(Sessions, Reports, Sources)"]
        REDIS_C["Redis\n(Cache, Progress, Pub/Sub)"]
        CHROMA["ChromaDB\n(Vector Store)"]
    end

    subgraph LLM["LLM Providers"]
        OPENROUTER["OpenRouter\n(DeepSeek/Llama)"]
        OLLAMA["Ollama\n(Local Fallback)"]
    end

    subgraph Search_Providers["Search Providers"]
        TAVILY["Tavily API"]
        DDG["DuckDuckGo"]
        SERPER["Serper API"]
    end

    UI --> REST
    WS_CLIENT --> WS_SERVER
    REST --> CELERY
    CELERY --> REDIS_Q
    CELERY --> PLANNER

    PLANNER --> SEARCH
    SEARCH --> RETRIEVAL
    RETRIEVAL --> RESEARCH
    RESEARCH --> VERIFY
    VERIFY --> CITATION
    CITATION --> REPORT

    PLANNER --> LLM
    SEARCH --> Search_Providers
    RETRIEVAL --> CHROMA
    RESEARCH --> CHROMA
    RESEARCH --> LLM
    VERIFY --> LLM
    CITATION --> LLM
    REPORT --> LLM

    Graph --> REDIS_C
    REDIS_C --> WS_SERVER
    Graph --> PG
```

---

## Multi-Agent Workflow

```
START
  │
  ▼
┌─────────────────────────────────────────────────────┐
│ PLANNER AGENT                                       │
│ • Parse research topic                              │
│ • Generate 3–8 search queries (depth-based)        │
│ • Define focus areas and goals                     │
│ Output: { goals, tasks, search_queries }           │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ SEARCH AGENT                                        │
│ • Execute queries via Tavily/Serper/DuckDuckGo     │
│ • Cache results in Redis (30-min TTL)              │
│ • Deduplicate by URL, rank by relevance            │
│ Output: [{ title, url, snippet, relevance_score }] │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ RETRIEVAL AGENT                                     │
│ • Fetch full page content (async HTTP)             │
│ • Clean HTML, extract main content                 │
│ • Chunk documents (1000 chars, 200 overlap)        │
│ • Generate embeddings (BAAI/bge-small-en-v1.5)     │
│ • Store in ChromaDB for similarity search          │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ RESEARCH AGENT                                      │
│ • Query ChromaDB for relevant chunks               │
│ • Extract facts, claims, statistics per focus area │
│ • Assign initial confidence scores                 │
│ Output: [{ claim, evidence, category, confidence }]│
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ VERIFICATION AGENT                                  │
│ • Cross-check findings across sources              │
│ • Detect contradictions between claims             │
│ • Calculate final confidence scores                │
│ • Assess source credibility by domain              │
│ Output: [{ claim, confidence, verdict, sources }]  │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ CITATION AGENT                                      │
│ • Format citations in APA / MLA / IEEE             │
│ • Generate all three formats for each source       │
│ Output: [{ apa, mla, ieee, source_url }]           │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
┌─────────────────────────────────────────────────────┐
│ REPORT SYNTHESIS AGENT                              │
│ • Synthesize all findings into structured report   │
│ • Sections: Executive Summary, Key Findings,       │
│   Statistics, Analysis, Contradictions, References │
│ Output: Markdown report (600–3000 words)           │
└──────────────────────────┬──────────────────────────┘
                           │
  ▼
                          END
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12, FastAPI, Pydantic v2 |
| **Agent Orchestration** | LangGraph 0.2, LangChain |
| **LLM** | OpenRouter (DeepSeek V3, Llama 3), Ollama fallback |
| **Search** | Tavily, Serper, DuckDuckGo (free) |
| **Embeddings** | BAAI/bge-small-en-v1.5 (sentence-transformers) |
| **Vector Store** | ChromaDB (local) |
| **Database** | PostgreSQL 16 + SQLAlchemy (async) |
| **Cache/Queue** | Redis 7 + Celery |
| **Real-time** | WebSockets (FastAPI + Redis Pub/Sub) |
| **Frontend** | React 18, TypeScript, Vite |
| **UI Library** | shadcn/ui, Tailwind CSS |
| **State** | Zustand + TanStack Query |
| **Infrastructure** | Docker, Docker Compose, Nginx |
| **CI/CD** | GitHub Actions |

---

## Project Structure

```
research-system/
├── backend/
│   ├── app/
│   │   ├── agents/              # Seven specialized AI agents
│   │   │   ├── llm_client.py    # OpenRouter + Ollama client
│   │   │   ├── planner.py       # Research planning
│   │   │   ├── search.py        # Web search (multi-provider)
│   │   │   ├── retrieval.py     # Fetch + chunk + embed
│   │   │   ├── research_analyst.py  # Fact extraction
│   │   │   ├── verification.py  # Cross-verification
│   │   │   ├── citation.py      # APA/MLA/IEEE formatting
│   │   │   └── report_synthesis.py  # Final report generation
│   │   ├── api/routes/          # FastAPI route handlers
│   │   │   ├── auth.py          # Register, Login, JWT
│   │   │   ├── research.py      # CRUD + start research
│   │   │   ├── metrics.py       # Health + monitoring
│   │   │   └── websocket.py     # Live progress WebSocket
│   │   ├── core/
│   │   │   ├── config.py        # Pydantic settings
│   │   │   ├── security.py      # JWT + bcrypt
│   │   │   └── logging.py
│   │   ├── db/
│   │   │   ├── database.py      # Async SQLAlchemy engine
│   │   │   ├── redis_client.py  # Redis cache + pub/sub
│   │   │   └── vector_store.py  # ChromaDB operations
│   │   ├── graph/
│   │   │   ├── state.py         # LangGraph TypedDict state
│   │   │   └── workflow.py      # Graph definition + compilation
│   │   ├── models/              # SQLAlchemy ORM models
│   │   │   ├── user.py
│   │   │   └── research.py      # 7 tables
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── workers/
│   │   │   ├── celery_app.py    # Celery configuration
│   │   │   └── tasks.py         # Async research task
│   │   └── main.py              # FastAPI app entrypoint
│   ├── tests/
│   │   ├── unit/test_agents.py
│   │   └── integration/test_api.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/              # shadcn/ui components
│   │   │   ├── layout/          # Sidebar, AppLayout
│   │   │   ├── research/        # AgentTimeline, SourceCard, etc.
│   │   │   └── common/          # StatsCard, Skeleton
│   │   ├── pages/               # Route-level components
│   │   │   ├── LoginPage.tsx
│   │   │   ├── RegisterPage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── NewResearchPage.tsx
│   │   │   ├── ResearchDetailPage.tsx
│   │   │   └── HistoryPage.tsx
│   │   ├── stores/              # Zustand state
│   │   │   ├── authStore.ts
│   │   │   └── researchStore.ts
│   │   ├── hooks/               # Custom React hooks
│   │   │   └── useResearchWebSocket.ts
│   │   ├── services/api.ts      # Axios API layer
│   │   ├── types/index.ts       # TypeScript types
│   │   └── lib/utils.ts
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
│
├── docker-compose.yml
├── .github/workflows/ci.yml
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Docker & Docker Compose
- Node.js 20+ (local development)
- Python 3.12+ (local development)

### Quick Start with Docker

```bash
# 1. Clone the repository
git clone https://github.com/your-org/research-system.git
cd research-system

# 2. Configure environment
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys (see Environment Variables)

# 3. Start all services
docker-compose up -d

# 4. Check services are healthy
docker-compose ps

# 5. Open the application
open http://localhost:3000
```

### Local Development Setup

```bash
# ── Backend ────────────────────────────────────────────────
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start supporting services (DB, Redis, ChromaDB)
docker-compose up -d db redis chromadb

# Run the API server
uvicorn app.main:app --reload --port 8000

# In another terminal, run the Celery worker
celery -A app.workers.celery_app worker --loglevel=info -Q research

# ── Frontend ────────────────────────────────────────────────
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# App runs at http://localhost:5173
```

---

## Environment Variables

### Required

| Variable | Description | Example |
|---|---|---|
| `SECRET_KEY` | JWT signing key (min 32 chars) | `your-secret-key-here` |
| `DATABASE_URL` | PostgreSQL async URL | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |

### LLM (at least one)

| Variable | Description | Get it at |
|---|---|---|
| `OPENROUTER_API_KEY` | Free tier available | [openrouter.ai](https://openrouter.ai) |
| `OLLAMA_BASE_URL` | Local Ollama | `http://localhost:11434` |
| `PRIMARY_MODEL` | Model identifier | `deepseek/deepseek-chat` |

### Search (at least one, or USE_DUCKDUCKGO=true)

| Variable | Description | Get it at |
|---|---|---|
| `TAVILY_API_KEY` | Research search API | [tavily.com](https://tavily.com) (free tier) |
| `SERPER_API_KEY` | Google search API | [serper.dev](https://serper.dev) (free tier) |
| `USE_DUCKDUCKGO` | Free fallback | Set `true` |

### Optional

| Variable | Default | Description |
|---|---|---|
| `PRIMARY_MODEL` | `deepseek/deepseek-chat` | Primary LLM model |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Sentence transformer |
| `CHROMA_HOST` | `localhost` | ChromaDB host |
| `MAX_SEARCH_RESULTS` | `10` | Max results per search |

---

## API Documentation

Interactive docs available at `http://localhost:8000/api/docs`

### Authentication

```http
POST /api/auth/register
Content-Type: application/json

{ "email": "user@example.com", "username": "researcher", "password": "securepass" }
```

```http
POST /api/auth/login
Content-Type: application/json

{ "email": "user@example.com", "password": "securepass" }
```

### Research

```http
POST /api/research/start
Authorization: Bearer <token>

{ "topic": "Quantum computing in drug discovery", "depth": "standard", "citation_style": "apa" }
```

```http
GET /api/research/{id}/status   # Poll status + progress
GET /api/research/{id}          # Full detail with sources, citations
GET /api/research/{id}/report   # Generated report only
GET /api/research/{id}/sources  # Source list
DELETE /api/research/{id}       # Delete session
```

### WebSocket

```
ws://localhost:8000/ws/research/{research_id}
```

Receives JSON events:
```json
{
  "agent": "search",
  "status": "running",
  "message": "Completed 3/5 searches",
  "progress": 25
}
```

### Monitoring

```http
GET /api/health    # Service health checks
GET /api/metrics   # Research statistics
GET /api/agents    # Per-agent execution metrics
```

---

## Running Tests

### Backend

```bash
cd backend

# Unit tests
pytest tests/unit/ -v

# Integration tests (requires running services)
pytest tests/integration/ -v

# All tests with coverage
pytest --cov=app --cov-report=html
```

### Frontend

```bash
cd frontend

# Run all tests
npm test

# Watch mode
npm test -- --watch

# With UI
npm run test:ui
```

---

## Running with Docker

```bash
# Start everything
docker-compose up -d

# View logs
docker-compose logs -f api
docker-compose logs -f worker

# Scale workers
docker-compose up -d --scale worker=3

# Stop everything
docker-compose down

# Full reset (including volumes)
docker-compose down -v
```

Services:
| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/api/docs |
| Celery Flower | http://localhost:5555 |
| ChromaDB | http://localhost:8001 |

---

## Redis Caching Strategy

| Cache Key | TTL | Contents |
|---|---|---|
| `plan:{research_id}` | 1h | Research plan from Planner |
| `search:{query_hash}` | 30m | Search results per query |
| `doc:{url}` | 1h | Fetched page content |
| `agent_state:{id}` | 2h | Full agent state snapshot |
| `progress_state:{id}` | 2h | Latest progress event |
| `session:{id}` | 24h | User session data |

---

## Database Schema

```
users                    → research_sessions (1:N)
research_sessions        → research_queries   (1:N)
                         → sources            (1:N)
                         → citations          (1:N) → sources (N:1)
                         → generated_reports  (1:1)
                         → agent_runs         (1:N)
                         → execution_logs     (1:N)
```

---

## Future Improvements

- [ ] **Streaming LLM responses** — Stream report generation token-by-token to frontend
- [ ] **Multi-user collaboration** — Share research sessions with team members
- [ ] **Scheduled research** — Run recurring research jobs with cron
- [ ] **Export formats** — PDF, DOCX, LaTeX export for reports
- [ ] **Custom agent prompts** — Let users tune agent system prompts
- [ ] **Source ranking ML** — Train a source credibility scoring model
- [ ] **Graph persistence** — Replace MemorySaver with Redis-backed checkpointer
- [ ] **Rate limiting** — Per-user API rate limits with Redis
- [ ] **Observability** — OpenTelemetry tracing for agent spans
- [ ] **Embedding cache** — Cache embeddings to avoid re-computation
- [ ] **Multi-modal** — Support PDF uploads as research sources

---

## License

MIT License — see [LICENSE](LICENSE) for details.
