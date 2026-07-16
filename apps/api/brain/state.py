"""
Colony.OS — LangGraph Brain State
Central state schema shared across all nodes in the CEO orchestrator graph.
"""
from typing import Any, Optional
from typing_extensions import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage


class ColonyState(TypedDict):
    """
    The full state of a Colony.OS run, flowing through the LangGraph nodes.

    Node responsibility:
    - router:      Classifies task intent → routing decision
    - ceo:         Opus — generates multi-step plan, delegates to workers
    - worker:      Sonnet — executes individual steps (tool calls, code, browser)
    - auth_gate:   Pauses on financial/external_push/data_delete actions
    - memory:      Gemini Pro — stores memories, returns cached CRM context
    - aggregator:  Merges all worker results into final output
    """
    # ── Identifiers ──────────────────────────────────────────────────
    tenant_id: str
    run_id: str

    # ── Messages (LangChain format — auto-appended) ───────────────────
    messages: Annotated[list[AnyMessage], add_messages]

    # ── Task ─────────────────────────────────────────────────────────
    task_input: str
    intent: Optional[str]          # Router output: "plan" | "execute" | "recall" | "trivial"

    # ── CEO Plan ─────────────────────────────────────────────────────
    plan: list[str]                # Ordered list of steps from CEO
    current_step_idx: int          # Which step the worker is on

    # ── Worker Results ───────────────────────────────────────────────
    worker_results: list[dict]     # {step, result, model, tokens, cost_usd}

    # ── Action Authorization ──────────────────────────────────────────
    pending_auth_id: Optional[str]  # ActionAuthRequest ID if paused
    auth_decision: Optional[str]    # "approved" | "rejected"

    # ── Cost Tracking ─────────────────────────────────────────────────
    total_cost_usd: float
    total_tokens: int

    # ── Status ────────────────────────────────────────────────────────
    status: str                    # mirrors RunStatus enum
    error: Optional[str]
