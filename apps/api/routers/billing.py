"""Colony.OS — Billing Router (Razorpay)"""
from fastapi import APIRouter
from core.deps import AuthDep, DBDep

router = APIRouter()

@router.get("/subscription")
async def get_subscription(current_user: AuthDep, db: DBDep):
    sub = await db.subscription.find_unique(
        where={"tenantId": current_user.tenant_id}
    )
    return sub or {"status": "NO_SUBSCRIPTION"}

@router.get("/plans")
async def get_plans():
    return {
        "plans": [
            {"id": "STARTER", "name": "Starter", "price_inr": 2999, "ceo_runs": 100, "workers": 2},
            {"id": "PRO", "name": "Pro", "price_inr": 9999, "ceo_runs": 1000, "workers": 10},
            {"id": "ENTERPRISE", "name": "Enterprise", "price_inr": None, "ceo_runs": -1, "workers": -1},
        ]
    }
