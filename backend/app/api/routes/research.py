"""
Research API routes
"""
import logging
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.db.redis_client import get_cache
from app.models.research import ResearchSession, ResearchStatus, Source, Citation, GeneratedReport, AgentRun
from app.models.user import User
from app.schemas.schemas import (
    ResearchStartRequest, ResearchStatusOut, ResearchDetailOut,
    SourceOut, ReportOut, CitationOut, AgentRunOut
)
from app.api.routes.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter()


async def _start_research_background(research_id: str, topic: str, depth: str,
                                      citation_style: str, user_id: str):
    """Start research in background - tries Celery first, falls back to asyncio."""
    try:
        from app.workers.tasks import run_research_task
        run_research_task.delay(research_id, topic, depth, citation_style, user_id)
        logger.info(f"Research queued in Celery: {research_id}")
    except Exception as e:
        logger.warning(f"Celery unavailable ({e}), running in-process")
        # Direct async execution fallback
        import asyncio
        from app.graph.workflow import run_research_workflow
        from app.db.database import AsyncSessionLocal
        from app.models.research import GeneratedReport, Source, Citation, AgentRun
        from datetime import datetime, timezone

        async def _run():
            async with AsyncSessionLocal() as db:
                try:
                    result = await db.execute(
                        select(ResearchSession).where(ResearchSession.id == research_id)
                    )
                    session = result.scalar_one_or_none()
                    if not session:
                        return

                    session.status = ResearchStatus.RUNNING
                    await db.commit()

                    final_state = await run_research_workflow(
                        research_id=research_id,
                        topic=topic,
                        depth=depth,
                        citation_style=citation_style,
                        user_id=user_id,
                    )

                    # Save sources
                    seen_urls = set()
                    source_url_to_id = {}
                    for sr in final_state.get("search_results", []):
                        if sr["url"] in seen_urls:
                            continue
                        seen_urls.add(sr["url"])
                        sid = str(uuid.uuid4())
                        source_url_to_id[sr["url"]] = sid
                        source = Source(
                            id=sid,
                            session_id=research_id,
                            title=sr["title"][:500],
                            url=sr["url"],
                            domain=sr.get("source", "")[:200],
                            snippet=(sr.get("snippet") or "")[:500],
                            relevance_score=sr.get("relevance_score", 0.0),
                            credibility_score=0.7,
                            is_processed=True,
                        )
                        db.add(source)
                    await db.flush()

                    # Save citations
                    for cit in final_state.get("citations", []):
                        src_id = source_url_to_id.get(cit["source_url"])
                        if src_id:
                            style_attr = citation_style.lower()
                            db.add(Citation(
                                id=str(uuid.uuid4()),
                                session_id=research_id,
                                source_id=src_id,
                                style=citation_style,
                                formatted_text=cit.get(style_attr, cit.get("apa", "")),
                            ))

                    # Save report
                    if final_state.get("final_report"):
                        content = final_state["final_report"]
                        db.add(GeneratedReport(
                            id=str(uuid.uuid4()),
                            session_id=research_id,
                            content=content,
                            executive_summary=final_state.get("executive_summary", ""),
                            word_count=len(content.split()),
                            source_count=len(seen_urls),
                            confidence_score=final_state.get("overall_confidence", 0.5),
                        ))

                    # Save agent runs
                    for aname, astatus in final_state.get("agent_statuses", {}).items():
                        db.add(AgentRun(
                            id=str(uuid.uuid4()),
                            session_id=research_id,
                            agent_name=aname,
                            status=astatus,
                        ))

                    session.status = ResearchStatus.COMPLETED
                    session.progress = 100
                    session.completed_at = datetime.now(timezone.utc)
                    await db.commit()

                except Exception as exc:
                    logger.error(f"In-process research failed: {exc}")
                    await db.rollback()
                    async with AsyncSessionLocal() as db2:
                        result = await db2.execute(
                            select(ResearchSession).where(ResearchSession.id == research_id)
                        )
                        s = result.scalar_one_or_none()
                        if s:
                            s.status = ResearchStatus.FAILED
                            s.error_message = str(exc)[:500]
                            await db2.commit()

        asyncio.create_task(_run())


