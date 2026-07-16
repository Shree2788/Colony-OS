"""Colony.OS — Auth, Billing, Webhook routers (stubs)"""
# auth.py
from fastapi import APIRouter
from core.deps import AuthDep

router = APIRouter()

@router.get("/me")
async def get_me(current_user: AuthDep):
    return {
        "user_id": current_user.user_id,
        "tenant_id": current_user.tenant_id,
        "email": current_user.email,
        "role": current_user.role,
    }
