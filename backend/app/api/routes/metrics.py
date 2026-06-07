"""
Metrics and monitoring routes
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case

from app.db.database import get_db
from app.models.research import ResearchSession, ResearchStatus, Source, GeneratedReport, AgentRun
from app.schemas.schemas import MetricsOut, AgentMetricsOut

router = APIRouter()


@router.get("/metrics", response_model=MetricsOut)
async def get_metrics(db: AsyncSession = Depends(get_db)):
    """Get system-wide research metrics."""
    # Count sessions by status
    result = await db.execute(
        select(
            func.count(ResearchSession.id).label("total"),
            func.sum(case((ResearchSession.status == ResearchStatus.COMPLETED, 1), else_=0)).label("completed"),
            func.sum(case((ResearchSession.status == ResearchStatus.FAILED, 1), else_=0)).label("failed"),
            func.sum(case((ResearchSession.status == ResearchStatus.RUNNING, 1), else_=0)).label("running"),
        )
    )
    counts = result.one()

    # Count sources
    source_count = await db.execute(select(func.count(Source.id)))
    total_sources = source_count.scalar() or 0

    # Count reports
    report_count = await db.execute(select(func.count(GeneratedReport.id)))
    total_reports = report_count.scalar() or 0

    return MetricsOut(
        total_sessions=counts.total or 0,
        completed_sessions=counts.completed or 0,
        failed_sessions=counts.failed or 0,
        running_sessions=counts.running or 0,
        total_sources=total_sources,
        total_reports=total_reports,
        avg_completion_time_ms=None,
    )


@router.get("/agents", response_model=list[AgentMetricsOut])
async def get_agent_metrics(db: AsyncSession = Depends(get_db)):
    """Get per-agent execution metrics."""
    result = await db.execute(
        select(
            AgentRun.agent_name,
            func.count(AgentRun.id).label("total"),
            func.sum(case((AgentRun.status == "completed", 1), else_=0)).label("success"),
            func.avg(AgentRun.duration_ms).label("avg_duration"),
        ).group_by(AgentRun.agent_name)
    )

    metrics = []
    for row in result.all():
        total = row.total or 1
        metrics.append(AgentMetricsOut(
            agent_name=row.agent_name,
            total_runs=total,
            success_rate=round((row.success or 0) / total, 3),
            avg_duration_ms=round(row.avg_duration or 0, 1),
        ))

    return metrics


@router.get("/health")
async def health():
    """Detailed health check."""
    checks = {"api": "healthy"}

    # Check DB
    try:
        from app.db.database import engine
        async with engine.connect() as conn:
            await conn.execute(select(1))
        checks["database"] = "healthy"
    except Exception as e:
        checks["database"] = f"unhealthy: {str(e)[:50]}"

    # Check Redis
    try:
        from app.db.redis_client import get_redis
        r = get_redis()
        await r.ping()
        checks["redis"] = "healthy"
    except Exception as e:
        checks["redis"] = f"unhealthy: {str(e)[:50]}"

    status = "healthy" if all(v == "healthy" for v in checks.values()) else "degraded"
    return {"status": status, "checks": checks}
