"""
Colony.OS FastAPI Application
Main entry point with lifespan management, CORS, and router registration.
"""
from contextlib import asynccontextmanager
from loguru import logger

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from dotenv import load_dotenv

# Load root .env
load_dotenv(os.path.join(os.path.dirname(__file__), "../../.env"))

from core.config import settings
from core.celery_app import celery_app  # noqa: F401 — ensure celery is configured
from db.session import db_client
from routers import agents, auth, billing, webhooks, integrations, missions, memory


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: connect DB on startup, disconnect on shutdown."""
    logger.info("🚀 Colony.OS API starting up...")
    await db_client.connect()
    logger.info("✅ Database connected")
    yield
    logger.info("🛑 Colony.OS API shutting down...")
    await db_client.disconnect()
    logger.info("✅ Database disconnected")


app = FastAPI(
    title="Colony.OS API",
    description="Multi-Agent Business Operating System — Backend API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router,     prefix="/api/auth",     tags=["Auth"])
app.include_router(agents.router,   prefix="/api/agents",   tags=["Agents"])
app.include_router(missions.router, prefix="/api/missions", tags=["Missions"])
app.include_router(integrations.router, prefix="/api/integrations", tags=["Integrations"])
app.include_router(billing.router,  prefix="/api/billing",  tags=["Billing"])
app.include_router(webhooks.router, prefix="/api/webhooks", tags=["Webhooks"])
app.include_router(memory.router,   prefix="/api/memory",   tags=["Memory"])


# ── Health Check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
@app.get("/api/health", tags=["System"])
async def health_check():
    """System health check — verifies DB connectivity."""
    try:
        from db.session import db_client
        await db_client.query_raw("SELECT 1")
        db_status = "ok"
    except Exception as e:
        logger.error(f"DB health check failed: {e}")
        db_status = "error"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "version": "0.1.0",
        "db": db_status,
        "service": "colony-os-api",
    }
