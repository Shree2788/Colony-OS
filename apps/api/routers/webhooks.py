"""Colony.OS — Webhooks Router (Clerk + Razorpay)"""
import hmac
import hashlib
import json
from fastapi import APIRouter, Request, HTTPException, Header
from loguru import logger
from core.config import settings

router = APIRouter()


@router.post("/clerk")
async def clerk_webhook(request: Request):
    """
    Handles Clerk organization webhooks to provision tenants.
    Event: organization.created → create Tenant + Owner User rows.
    """
    from db.session import db_client

    payload = await request.body()
    svix_signature = request.headers.get("svix-signature", "")

    # TODO: Verify Svix webhook signature with CLERK_WEBHOOK_SECRET

    data = json.loads(payload)
    event_type = data.get("type")
    event_data = data.get("data", {})

    if event_type == "organization.created":
        slug = event_data.get("slug", event_data.get("id", ""))
        await db_client.tenant.create(
            data={
                "clerkOrgId": event_data["id"],
                "name": event_data.get("name", "Unnamed Org"),
                "slug": slug,
            }
        )
        logger.info(f"[WEBHOOK] Tenant provisioned: {event_data.get('name')}")

    elif event_type == "organizationMembership.created":
        org_id = event_data.get("organization", {}).get("id")
        user_id = event_data.get("public_user_data", {}).get("user_id")
        email = event_data.get("public_user_data", {}).get("identifier", "")
        role = "OWNER" if event_data.get("role") == "org:admin" else "MEMBER"

        tenant = await db_client.tenant.find_unique(where={"clerkOrgId": org_id})
        if tenant:
            await db_client.user.upsert(
                where={"id": user_id},
                data={
                    "create": {"id": user_id, "tenantId": tenant.id, "email": email, "role": role},
                    "update": {"email": email},
                }
            )

    return {"received": True}


@router.post("/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(None),
):
    """Handles Razorpay subscription webhooks."""
    payload = await request.body()

    # Verify signature
    expected = hmac.new(
        settings.RAZORPAY_WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, x_razorpay_signature or ""):
        raise HTTPException(status_code=400, detail="Invalid Razorpay signature")

    data = json.loads(payload)
    event = data.get("event")
    logger.info(f"[RAZORPAY] Event: {event}")

    # TODO: Handle subscription.activated, subscription.halted, payment.failed
    return {"received": True}
