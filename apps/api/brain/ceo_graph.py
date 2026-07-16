"""
Colony.OS — CEO Orchestrator (LangGraph StateGraph)
Multi-node graph: Router → CEO → Worker(s) → AuthGate → Aggregator → Memory
"""
import json
import asyncio
from typing import Literal
from loguru import logger

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from brain.state import ColonyState
from brain.action_auth import classify_action, create_auth_request
from brain.llm import get_ceo_llm, get_worker_llm, get_router_llm
from brain.tools import BUSINESS_TOOLS
from core.config import settings
from db.session import db_client


# Models are now provided by the factory in brain/llm.py


# ── Graph Nodes ───────────────────────────────────────────────────────────────

async def router_node(state: ColonyState) -> dict:
    """
    ROUTER (Gemini Flash-Lite): Classifies task intent at minimal cost.
    Output: intent = "plan" | "execute" | "recall" | "trivial"
    """
    logger.info(f"[ROUTER] Classifying: '{state['task_input'][:80]}...'")

    model = get_router_llm()
    # Ensure system prompts are handled safely for Gemini
    prompt = f"Task: {state['task_input']}\n\nClassify intent: trivial, recall, execute, or plan. Respond with JSON {{\"intent\": \"...\"}}"
    response = await model.ainvoke(prompt)

    try:
        parsed = json.loads(response.content)
        intent = parsed.get("intent", "plan")
    except (json.JSONDecodeError, AttributeError):
        intent = "plan"  # Default to full planning on parse failure

    logger.info(f"[ROUTER] → intent={intent}")
    return {
        "intent": intent,
        "messages": [AIMessage(content=f"[Router] Intent classified as: {intent}")]
    }


async def ceo_node(state: ColonyState) -> dict:
    """
    CEO (Claude Opus 4.6): Creates a hierarchical execution plan.
    Breaks complex tasks into ordered worker steps.
    """
    logger.info(f"[CEO] Planning task for tenant={state['tenant_id']}")

    model = get_ceo_llm()
    response = await model.ainvoke(f"Task: {state['task_input']}. Create a plan as JSON: {{\"plan\": [...]}}")

    try:
        parsed = json.loads(response.content)
        plan = parsed.get("plan", [state["task_input"]])
    except (json.JSONDecodeError, AttributeError):
        plan = [state["task_input"]]

    logger.info(f"[CEO] Generated {len(plan)}-step plan")
    return {
        "plan": plan,
        "current_step_idx": 0,
        "messages": [AIMessage(content=f"[CEO] Plan created: {len(plan)} steps")],
    }


async def worker_node(state: ColonyState, db=None) -> dict:
    """
    WORKER (Claude Sonnet 4.6): Executes the current plan step.
    Checks each tool call against ActionAuthorization before executing.
    """
    plan = state.get("plan", [])
    idx = state.get("current_step_idx", 0)

    if idx >= len(plan):
        return {"status": "DONE"}

    current_step = plan[idx]
    logger.info(f"[WORKER] Executing step {idx + 1}/{len(plan)}: {current_step[:60]}...")

    # ── ActionAuthorization Check ─────────────────────────────────────────────
    # Check if this step requires human authorization before executing
    action_type = classify_action(
        tool_name=current_step,
        tool_input={"description": current_step},
    )

    if action_type and db:
        logger.warning(f"[WORKER] Step requires auth: {action_type}")
        auth_id = await create_auth_request(
            db=db,
            tenant_id=state["tenant_id"],
            run_id=state["run_id"],
            action_type=action_type,
            tool_name="worker_step",
            tool_input={"step": current_step},
            description=current_step,
        )
        return {
            "pending_auth_id": auth_id,
            "status": "AWAITING_AUTH",
            "messages": [AIMessage(content=f"[Worker] Auth required for: {current_step}")],
        }

    # ── Execute Step ──────────────────────────────────────────────────────────
    worker_llm = get_worker_llm()
    model = worker_llm.bind_tools(BUSINESS_TOOLS)
    
    response = await model.ainvoke([
        SystemMessage(content=f"You are a Worker Agent for Tenant {state['tenant_id']}. Use tools when needed."),
        HumanMessage(content=current_step)
    ])
    
    # ── Tool Execution Logic ──────────────────────────────────────────────
    result_text = response.content
    if response.tool_calls:
        logger.info(f"[WORKER] Executing {len(response.tool_calls)} tool calls")
        tool_outputs = []
        for tc in response.tool_calls:
            # Re-verify auth for each specific tool name within the call
            # (In case the CEO's step description was vague but the tool call is specific)
            tool_auth = classify_action(tc["name"], tc["args"])
            if tool_auth and db:
                logger.warning(f"[WORKER] Tool call '{tc['name']}' requires specific auth: {tool_auth}")
                # We reuse the same logic for simplicity
                auth_id = await create_auth_request(
                    db=db,
                    tenant_id=state["tenant_id"],
                    run_id=state["run_id"],
                    action_type=tool_auth,
                    tool_name=tc["name"],
                    tool_input=tc["args"],
                    description=f"Direct tool call: {tc['name']}"
                )
                return {
                    "pending_auth_id": auth_id,
                    "status": "AWAITING_AUTH",
                    "messages": [AIMessage(content=f"[Worker] Tool '{tc['name']}' requires manual approval.")],
                }

            # Execute the tool
            target_tool = next((t for t in BUSINESS_TOOLS if t.name == tc["name"]), None)
            if target_tool:
                # Inject tenant_id if tool accepts it
                args = tc["args"]
                if "tenant_id" in target_tool.args:
                    args["tenant_id"] = state["tenant_id"]
                
                tool_result = await target_tool.ainvoke(args)
                tool_outputs.append(f"Tool [{tc['name']}] Output: {tool_result}")
            else:
                tool_outputs.append(f"Error: Tool '{tc['name']}' not found.")
        
        result_text = (result_text or "") + "\n" + "\n".join(tool_outputs)

    # Track usage (Anthropic response includes usage metadata)
    usage = getattr(response, "usage_metadata", {}) or {}
    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)
    step_tokens = input_tokens + output_tokens
    step_cost = (input_tokens * 3.0 + output_tokens * 15.0) / 1_000_000

    worker_result = {
        "step": idx + 1,
        "step_description": current_step,
        "result": result_text,
        "model": settings.WORKER_MODEL,
        "tokens": step_tokens,
        "cost_usd": step_cost,
    }

    return {
        "worker_results": state.get("worker_results", []) + [worker_result],
        "current_step_idx": idx + 1,
        "total_cost_usd": state.get("total_cost_usd", 0) + step_cost,
        "total_tokens": state.get("total_tokens", 0) + step_tokens,
        "messages": [AIMessage(content=f"[Worker] Step {idx + 1} completed\n{result_text}")],
    }


