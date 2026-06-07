"""
Multi-Agent Research System - FastAPI Application
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.api.routes import auth, research, metrics, websocket
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.database import init_db
from app.db.redis_client import init_redis, close_redis

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown."""
    setup_logging()
    logger.info("Starting Multi-Agent Research System...")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Initialize Redis
    await init_redis()
    logger.info("Redis connection established")

    yield

    # Shutdown
    await close_redis()
    logger.info("Application shutdown complete")


app = FastAPI(
    title="Multi-Agent Research System",
    description="A production-grade multi-agent platform for deep research synthesis",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(research.router, prefix="/api/research", tags=["Research"])
app.include_router(metrics.router, prefix="/api", tags=["Monitoring"])
app.include_router(websocket.router, prefix="/ws", tags=["WebSocket"])


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0", "service": "multi-agent-research"}
