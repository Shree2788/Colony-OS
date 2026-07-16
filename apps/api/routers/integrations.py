"""
Colony.OS — Integrations Router
Handles tenant-level connections to business tools (Tavily, Slack, Gmail, etc).
Automatically secures secrets using the Sovereign Vault (AES-256).
"""
import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from core.deps import AuthDep, DBDep
from core.security import vault
from loguru import logger

router = APIRouter()

class ServiceConfigUpdate(BaseModel):
    service_id: str
    api_key: str
    settings_json: Optional[dict] = {}

class IntegrationStatus(BaseModel):
    id: str
    name: str
    status: str
    tier: str

@router.get("")
async def list_integrations(current_user: AuthDep, db: DBDep):
    """
    Returns the dynamic connection status for available services.
    Checks for encrypted secrets in the database per-tenant.
    """
    # Define available tools (same as UI)
    AVAILABLE_TOOLS = [
        {"id": "tavily", "name": "Tavily Search", "tier": "INTEL"},
        {"id": "resend", "name": "Resend", "tier": "OUTBOUND"},
        {"id": "github", "name": "GitHub", "tier": "EXECUTION"},
        {"id": "slack", "name": "Slack", "tier": "COMMS"},
        {"id": "notion", "name": "Notion", "tier": "KNOWLEDGE"},
        {"id": "stripe", "name": "Stripe", "tier": "FINANCIAL"},
    ]

    # Find which tools have existing tokens for this tenant
    connected_tokens = await db.integrationtoken.find_many(
        where={"tenantId": current_user.tenant_id}
    )
    connected_services = {t.service for t in connected_tokens}

    integrations = []
    for tool in AVAILABLE_TOOLS:
        integrations.append({
            "id": tool["id"],
            "name": tool["name"],
            "status": "Connected" if tool["id"] in connected_services else "Not Set",
            "tier": tool["tier"]
        })

    return {"integrations": integrations}


@router.post("/configure")
async def configure_service(body: ServiceConfigUpdate, current_user: AuthDep, db: DBDep):
    """
    Saves and encrypts a service API key into the Sovereign Vault.
    Keys are NEVER stored as plain text.
    """
    logger.info(f"[SOV-VAULT] Securing {body.service_id} for tenant {current_user.tenant_id}")
    
    # 1. Enforce encryption layer
    try:
        encrypted_key = vault.encrypt(body.api_key)
    except Exception as e:
        logger.error(f"[VAULT-ERR] Encryption failed: {e}")
        raise HTTPException(status_code=500, detail="Secure storage engine failure.")

    # 2. Package credentials with metadata
    creds_payload = {
        "key": encrypted_key,
        "config": body.settings_json or {}
    }

    # 3. Upsert into database
    await db.integrationtoken.upsert(
        where={
            "tenantId_service": {
                "tenantId": current_user.tenant_id,
                "service": body.service_id
            }
        },
        data={
            "create": {
                "tenantId": current_user.tenant_id,
                "service": body.service_id,
                "encryptedCreds": json.dumps(creds_payload)
            },
            "update": {
                "encryptedCreds": json.dumps(creds_payload)
            }
        }
    )
    
    logger.info(f"[SOV-VAULT] {body.service_id} vaulted sucessfully.")
    
    return {"status": "success", "message": f"{body.service_id} integrated and secured."}