async def aggregator_node(state: ColonyState) -> dict:
    """
    AGGREGATOR: Merges all worker results into a coherent final answer.
    """
    results = state.get("worker_results", [])
    logger.info(f"[AGGREGATOR] Merging {len(results)} worker results")

    summary_lines = []
    for r in results:
        summary_lines.append(f"Step {r['step']}: {r['result'][:200]}")

    final_output = "\n\n".join(summary_lines) if summary_lines else "Task completed."

    return {
        "status": "DONE",
        "messages": [AIMessage(content=f"[Aggregator] Final output:\n{final_output}")],
    }


async def memory_node(state: ColonyState, db=None) -> dict:
    """
    MEMORY (Gemini Flash-Lite with caching): Stores run summary as AgentMemory.
    """
    if not db:
        return {}

    results = state.get("worker_results", [])
    summary = f"Run {state['run_id']}: {state['task_input'][:100]}. Steps: {len(results)}."

    try:
        await db.agentmemory.create(
            data={
                "tenantId": state["tenant_id"],
                "summary": summary,
                "sourceRunId": state["run_id"],
            }
        )
        logger.info(f"[MEMORY] Stored memory for run={state['run_id']}")
    except Exception as e:
        logger.error(f"[MEMORY] Failed to store memory: {e}")

    return {"messages": [AIMessage(content="[Memory] Run stored in Agent Memory.")]}


# ── Routing Functions ─────────────────────────────────────────────────────────

def route_after_router(state: ColonyState) -> Literal["ceo", "worker", "memory", "aggregator"]:
    intent = state.get("intent", "plan")
    routing_map: dict[str, Literal["ceo", "worker", "memory", "aggregator"]] = {
        "plan": "ceo",
        "execute": "worker",
        "recall": "memory",
        "trivial": "aggregator",
    }
    # Cast ensures the returned str matches the expected Literal
    return routing_map.get(intent, "ceo")


def route_after_worker(state: ColonyState) -> Literal["worker", "aggregator"]:
    """Continue to next step or aggregate if done."""
    if state.get("status") == "AWAITING_AUTH":
        return "aggregator"  # LangGraph will interrupt here via interrupt_before
    idx = state.get("current_step_idx", 0)
    plan = state.get("plan", [])
    if idx < len(plan):
        return "worker"  # More steps to execute
    return "aggregator"


# ── Graph Assembly ────────────────────────────────────────────────────────────

def build_ceo_graph() -> StateGraph:
    """
    Assembles the full Colony.OS LangGraph StateGraph.
    Topology: router → ceo/worker/memory → aggregator → memory → END
    """
    graph = StateGraph(ColonyState)

    # Register nodes
    graph.add_node("router",     router_node)
    graph.add_node("ceo",        ceo_node)
    graph.add_node("worker",     worker_node)
    graph.add_node("aggregator", aggregator_node)
    graph.add_node("memory",     memory_node)

    # Entry point
    graph.add_edge(START, "router")

    # Router → dynamic routing
    graph.add_conditional_edges("router", route_after_router, {
        "ceo":        "ceo",
        "worker":     "worker",
        "memory":     "memory",
        "aggregator": "aggregator",
    })

    # CEO always delegates to worker
    graph.add_edge("ceo", "worker")

    # Worker → loop or aggregate
    graph.add_conditional_edges("worker", route_after_worker, {
        "worker":     "worker",
        "aggregator": "aggregator",
    })

    # Aggregator → memory → end
    graph.add_edge("aggregator", "memory")
    graph.add_edge("memory", END)

    # Checkpointer for state persistence (auth gate resume)
    checkpointer = MemorySaver()

    return graph.compile(
        checkpointer=checkpointer,
        interrupt_before=["worker"],  # Pause before worker if AWAITING_AUTH
    )


# Compiled graph (module-level singleton)
ceo_graph = build_ceo_graph()
