"""Colony.OS — Sovereign Memory Router (2026)"""
from fastapi import APIRouter, HTTPException
from brain.memory import sovereign_memory
from core.deps import AuthDep
from typing import List, Dict, Any

router = APIRouter()

@router.get("")
async def get_sovereign_memory(current_user: AuthDep):
    """Retrieves the current Neural Context summary for the tenant."""
    # current_user.tenant_id is available from AuthDep
    summary = await sovereign_memory.get_context_summary(current_user.tenant_id)
    return {"summary": summary}

@router.post("/preference")
async def update_preference(current_user: AuthDep, key: str, value: str):
    """Updates a specific DNA preference like tone or verbosity."""
    await sovereign_memory.update_tenant_preference(current_user.tenant_id, key, value)
    return {"status": "success", "key": key, "value": value}

@router.delete("/purge")
async def purge_knowledge(current_user: AuthDep):
    """Note: Native purge is restricted for Sovereign safety in V1. Contact support."""
    raise HTTPException(status_code=403, detail="Manual knowledge purge restricted. Use Archive missions.")
