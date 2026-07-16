"""Colony.OS — Missions Router (The Kernel Orchestrator)"""
import json
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, BackgroundTasks
from loguru import logger
from pydantic import BaseModel
import redis.asyncio as aioredis

from core.config import settings
from core.deps import AuthDep, DBDep
from services.mission_service import mission_service

router = APIRouter()

# ── Schemas ───────────────────────────────────────────────────────────────────

class CreateMissionRequest(BaseModel):
    objective: str
    priority: Optional[int] = 1
    config: Optional[dict] = {}

class MissionNodeResponse(BaseModel):
    id: str
    role: str
    model: str
    status: str
    current_task: Optional[str]
    tools_used: List[str]
    children: List["MissionNodeResponse"] = []

class ApproveAuthRequest(BaseModel):
    decision: str  # "approved" | "rejected"
    feedback: Optional[str] = None

class MissionResponse(BaseModel):
    id: str
    objective: str
    status: str
    created_at: datetime
    nodes: List[MissionNodeResponse]

# ── REST Endpoints ────────────────────────────────────────────────────────────

@router.post("")
async def deploy_mission(
    body: CreateMissionRequest,
    current_user: AuthDep,
    db: DBDep,
    background_tasks: BackgroundTasks
):
    """
    Initializes a new Mission. 
    The Kernel Architect (CEO) will then decompose this into a Team Graph.
    """
    mission = await db.mission.create(
        data={
            "tenantId": current_user.tenant_id,
            "objective": body.objective,
            "status": "REFINING",
        }
    )

    # Hand off to CEO to generate a dynamic intro question (simulating Claude skills workflow)
    background_tasks.add_task(
        mission_service.generate_initial_ceo_response,
        mission_id=mission.id,
        objective=body.objective
    )
    
    return {"mission_id": mission.id, "status": mission.status}

@router.get("")
async def list_missions(current_user: AuthDep, db: DBDep):
    """List missions for the current tenant workspace."""
    missions = await db.mission.find_many(
        where={"tenantId": current_user.tenant_id},
        order={"createdAt": "desc"},
        include={
            "nodes": True,
            "events": {"orderBy": {"createdAt": "asc"}}
        }
    )
    return {"missions": missions}

@router.get("/{mission_id}")
async def get_mission(mission_id: str, current_user: AuthDep, db: DBDep):
    """Retrieve full mission state tree."""
    mission = await db.mission.find_first(
        where={"id": mission_id, "tenantId": current_user.tenant_id},
        include={
            "nodes": {"include": {"children": True}},
            "events": {"orderBy": {"createdAt": "asc"}},
            "authRequests": True
        }
    )
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found in Kernel")
    return mission


# ── HITL / Approval Queue ──────────────────────────────────────────────────────

@router.get("/kernel/approvals")
async def list_pending_approvals(current_user: AuthDep, db: DBDep):
    """The Global Authorization Queue for the War Room Sentinel."""
    requests = await db.actionauthrequest.find_many(
        where={"tenantId": current_user.tenant_id, "status": "PENDING"},
        include={"mission": True}
    )
    return {"requests": requests}


@router.post("/{mission_id}/auth/{auth_id}")
async def decide_auth(
    mission_id: str,
    auth_id: str,
    body: ApproveAuthRequest,
    current_user: AuthDep,
    db: DBDep,
):
    """User-Gate Decision: Approve, Reject, or Edit & Approve sensitive missions."""
    if body.decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")

    auth_req = await db.actionauthrequest.find_first(
        where={"id": auth_id, "tenantId": current_user.tenant_id, "missionId": mission_id}
    )
    if not auth_req:
        raise HTTPException(status_code=404, detail="Authorization request not found in Kernel")

    if auth_req.status != "PENDING":
        raise HTTPException(status_code=409, detail="Authorization request already decided")

    # Update Registry
    await db.actionauthrequest.update(
        where={"id": auth_id},
        data={
            "status": "APPROVED" if body.decision == "approved" else "REJECTED",
            "decidedAt": datetime.utcnow(),
            "decidedById": current_user.user_id,
        },
    )

    # Resume the LangGraph Checkpoint via Redis PubSub
    r = aioredis.from_url(settings.REDIS_URL)
    await r.publish(
        f"mission_auth:{auth_id}",
        json.dumps({
            "decision": body.decision, 
            "decided_by": current_user.user_id,
            "feedback": body.feedback
        }),
    )
    await r.aclose()

    logger.info(f"[KERNEL-AUTH] {body.decision.upper()} | auth_id={auth_id} | mission={mission_id}")
    return {"status": "success", "decision": body.decision}

