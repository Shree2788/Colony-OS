"""Colony.OS — Runs Router (REST + WebSocket)"""
import json
from datetime import datetime
from typing import Optional

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Query
from loguru import logger
from pydantic import BaseModel

from core.config import settings
from core.deps import AuthDep, DBDep

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateRunRequest(BaseModel):
    agent_id: str
    task_input: str


class ApproveAuthRequest(BaseModel):
    decision: str  # "approved" | "rejected"


# ── REST Endpoints ────────────────────────────────────────────────────────────

@router.post("")
async def create_run(
    body: CreateRunRequest,
    current_user: AuthDep,
    db: DBDep,
):
    """Create a new run and dispatch it to the Celery worker."""
    from tasks.run_tasks import execute_run

    # Verify agent belongs to tenant
    agent = await db.agentconfig.find_first(
        where={"id": body.agent_id, "tenantId": current_user.tenant_id}
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    # Create run record
    run = await db.run.create(
        data={
            "tenantId": current_user.tenant_id,
            "agentId": body.agent_id,
            "taskInput": body.task_input,
            "status": "QUEUED",
        }
    )

    # Dispatch background task
    execute_run.delay(
        run_id=run.id,
        tenant_id=current_user.tenant_id,
        task_input=body.task_input,
        agent_id=body.agent_id,
    )

    logger.info(f"[API] Run created: {run.id} for tenant={current_user.tenant_id}")
    return {"id": run.id, "status": "QUEUED", "task_input": body.task_input}


@router.get("")
async def list_runs(
    current_user: AuthDep,
    db: DBDep,
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = None,
):
    """List runs for the current tenant."""
    where = {"tenantId": current_user.tenant_id}
    if status:
        where["status"] = status

    runs = await db.run.find_many(
        where=where,
        order={"createdAt": "desc"},
        take=limit,
        skip=offset,
    )
    total = await db.run.count(where=where)
    return {"runs": runs, "total": total, "limit": limit, "offset": offset}


@router.get("/{run_id}")
async def get_run(run_id: str, current_user: AuthDep, db: DBDep):
    """Get a single run with its events."""
    run = await db.run.find_first(
        where={"id": run_id, "tenantId": current_user.tenant_id},
        include={"events": {"order_by": {"createdAt": "asc"}}, "authRequests": True},
    )
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/{run_id}/auth/{auth_id}")
async def decide_auth(
    run_id: str,
    auth_id: str,
    body: ApproveAuthRequest,
    current_user: AuthDep,
    db: DBDep,
):
    """Approve or reject an ActionAuthRequest. Resumes/cancels the paused run."""
    if body.decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")

    auth_req = await db.actionauthrequest.find_first(
        where={"id": auth_id, "tenantId": current_user.tenant_id, "runId": run_id}
    )
    if not auth_req:
        raise HTTPException(status_code=404, detail="Auth request not found")

    if auth_req.status != "PENDING":
        raise HTTPException(status_code=409, detail="Auth request already decided")

    # Update DB
    await db.actionauthrequest.update(
        where={"id": auth_id},
        data={
            "status": "APPROVED" if body.decision == "approved" else "REJECTED",
            "decidedAt": datetime.utcnow(),
            "decidedById": current_user.user_id,
        },
    )

    # Publish decision to the waiting LangGraph worker
    r = aioredis.from_url(settings.REDIS_URL)
    await r.publish(
        f"auth:{auth_id}",
        json.dumps({"decision": body.decision, "decided_by": current_user.user_id}),
    )
    await r.aclose()

    logger.info(f"[AUTH] {body.decision.upper()} | auth_id={auth_id} | run={run_id}")
    return {"auth_id": auth_id, "decision": body.decision}


# ── WebSocket ─────────────────────────────────────────────────────────────────

@router.websocket("/{run_id}/ws")
async def run_websocket(
    websocket: WebSocket,
    run_id: str,
    token: str = Query(..., description="Clerk JWT for authentication"),
):
    """
    WebSocket endpoint for live run event streaming.
    Subscribes to Redis channel `run:{run_id}` and forwards events to client.
    """
    await websocket.accept()
    logger.info(f"[WS] Client connected to run={run_id}")

    r = aioredis.from_url(settings.REDIS_URL)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"run:{run_id}")

    try:
        # Send initial ping to confirm connection
        await websocket.send_json({"event_type": "connected", "run_id": run_id})

        async for message in pubsub.listen():
            if message["type"] == "message":
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                await websocket.send_text(data)

                # Auto-close on terminal events
                try:
                    parsed = json.loads(data)
                    if parsed.get("event_type") in ("run_complete", "run_failed", "run_cancelled"):
                        break
                except json.JSONDecodeError:
                    pass

    except WebSocketDisconnect:
        logger.info(f"[WS] Client disconnected from run={run_id}")
    except Exception as e:
        logger.error(f"[WS] Error on run={run_id}: {e}")
    finally:
        await pubsub.unsubscribe(f"run:{run_id}")
        await r.aclose()
        await websocket.close()
