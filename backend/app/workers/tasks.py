"""
Celery tasks - async research job execution
"""
import asyncio
import logging
from datetime import datetime, timezone

from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run an async coroutine from a sync context."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


@celery_app.task(bind=True, name="app.workers.tasks.run_research", max_retries=2)
def run_research_task(self, research_id: str, topic: str, depth: str,
                      citation_style: str, user_id: str):
    """Execute research workflow asynchronously."""
    logger.info(f"Starting research task: {research_id}")

    async def _execute():
        from app.db.database import AsyncSessionLocal
        from app.models.user import User  # must import User before ResearchSession to resolve relationships
        from app.models.research import ResearchSession, ResearchStatus, GeneratedReport, Source, Citation, AgentRun
        from app.graph.workflow import run_research_workflow
        from app.db.redis_client import init_redis, get_cache
        import uuid

        await init_redis()
        cache = await get_cache()

        async with AsyncSessionLocal() as db:
            try:
                # Update status to running
                from sqlalchemy import select
                result = await db.execute(select(ResearchSession).where(ResearchSession.id == research_id))
                session = result.scalar_one_or_none()
                if not session:
                    logger.error(f"Research session not found: {research_id}")
                    return

                session.status = ResearchStatus.RUNNING
                await db.commit()

                await cache.update_progress(research_id, "system", "running", "Starting research...", 0)

                # Run the LangGraph workflow
                final_state = await run_research_workflow(
                    research_id=research_id,
                    topic=topic,
                    depth=depth,
                    citation_style=citation_style,
                    user_id=user_id,
                )

                # Save results to database
                # Save sources
                seen_urls = set()
                for sr in final_state.get("search_results", []):
                    if sr["url"] in seen_urls:
                        continue
                    seen_urls.add(sr["url"])
                    source = Source(
                        id=str(uuid.uuid4()),
                        session_id=research_id,
                        title=sr["title"][:500],
                        url=sr["url"],
                        domain=sr.get("source", "")[:200],
                        snippet=sr.get("snippet", "")[:500] if sr.get("snippet") else None,
                        relevance_score=sr.get("relevance_score", 0.0),
                        credibility_score=0.7,
                        is_processed=True,
                    )
                    db.add(source)
                await db.flush()

                # Save citations
                source_url_to_id = {}
                result = await db.execute(
                    select(Source).where(Source.session_id == research_id)
                )
                for s in result.scalars().all():
                    source_url_to_id[s.url] = s.id

                for cit in final_state.get("citations", []):
                    source_id = source_url_to_id.get(cit["source_url"])
                    if source_id:
                        style = citation_style.lower()
                        formatted = cit.get(style, cit.get("apa", ""))
                        citation_obj = Citation(
                            id=str(uuid.uuid4()),
                            session_id=research_id,
                            source_id=source_id,
                            style=citation_style,
                            formatted_text=formatted,
                        )
                        db.add(citation_obj)

                # Save report
                if final_state.get("final_report"):
                    report_content = final_state["final_report"]
                    report = GeneratedReport(
                        id=str(uuid.uuid4()),
                        session_id=research_id,
                        content=report_content,
                        executive_summary=final_state.get("executive_summary", ""),
                        word_count=len(report_content.split()),
                        source_count=len(final_state.get("search_results", [])),
                        confidence_score=final_state.get("overall_confidence", 0.5),
                    )
                    db.add(report)

                # Save agent runs
                for agent_name, status in final_state.get("agent_statuses", {}).items():
                    agent_run = AgentRun(
                        id=str(uuid.uuid4()),
                        session_id=research_id,
                        agent_name=agent_name,
                        status=status,
                    )
                    db.add(agent_run)

                # Update session status
                session.status = ResearchStatus.COMPLETED
                session.progress = 100
                session.completed_at = datetime.now(timezone.utc)
                await db.commit()

                await cache.update_progress(research_id, "system", "completed",
                                            "Research complete!", 100)
                logger.info(f"Research task completed: {research_id}")

            except Exception as e:
                logger.error(f"Research task failed: {research_id}: {e}")
                await db.rollback()

                # Update session as failed
                try:
                    async with AsyncSessionLocal() as db2:
                        result = await db2.execute(
                            select(ResearchSession).where(ResearchSession.id == research_id)
                        )
                        session = result.scalar_one_or_none()
                        if session:
                            session.status = ResearchStatus.FAILED
                            session.error_message = str(e)[:500]
                            await db2.commit()
                except Exception as e2:
                    logger.error(f"Failed to update error status: {e2}")

                await cache.update_progress(
                    research_id, "system", "failed", f"Error: {str(e)[:200]}", 0
                )
                raise self.retry(exc=e, countdown=5)

    run_async(_execute())
