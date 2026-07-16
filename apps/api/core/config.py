"""
Colony.OS — Application Configuration
Loads all environment variables with validation via Pydantic Settings.
"""
import os
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(__file__), "../../../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ─────────────────────────────────────────
    APP_ENV: str = "development"
    API_PORT: int = 8000
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # ── Database ────────────────────────────────────
    DATABASE_URL: str

    # ── Redis ───────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Clerk ───────────────────────────────────────
    CLERK_SECRET_KEY: str
    CLERK_WEBHOOK_SECRET: str

    # ── AI Model Registry ──────────────────────────────────────────
    # Required providers
    ANTHROPIC_API_KEY: str
    GOOGLE_AI_API_KEY: str

    # Optional providers — add keys to .env to enable
    OPENAI_API_KEY: str = ""
    MISTRAL_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # Model defaults (auto-discovered by brain/llm.py registry)
    CEO_MODEL: str = "claude-sonnet-4-20250514"
    WORKER_MODEL: str = "claude-sonnet-4-20250514"
    ROUTER_MODEL: str = "gemini-2.5-flash-preview-04-17"
    MEMORY_MODEL: str = "gemini-2.5-flash-preview-04-17"
    EMBEDDING_MODEL: str = "text-embedding-004"

    # ── Razorpay ────────────────────────────────────
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""

    # ── Encryption ──────────────────────────────────
    CREDENTIAL_ENCRYPTION_KEY: str = ""

    # ── Billing Tiers ───────────────────────────────
    PLAN_STARTER_PRICE_INR: int = 2999
    PLAN_PRO_PRICE_INR: int = 9999
    PLAN_STARTER_MAX_RUNS: int = 100
    PLAN_PRO_MAX_RUNS: int = 1000
    PLAN_STARTER_TIMEOUT_SECS: int = 60
    PLAN_PRO_TIMEOUT_SECS: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