@router.post("/{mission_id}/deploy_final")
async def deploy_final(
    mission_id: str,
    current_user: AuthDep,
    db: DBDep,
    background_tasks: BackgroundTasks
):
    """The CEO has confirmed parameters. Deploy the Swarm."""
    mission = await db.mission.find_unique(where={"id": mission_id})
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
        
    await db.mission.update(
        where={"id": mission_id},
        data={"status": "DEPLOYING"}
    )
    
    # Hand off to background execution
    background_tasks.add_task(mission_service.execute_mission, mission_id=mission_id, tenant_id=current_user.tenant_id)
    
    # Add a final CEO deployment log
    from prisma import Json
    await db.missionevent.create(data={
        "mission": {"connect": {"id": mission_id}},
        "lvl": "info",
        "msg": "Deployment initiated. I've activated the specialized workforce team for this mission. You can track our agent-to-agent dialogue and progress in the Live Operations log below or the Workforce tab.",
        "data": Json({"sender": "CEO"})
    })

    logger.info(f"[KERNEL] Dynamic Swarm Deployed for Mission: {mission_id}")
    return {"status": "DEPLOYING"}

class RefineRequest(BaseModel):
    message: str

@router.post("/{mission_id}/refine")
async def refine_mission(
    mission_id: str,
    body: RefineRequest,
    current_user: AuthDep,
    db: DBDep
):
    """Refine mission parameters via CEO chat."""
    # 1. Log the user's message
    from prisma import Json
    await db.missionevent.create(data={
        "mission": {"connect": {"id": mission_id}},
        "lvl": "refine",
        "msg": body.message,
        "data": Json({"sender": "USER"})
    })

    # 2. Get history for context
    events = await db.missionevent.find_many(
        where={"missionId": mission_id, "lvl": "refine"},
        order={"createdAt": "asc"}
    )
    
    from brain.llm import get_ceo_llm
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
    
    system_prompt = (
        "You are the Colony.OS CEO. You are in a refinement chat with a user about a mission.\n"
        "Your goal is to understand exactly what they want so you can deploy your specialized team of agents optimally (the team size is dynamic, from 3 up to 100 agents depending on complexity).\n"
        "Respond naturally and conversationally, like Claude. Keep it concise.\n"
        "When everything is clear, tell the user you are ready to deploy and they can check the progress in the 'Workforce' tab or the live logs."
    )
    
    chat_history = [SystemMessage(content=system_prompt)]
    for e in events[:-1]: # All but the latest user msg
        if e.data.get("sender") == "USER":
            chat_history.append(HumanMessage(content=e.msg))
        else:
            chat_history.append(AIMessage(content=e.msg))
    
    # Add the latest user message
    chat_history.append(HumanMessage(content=body.message))
    
    llm = get_ceo_llm()
    response = await llm.ainvoke(chat_history)
    
    # Generate updated recruitment plan based on refinement
    from services.mission_service import mission_service
    mission = await db.mission.find_unique(where={"id": mission_id})
    roster = await mission_service.generate_recruitment_plan(mission.objective, chat_history)

    # 3. CEO Response
    await db.missionevent.create(data={
        "mission": {"connect": {"id": mission_id}},
        "lvl": "refine",
        "msg": str(response.content),
        "data": Json({"sender": "CEO", "roster": roster})
    })

    return {"status": "success"}

# ── WebSocket ─────────────────────────────────────────────────────────────────

@router.websocket("/{mission_id}/ws")
async def mission_stream(
    websocket: WebSocket,
    mission_id: str,
    token: str = Query(...)
):
    """Live telemetry stream for a Mission's Node Tree and Tool activity."""
    await websocket.accept()
    logger.info(f"[KERNEL-WS] Sentinel connected to Mission: {mission_id}")

    r = aioredis.from_url(settings.REDIS_URL)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"mission:{mission_id}")

    try:
        await websocket.send_json({"event": "SENTINEL_CONNECTED", "mission_id": mission_id})
        
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = message["data"]
                if isinstance(data, bytes):
                    data = data.decode("utf-8")
                await websocket.send_text(data)

    except WebSocketDisconnect:
        logger.info(f"[KERNEL-WS] Sentinel disconnected from Mission: {mission_id}")
    finally:
        await pubsub.unsubscribe(f"mission:{mission_id}")
        await r.aclose()
