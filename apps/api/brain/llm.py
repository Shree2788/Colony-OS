import os
import time
from typing import Optional, Dict, Any, List
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from core.config import settings
from brain.market_hunter import market_hunter
from loguru import logger
from brain.cache import ai_cache

# ── Model Registry: Latest Available Models Per Provider ──────────────────────
# Update these when new models are released. The system will auto-apply.

MODEL_CATALOG = {
    # Provider: { tier: model_id }
    "anthropic": {
        "CEO":    "claude-sonnet-4-20250514",
        "WORKER": "claude-sonnet-4-20250514",
        "FAST":   "claude-haiku-3-5-20241022",
    },
    "google": {
        "ROUTER": "gemini-2.5-flash-preview-04-17",
        "FAST":   "gemini-2.5-flash-preview-04-17",
        "EMBED":  "text-embedding-004",
    },
    "openai": {
        "CEO":    "gpt-4o",
        "WORKER": "gpt-4o-mini",
        "FAST":   "gpt-4o-mini",
    },
    "mistral": {
        "CEO":    "mistral-large-latest",
        "WORKER": "mistral-medium-latest",
        "FAST":   "mistral-small-latest",
    },
    "groq": {
        "WORKER": "llama-3.3-70b-versatile",
        "FAST":   "llama-3.1-8b-instant",
    },
    "ollama": {
        "CEO":    "llama3.3:70b",
        "WORKER": "llama3.1:8b",
        "FAST":   "llama3.1:8b",
    },
}

# ── Cost Tiers (per 1M tokens, approximate USD) ───────────────────────────────
COST_PER_MILLION = {
    "claude-sonnet-4-20250514":      3.00,
    "claude-haiku-3-5-20241022":     0.25,
    "gemini-2.5-flash-preview-04-17": 0.10,
    "gpt-4o":                         2.50,
    "gpt-4o-mini":                    0.15,
    "mistral-large-latest":           2.00,
    "mistral-medium-latest":          0.70,
    "mistral-small-latest":           0.20,
    "llama-3.3-70b-versatile":        0.00,  # Groq free tier
    "llama-3.1-8b-instant":           0.00,
}


def get_active_providers() -> list:
    """Detect which providers have API keys configured."""
    providers = []
    if getattr(settings, 'ANTHROPIC_API_KEY', ''):
        providers.append("anthropic")
    if getattr(settings, 'GOOGLE_AI_API_KEY', ''):
        providers.append("google")
    if getattr(settings, 'OPENAI_API_KEY', None):
        providers.append("openai")
    if getattr(settings, 'MISTRAL_API_KEY', None):
        providers.append("mistral")
    if getattr(settings, 'GROQ_API_KEY', None):
        providers.append("groq")
    if getattr(settings, 'OPENROUTER_API_KEY', None):
        providers.append("openrouter")
    # Ollama is always available if running locally
    if os.environ.get("OLLAMA_ENABLED", "").lower() == "true":
        providers.append("ollama")
    return providers


def get_best_model(tier: str, prefer_provider: Optional[str] = None) -> tuple[str, str]:
    """
    Smart Model Selection:
    Returns (provider, model_id) for the given tier.
    Priority: preferred provider > anthropic > google > openai > mistral > groq > ollama
    """
    active = get_active_providers()
    
    # If user prefers a provider, try that first
    if prefer_provider and prefer_provider in active:
        catalog = MODEL_CATALOG.get(prefer_provider, {})
        if tier in catalog:
            return (prefer_provider, catalog[tier])
    
    # Auto-select by priority
    priority = ["anthropic", "google", "openai", "mistral", "groq", "ollama"]
    for provider in priority:
        if provider in active:
            catalog = MODEL_CATALOG.get(provider, {})
            if tier in catalog:
                model = catalog[tier]
                logger.info(f"[LLM] Tier={tier} → {provider}/{model}")
                return (provider, model)
    
    # Ultimate fallback
    logger.warning(f"[LLM] No provider found for tier={tier}, falling back to Anthropic default")
    return ("anthropic", "claude-sonnet-4-20250514")


