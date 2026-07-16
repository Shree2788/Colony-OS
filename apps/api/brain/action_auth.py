"""
Colony.OS — ActionAuthorization Middleware
Intercepts tool calls that have financial, external_push, or data_delete impact.
Pauses the LangGraph run and waits for human approval via the War Room.
"""
import json
from datetime import datetime
from typing import Optional
from loguru import logger

import redis.asyncio as aioredis
from prisma import Prisma

from core.config import settings

# ── Action Classification ─────────────────────────────────────────────────────

# Keywords that trigger the financial gate
FINANCIAL_TRIGGERS = [
    "payment", "transfer", "refund", "charge", "invoice",
    "pay", "razorpay", "bank", "withdraw", "deposit",
]

# Keywords that trigger the external_push gate
EXTERNAL_PUSH_TRIGGERS = [
    "send_email", "send_message", "post_slack", "create_post",
    "send", "email", "slack", "notify", "webhook",
    "create_contact", "update_contact", "hubspot",
]

# Keywords that trigger the data_delete gate
DATA_DELETE_TRIGGERS = [
    "delete", "remove", "destroy", "drop", "truncate",
    "purge", "wipe", "erase",
]


def classify_action(tool_name: str, tool_input: dict) -> Optional[str]:
    """
    Returns the action type if the tool call requires authorization,
    or None if it can proceed freely.

    Returns: "financial" | "external_push" | "data_delete" | None
    """
    combined = f"{tool_name} {json.dumps(tool_input)}".lower()

    if any(keyword in combined for keyword in FINANCIAL_TRIGGERS):
        return "financial"

    if any(keyword in combined for keyword in DATA_DELETE_TRIGGERS):
        return "data_delete"

    if any(keyword in combined for keyword in EXTERNAL_PUSH_TRIGGERS):
        return "external_push"

    return None


# ── Auth Request Creation ─────────────────────────────────────────────────────

async def create_auth_request(
    db: Prisma,
    tenant_id: str,
    run_id: str,
    action_type: str,
    tool_name: str,
    tool_input: dict,
    description: str,
) -> str:
    """
    Creates an ActionAuthRequest in the DB and notifies the War Room via Redis.
    Returns the auth_request ID.
    """
    auth_request = await db.actionauthrequest.create(
        data={
            "tenantId": tenant_id,
            "runId": run_id,
            "actionType": action_type,
            "description": description,
            "payload": {
                "tool_name": tool_name,
                "tool_input": tool_input,
            },
            "status": "PENDING",
        }
    )

    # Notify War Room via Redis pub/sub
    r = aioredis.from_url(settings.REDIS_URL)
    await r.publish(
        f"run:{run_id}",
        json.dumps({
            "event_type": "auth_required",
            "agent_tier": "system",
            "payload": {
                "auth_request_id": auth_request.id,
                "action_type": action_type,
                "description": description,
                "tool_name": tool_name,
            },
        }),
    )
    await r.aclose()

    logger.warning(
        f"🔐 ActionAuth REQUIRED | run={run_id} | type={action_type} | tool={tool_name}"
    )
    return auth_request.id


async def wait_for_auth_decision(
    run_id: str,
    auth_request_id: str,
    timeout_secs: int = 300,
) -> str:
    """
    Subscribes to a Redis channel and waits for the War Room to publish
    an approval or rejection decision.

    Returns: "approved" | "rejected"
    Raises: TimeoutError if decision not received within timeout_secs
    """
    r = aioredis.from_url(settings.REDIS_URL)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"auth:{auth_request_id}")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                decision = data.get("decision")
                if decision in ("approved", "rejected"):
                    logger.info(
                        f"🔐 AuthDecision: {decision} | auth_id={auth_request_id}"
                    )
                    return decision
    finally:
        await pubsub.unsubscribe(f"auth:{auth_request_id}")
        await r.aclose()

    raise TimeoutError(f"Auth decision timeout for {auth_request_id}")
