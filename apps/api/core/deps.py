"""
Colony.OS — FastAPI Dependencies
Shared dependency injection for DB, Auth, and Tenant context.
"""
import os
from typing import Annotated, Optional

from fastapi import Depends, HTTPException, Header, status
from loguru import logger
from prisma import Prisma

from core.config import settings
from db.session import db_client


# ── Database ──────────────────────────────────────────────────────────────────

async def get_db() -> Prisma:
    """Returns the shared async Prisma client."""
    return db_client


DBDep = Annotated[Prisma, Depends(get_db)]


# ── Auth ──────────────────────────────────────────────────────────────────────

class CurrentUser:
    def __init__(self, user_id: str, tenant_id: str, email: str, role: str):
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.email = email
        self.role = role


# ── Dev Mode: local user, no Clerk needed ─────────────────────────────────────
DEV_TENANT_ID = "dev-tenant-001"
DEV_USER_ID = "dev-user-shreepad"
DEV_EMAIL = "shreepad@colony.os"


async def _ensure_dev_tenant(db: Prisma):
    """Auto-provision a dev tenant and user if they don't exist."""
    tenant = await db.tenant.find_unique(where={"id": DEV_TENANT_ID})
    if not tenant:
        logger.info("[AUTH-DEV] Creating dev tenant...")
        tenant = await db.tenant.create(
            data={
                "id": DEV_TENANT_ID,
                "clerkOrgId": "dev-org",
                "name": "Shreepad Workspace",
                "slug": "shreepad-workspace",
            }
        )
    
    user = await db.user.find_unique(where={"id": DEV_USER_ID})
    if not user:
        logger.info("[AUTH-DEV] Creating dev user...")
        await db.user.create(
            data={
                "id": DEV_USER_ID,
                "tenantId": DEV_TENANT_ID,
                "email": DEV_EMAIL,
                "role": "OWNER",
            }
        )
    return tenant


async def get_current_user(
    db: DBDep,
    authorization: Annotated[Optional[str], Header()] = None,
) -> CurrentUser:
    """
    In dev mode: returns a local dev user (no Clerk needed).
    In production: verifies Clerk JWT (to be re-enabled later).
    """
    # ── DEV MODE: bypass auth completely ──────────────────────────────────
    if settings.APP_ENV == "development" or os.getenv("NODE_ENV") == "development":
        await _ensure_dev_tenant(db)
        return CurrentUser(
            user_id=DEV_USER_ID,
            tenant_id=DEV_TENANT_ID,
            email=DEV_EMAIL,
            role="OWNER",
        )

    # ── PRODUCTION MODE: Clerk JWT verification ───────────────────────────
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )

    # TODO: Re-enable Clerk JWT verification for production
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Production auth not configured yet",
    )


AuthDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_role(*roles: str):
    """Role-based access control decorator factory."""
    async def _check(current_user: AuthDep):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {', '.join(roles)}",
            )
        return current_user
    return _check
