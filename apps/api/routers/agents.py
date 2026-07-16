"""Colony.OS — Agents Router"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from core.deps import AuthDep, DBDep

router = APIRouter()


class CreateAgentRequest(BaseModel):
    name: str
    type: str        # CEO | WORKER | ROUTER | MEMORY
    model_tier: str  # CEO | WORKER | ROUTER | MEMORY
    config_json: Optional[dict] = {}


@router.get("")
async def list_agents(current_user: AuthDep, db: DBDep):
    agents = await db.agentconfig.find_many(
        where={"tenantId": current_user.tenant_id, "isActive": True},
        order={"createdAt": "desc"},
    )
    return {"agents": agents}


@router.post("")
async def create_agent(body: CreateAgentRequest, current_user: AuthDep, db: DBDep):
    agent = await db.agentconfig.create(
        data={
            "tenantId": current_user.tenant_id,
            "name": body.name,
            "type": body.type.upper(),
            "modelTier": body.model_tier.upper(),
            "configJson": body.config_json or {},
        }
    )
    return agent


@router.get("/{agent_id}")
async def get_agent(agent_id: str, current_user: AuthDep, db: DBDep):
    agent = await db.agentconfig.find_first(
        where={"id": agent_id, "tenantId": current_user.tenant_id}
    )
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.delete("/{agent_id}")
async def delete_agent(agent_id: str, current_user: AuthDep, db: DBDep):
    await db.agentconfig.update(
        where={"id": agent_id},
        data={"isActive": False},
    )
    return {"deleted": True}