@router.post("/start", response_model=ResearchStatusOut, status_code=201)
async def start_research(
    payload: ResearchStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Start a new research session."""
    research_id = str(uuid.uuid4())
    session = ResearchSession(
        id=research_id,
        user_id=current_user.id,
        topic=payload.topic,
        depth=payload.depth,
        citation_style=payload.citation_style,
        status=ResearchStatus.PENDING,
        progress=0,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    # Queue the research task
    background_tasks.add_task(
        _start_research_background,
        research_id, payload.topic, payload.depth, payload.citation_style, current_user.id
    )

    return ResearchStatusOut.model_validate(session)


@router.get("/{research_id}", response_model=ResearchDetailOut)
async def get_research(
    research_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get research session details."""
    result = await db.execute(
        select(ResearchSession)
        .where(ResearchSession.id == research_id, ResearchSession.user_id == current_user.id)
        .options(
            selectinload(ResearchSession.sources),
            selectinload(ResearchSession.citations).selectinload(Citation.source),
            selectinload(ResearchSession.reports),
            selectinload(ResearchSession.agent_runs),
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Research not found")

    return ResearchDetailOut(
        id=session.id,
        topic=session.topic,
        status=session.status,
        progress=session.progress,
        depth=session.depth,
        citation_style=session.citation_style,
        created_at=session.created_at,
        completed_at=session.completed_at,
        sources=[SourceOut.model_validate(s) for s in session.sources],
        citations=[CitationOut(
            id=c.id,
            style=c.style,
            formatted_text=c.formatted_text,
            source=SourceOut.model_validate(c.source),
        ) for c in session.citations if c.source],
        agent_runs=[AgentRunOut.model_validate(r) for r in session.agent_runs],
        report=ReportOut.model_validate(session.reports[0]) if session.reports else None,
    )


@router.get("/{research_id}/status", response_model=ResearchStatusOut)
async def get_research_status(
    research_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get research session status with live progress from Redis."""
    result = await db.execute(
        select(ResearchSession)
        .where(ResearchSession.id == research_id, ResearchSession.user_id == current_user.id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Research not found")

    # Get live progress from Redis
    cache = await get_cache()
    progress_state = await cache.get(f"progress_state:{research_id}")
    if progress_state and session.status == ResearchStatus.RUNNING:
        session.progress = progress_state.get("progress", session.progress)

    return ResearchStatusOut.model_validate(session)


@router.get("/{research_id}/sources", response_model=List[SourceOut])
async def get_research_sources(
    research_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get sources for a research session."""
    result = await db.execute(
        select(ResearchSession).where(
            ResearchSession.id == research_id,
            ResearchSession.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Research not found")

    result = await db.execute(
        select(Source).where(Source.session_id == research_id)
        .order_by(Source.relevance_score.desc())
    )
    sources = result.scalars().all()
    return [SourceOut.model_validate(s) for s in sources]


@router.get("/{research_id}/report", response_model=ReportOut)
async def get_research_report(
    research_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get generated report for a research session."""
    result = await db.execute(
        select(ResearchSession).where(
            ResearchSession.id == research_id,
            ResearchSession.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Research not found")

    result = await db.execute(
        select(GeneratedReport).where(GeneratedReport.session_id == research_id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated")

    return ReportOut.model_validate(report)


@router.delete("/{research_id}", status_code=204)
async def delete_research(
    research_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a research session."""
    result = await db.execute(
        select(ResearchSession).where(
            ResearchSession.id == research_id,
            ResearchSession.user_id == current_user.id
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Research not found")

    await db.delete(session)
    await db.commit()

    # Clean up vector store
    try:
        from app.db.vector_store import get_vector_store
        vs = get_vector_store()
        vs.delete_research_documents(research_id)
    except Exception as e:
        logger.warning(f"Vector cleanup failed: {e}")


@router.get("", response_model=List[ResearchStatusOut])
async def list_research(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all research sessions for the current user."""
    result = await db.execute(
        select(ResearchSession)
        .where(ResearchSession.user_id == current_user.id)
        .order_by(ResearchSession.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    sessions = result.scalars().all()
    return [ResearchStatusOut.model_validate(s) for s in sessions]