class MonitoredLLM:
    """Wraps a LangChain LLM to add Caching and Usage Metering."""
    def __init__(self, llm, tier: str, provider: str, model: str):
        self.llm = llm
        self.tier = tier
        self.provider = provider
        self.model = model

    async def ainvoke(self, messages, **kwargs):
        # 1. Check Cache
        prompt_str = str(messages)
        cached = await ai_cache.get(prompt_str, self.model, self.provider, kwargs)
        if cached:
            # Reconstruct AIMessage from cache
            from langchain_core.messages import AIMessage
            return AIMessage(content=cached, additional_kwargs={"cached": True})

        # 2. Execute & Meter
        start_time = time.time()
        response = await self.llm.ainvoke(messages, **kwargs)
        duration = time.time() - start_time

        # 3. Store in Cache
        await ai_cache.set(prompt_str, self.model, self.provider, kwargs, response.content)

        # 4. Log Telemetry (This drives the Billing & Margin Dashboard)
        # In production, this writes to the usage_logs table
        tokens = response.response_metadata.get("token_usage", {}).get("total_tokens", 1000) 
        cost = (tokens / 1_000_000) * COST_PER_MILLION.get(self.model, 2.0)
        
        logger.info(f"[METER] {self.model} | {tokens} tokens | ${cost:.4f} | {duration:.2f}s")
        return response

def _create_llm(provider: str, model: str, tier: str, temperature: float = 0.2):
    """Factory: create a MonitoredLLM from provider + model."""
    llm = None
    if provider == "anthropic":
        llm = ChatAnthropic(
            model=model,
            anthropic_api_key=settings.ANTHROPIC_API_KEY,
            temperature=temperature,
        )
    elif provider == "google":
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=settings.GOOGLE_AI_API_KEY,
            temperature=temperature,
            convert_system_message_to_human=True,
        )
    elif provider == "openai":
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            model=model,
            api_key=getattr(settings, 'OPENAI_API_KEY', ''),
            temperature=temperature
        )
    elif provider == "mistral":
        from langchain_mistralai import ChatMistralAI
        llm = ChatMistralAI(
            model=model,
            api_key=getattr(settings, 'MISTRAL_API_KEY', ''),
            temperature=temperature
        )
    elif provider == "groq":
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            model=model,
            api_key=getattr(settings, 'GROQ_API_KEY', ''),
            temperature=temperature
        )
    elif provider == "openrouter":
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(
            model=model,
            api_key=settings.OPENROUTER_API_KEY,
            base_url=settings.OPENROUTER_BASE_URL,
            temperature=temperature,
            max_tokens=2048,
            default_headers={
                "HTTP-Referer": "https://colony-os.com",
                "X-Title": "Colony.OS Sovereign Engine"
            }
        )
    
    if not llm:
        # Emergency Fallback to OpenRouter (Universal) or Anthropic
        if getattr(settings, 'OPENROUTER_API_KEY', ''):
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                model="anthropic/claude-3.7-sonnet",
                api_key=settings.OPENROUTER_API_KEY,
                base_url=settings.OPENROUTER_BASE_URL,
                temperature=temperature,
                max_tokens=2048
            )
        else:
            logger.warning(f"[LLM] Provider {provider} not supported. Falling back to default.")
            llm = ChatAnthropic(
                model="claude-3-7-sonnet-20250219",
                anthropic_api_key=settings.ANTHROPIC_API_KEY,
                temperature=temperature
            )
        
    return MonitoredLLM(llm, tier, provider, model)


# ── Public API (used by kernel_graph.py) ──────────────────────────────────────

def get_ceo_llm(prefer_provider: Optional[str] = None):
    """CEO Strategist — uses the most capable model available (SOVEREIGN Tier)."""
    provider, model = market_hunter.get_world_leader("SOVEREIGN")
    return _create_llm(provider, model, "CEO", temperature=0.2)


def get_worker_llm(prefer_provider: Optional[str] = None):
    """Worker Executor — high logic coding tier (LOGIC Tier)."""
    provider, model = market_hunter.get_world_leader("LOGIC")
    return _create_llm(provider, model, "WORKER", temperature=0)


def get_observer_llm(prefer_provider: Optional[str] = None):
    """Observer & Monitoring - low latency tier (REFLEX Tier)."""
    provider, model = market_hunter.get_world_leader("REFLEX")
    return _create_llm(provider, model, "OBSERVER", temperature=0)


def get_router_llm(prefer_provider: Optional[str] = None):
    """Fast Router — cheapest/fastest model for classification."""
    provider, model = market_hunter.get_world_leader("REFLEX")
    return _create_llm(provider, model, "ROUTER", temperature=0)


def get_fast_llm(prefer_provider: Optional[str] = None):
    """Ultra-fast model for simple tasks (summaries, classifications)."""
    provider, model = market_hunter.get_world_leader("REFLEX")
    return _create_llm(provider, model, "FAST", temperature=0)


# ── Status API (for the frontend Resource Mesh) ──────────────────────────────

def get_llm_status() -> list:
    """Returns status of all configured LLM providers for the UI."""
    active = get_active_providers()
    status = []
    for provider, catalog in MODEL_CATALOG.items():
        connected = provider in active
        models = list(catalog.values())
        status.append({
            "provider": provider,
            "connected": connected,
            "models": models if connected else [],
            "latest_model": models[0] if models else "N/A",
        })
    return status
