"""
WebSocket route for real-time research progress updates.
"""
import logging
import json
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.db.redis_client import get_cache

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/research/{research_id}")
async def research_progress_ws(websocket: WebSocket, research_id: str):
    """
    Stream real-time progress updates for a research session.
    Polls Redis every second and pushes state to the client.
    """
    await websocket.accept()
    logger.info(f"WebSocket connected for research {research_id}")

    try:
        cache = await get_cache()
        last_state = None

        while True:
            try:
                state = await cache.get(f"progress_state:{research_id}")
                if state and state != last_state:
                    await websocket.send_text(json.dumps(state))
                    last_state = state

                    # Stop streaming once terminal state is reached
                    status = state.get("status", "")
                    if status in ("completed", "failed"):
                        break

            except Exception as e:
                logger.warning(f"Redis read error for {research_id}: {e}")

            await asyncio.sleep(1)

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for research {research_id}")
    except Exception as e:
        logger.error(f"WebSocket error for research {research_id}: {e}")
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
