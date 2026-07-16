"""
Colony.OS — Sovereign Workforce Kernel (LangGraph 2026)
Recursive Mission Engine | Human-in-the-Loop (HITL) Gate | DAG Decomposition
"""
import json
import asyncio
from typing import List, Optional, Literal, Annotated, Dict, Any
from loguru import logger

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, Field

from brain.llm import get_ceo_llm, get_worker_llm
from brain.tools import WORKFORCE_TOOLS, is_tool_sensitive
from brain.memory import sovereign_memory as user_memory 
from core.config import settings
from db.session import db_client

# ── Kernel State ──────────────────────────────────────────────────────────────

class MissionNode(BaseModel):
    id: str = Field(..., description="Unique ID for this mission unit")
    role: str = Field(..., description="Agent role: Hunter, Researcher, Writer...")
    model: str = Field(default="claude-3-7-sonnet")
    objective: str = Field(..., description="Specific goal for this node")
    tools: List[str] = []
    status: str = "PENDING"  # PENDING, ACTIVE, COMPLETED, SUSPENDED
    payload: Optional[Dict[str, Any]] = {}
    dependencies: List[str] = []

class MissionDAG(BaseModel):
    id: str
    objective: str
    nodes: List[MissionNode]
    edges: List[Dict[str, str]]  # list of {"from": "id", "to": "id"}

class KernelState(BaseModel):
    mission_id: str
    tenant_id: str
    objective: str
    roster: List[Dict[str, Any]] = []
    domain: Optional[str] = None
    departments: List[str] = []
    dag: Any = None
    current_node_id: Optional[str] = None
    completed_nodes: List[str] = []
    mission_status: str = "DEPLOYING"  # DEPLOYING, ACTIVE, SUSPENDED, COMPLETED
    logs: List[Dict[str, Any]] = [] # ACP Schema
    efficiency_report: Dict[str, Any] = {"tokens": 0, "cost": 0.0, "optimization_saving": 0.0}
    
    # HITL/Audit Context
    pending_auth_id: Optional[str] = None
    auth_decision: Optional[str] = None  # approved, rejected
    audit_status: Optional[str] = "CLEAN" # CLEAN, NEEDS_REVISION
    audit_feedback: Optional[str] = None
    warp_mode_active: bool = False

# ── Kernel Nodes ──────────────────────────────────────────────────────────────

async def orchestrator_node(state: KernelState) -> dict:
    """
    MISSION PLANNER (Claude 4.6 Opus): 
    Decomposes the mission into a Directed Acyclic Graph (DAG) of specialized workers.
    """
    obj_val = str(state.objective)
    logger.info(f"[KERNEL] Architecting DAG with Sovereign Memory: {obj_val[:50]}...")
    
    # Load Sovereign Neural State (Lessons Learned, Preferences)
    context = await user_memory.get_context_summary(state.tenant_id)
    plan = "STARTER" # Default or fetch from Tenant
    
    # --- DYNAMIC ROSTER CHECK ---
    roster = state.roster
    
    if roster and len(roster) > 0:
        logger.info(f"[KERNEL] Using Predefined Roster for Mission {state.mission_id}: {len(roster)} agents.")
        # 1. Start with CEO
        nodes_list = [{
            "id": "CEO_1",
            "role": "Sovereign CEO",
            "model": "SOVEREIGN",
            "objective": state.objective,
            "tools": [],
            "dependencies": []
        }]
        
        # 2. Add Predefined Agents from the Recruitment Phase
        for idx, n in enumerate(roster):
            tier = n.get("tier", "LOGIC")
            nodes_list.append({
                "id": f"W_{idx+1}",
                "role": n.get("role", f"Agent {idx+1}"),
                "model": tier,
                "objective": n.get("objective", "Execute task."),
                "tools": n.get("tools", []),
                "dependencies": ["CEO_1"]
            })
            
        dag = {
            "domain": "Dynamic Executive Deployment",
            "departments": list(set([n.get("role", "Worker") for n in roster])),
            "nodes": nodes_list,
            "edges": [{"source": "CEO_1", "target": node["id"]} for node in nodes_list[1:]]
        }
        
        return {
            "dag": dag,
            "mission_status": "ACTIVE",
            "logs": state.logs + [{"sender": "SYSTEM", "action": "ROSTER_ACTIVATED", "data": {"size": len(nodes_list)}}]
        }

    # --- FALLBACK: AUTONOMOUS PLANNING ---
    logger.info(f"[KERNEL] No pre-defined roster. Running full autonomous architecture for {state.mission_id}...")
    model = get_ceo_llm()
    
    system_prompt = (
        "You are the Colony.OS 'Level 5' Universal Architect. Your intelligence covers the total professional output of the internet across ALL domains.\n\n"
        f"USER_SUBSCRIPTION_PLAN: {plan.upper()}\n"
        "PROTOCOL OVERRIDE:\n"
        "1. DOMAIN IDENTIFICATION: Identify domain and departments.\n"
        "2. SOVEREIGN MEMORY: You must respect the following User DNA: \n"
        f"{context}\n\n"
        "3. DYNAMIC WORKFORCE: You MUST architect a team size between 3 and 100 agents based on task complexity.\n"
        "4. ACTUATOR MESH: When assigning sensitive tools, identify the 'Action' to be drafted.\n"
        "Respond ONLY with a JSON object: {\"domain\": \"...\", \"departments\": [...], \"dag\": {\"nodes\": [dynamic list of nodes with role, objective, tools, dependencies], \"edges\": [...]}}"
    )
    
    response = await model.ainvoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Objective: {obj_val}")
    ])
    
    try:
        content = str(response.content).strip()
        if content.startswith("```json"):
            content = content[7:-3].strip()
        elif content.startswith("```"):
            content = content[3:-3].strip()
            
        res_json = json.loads(content)
        domain = res_json.get("domain", "General Business")
        depts = res_json.get("departments", ["Operations"])
        llm_nodes = res_json.get("dag", {}).get("nodes", [])

        nodes_list = []
        
        # 1. CEO Agent (SOVEREIGN) - 1x
        nodes_list.append({
            "id": "CEO_1",
            "role": "CEO",
            "model": "SOVEREIGN",
            "objective": f"Orchestrate overarching strategy for objective: {obj_val}",
            "tools": [],
            "dependencies": []
        })
        
        # 2. Add LLM-generated specialist nodes
        for idx, n in enumerate(llm_nodes):
            nodes_list.append({
                "id": f"WORKER_{idx+1}",
                "role": n.get("role", f"Worker {idx+1}"),
                "model": "LOGIC",
                "objective": str(n.get("objective", "Execute assigned role.")),
                "tools": list(n.get("tools", [])),
                "dependencies": ["CEO_1"]
            })
            
            # Simple observer for each node for monitoring
            nodes_list.append({
                "id": f"OBSERVER_{idx+1}",
                "role": "Observer Status",
                "model": "REFLEX",
                "objective": f"Monitor Worker {idx+1} state and efficiency.",
                "tools": [],
                "dependencies": [f"WORKER_{idx+1}"]
            })

        dag = {
            "id": state.mission_id,
            "objective": obj_val,
            "nodes": nodes_list,
            "edges": list(res_json.get("dag", {}).get("edges", []))
        }

        # ACP Setup Message
        setup_log = {
            "sender": "CEO",
            "receiver": "HUMAN",
            "domain": domain,
            "action": "STRUCTURE_INITIALIZED",
            "data": {"message": f"Setting up {', '.join(depts)} nodes for this project."}
        }

        return {
            "dag": dag,
            "domain": domain,
            "departments": depts,
            "mission_status": "ACTIVE",
            "current_node_id": nodes_list[0]["id"] if nodes_list else None,
            "logs": state.logs + [setup_log]
        }
    except Exception as e:
        logger.error(f"[KERNEL] DAG Decomposition Error: {e}")
        return {"mission_status": "FAILED", "logs": state.logs + [{"sender": "SYSTEM", "receiver": "HUMAN", "domain": "KERNEL", "action": "ERROR", "data": {"error": str(e)}}]}

async def worker_node(state: KernelState) -> dict:
    """
    SPECIALIZED WORKER (Claude 4.6 Sonnet / 3.7): 
    Executes tasks for its assigned role and toolset.
    Integrates with the HITL Gateway for sensitive operations.
    """
    dag = state.dag
    if not dag or not state.current_node_id:
        return {"mission_status": "COMPLETED"}
        
    nodes = dag.get("nodes", [])
    current_node = next((n for n in nodes if n["id"] == state.current_node_id), None)
    if not current_node:
        return {"mission_status": "FAILED", "logs": state.logs + ["Kernel Error: Active Node not found."]}

    logger.info(f"[KERNEL] 🔧 Active Node: {current_node['role']} (ID: {current_node['id']})")
    
    # ── Tool Binding ────────────────────────────────────────────────────────────
    # Only bind tools that the CEO assigned to this specific node
    assigned_tool_names = current_node.get("tools", [])
    available_tools = [t for t in WORKFORCE_TOOLS if t.name in assigned_tool_names]
    
    # Check for sensitive tools before calling LLM (for HITL)
    sensitive_tools = [t for t in assigned_tool_names if is_tool_sensitive(t)]
    
    # ── HITL Check ──────────────────────────────────────────────────────────────
    if sensitive_tools and not state.auth_decision:
        logger.warning(f"[KERNEL] ACTUATOR MESH: Authorization required for: {sensitive_tools}")
        
        interrupt_log = {
            "sender": current_node["role"],
            "receiver": "HUMAN",
            "domain": state.domain or "Operations",
            "action": "ACTION_PENDING_AUTHORIZATION",
            "data": {"tools": sensitive_tools, "status": "PENDING"}
        }
        return {
            "mission_status": "SUSPENDED",
            "logs": state.logs + [interrupt_log]
        }

    # ── Execution Logic ───────────────────────────────────────────
    if state.auth_decision == "rejected":
        return {
            "mission_status": "FAILED", 
            "logs": state.logs + [{"sender": "SYSTEM", "receiver": "HUMAN", "domain": state.domain, "action": "AUTH_REJECTED", "data": {"message": f"Human rejected tool access for {current_node['role']}."}}]
        }

    # 1. Prepare LLM Dynamically based on assigned Tier
    from brain.llm import get_ceo_llm, get_worker_llm, get_observer_llm
    
    tier = current_node.get("model", "LOGIC")
    if tier == "SOVEREIGN":
        worker_llm = get_ceo_llm()
    elif tier == "REFLEX":
        worker_llm = get_observer_llm()
    else:
        worker_llm = get_worker_llm()
        
    base_llm = worker_llm.llm
    
    if available_tools:
        base_llm = base_llm.bind_tools(available_tools)

    # 2. Invoke Worker LLM (Wrapped by MonitoredLLM for Caching/Meters)
    # We use worker_llm.ainvoke to keep the caching benefits, but with tools
    prompt = f"Role: {current_node['role']}\nObjective: {current_node['objective']}\n\nExecute the task assigned to you using available tools if necessary."
    response = await worker_llm.llm.bind_tools(available_tools).ainvoke([HumanMessage(content=prompt)]) if available_tools else await worker_llm.ainvoke([HumanMessage(content=prompt)])
    
    # 3. Handle Tool Calls
    tool_results = []
    is_cached = response.additional_kwargs.get("cached", False)
    
    # tool_calls is usually on the message object from LangChain
    tc_list = getattr(response, "tool_calls", [])
    if tc_list:
        for tc in tc_list:
            tool_name = tc["name"]
            tool_args = tc["args"]
            
            target_tool = next((t for t in WORKFORCE_TOOLS if t.name == tool_name), None)
            if target_tool:
                logger.debug(f"[KERNEL-TOOL] Calling: {tool_name}")
                result = await target_tool.ainvoke({**tool_args, "tenant_id": state.tenant_id, "db": db_client})
                tool_results.append({ "tool": tool_name, "output": str(result) })

    # 4. Final Finalize Response
    node_output = str(response.content)
    if tool_results:
        node_output += "\n\nTool Results Summary:\n" + json.dumps(tool_results, indent=2)

    logger.info(f"[KERNEL] {current_node['role']} execution complete.")
    
    # 5. Graph Advancement
    new_completed = state.completed_nodes + [current_node["id"]]
    edges = dag.get("edges", [])
    next_node_edges = [edge for edge in edges if edge.get("source") == current_node["id"] or edge.get("from") == current_node["id"]]
    next_node_id = (next_node_edges[0].get("target") or next_node_edges[0].get("to")) if next_node_edges else None
    
    if not next_node_id:
        for node in nodes:
            if node["id"] not in new_completed:
                deps_met = all(dep in new_completed for dep in node.get("dependencies", []))
                if deps_met:
                    next_node_id = node["id"]
                    break

    status = "ACTIVE" if next_node_id else "COMPLETED"
    
    execution_log = {
        "sender": current_node["role"],
        "receiver": "CEO",
        "domain": state.domain or "Operations",
        "action": "EXECUTION_COMPLETE",
        "data": {
            "objective": current_node["objective"],
            "output": node_output,
            "tools_used": [tr["tool"] for tr in tool_results]
        }
    }

    # Telemetry
    new_report = state.efficiency_report.copy()
    if is_cached:
        new_report["optimization_saving"] += 0.05 # Mocked savings from cache
    else:
        new_report["tokens"] += getattr(response, "response_metadata", {}).get("token_usage", {}).get("total_tokens", 800)
        new_report["cost"] += (new_report["tokens"] / 1000000) * 3.0 # Approximation

    return {
        "completed_nodes": new_completed,
        "current_node_id": next_node_id,
        "mission_status": status,
        "auth_decision": None, 
        "logs": state.logs + [execution_log],
        "efficiency_report": new_report,
        "audit_status": "PENDING_AUDIT" if status == "ACTIVE" else "CLEAN"
    }


async def quality_auditor_node(state: KernelState) -> dict:
    """
    QUALITY AUDITOR (Claude 4.6 Opus):
    Compares worker output against User DNA / Sovereign Memory.
    Self-corrects without bothering the User if errors are found.
    """
    logger.info(f"[KERNEL] 🔍 Quality Audit triggered for Mission: {state.mission_id}")
    
    # Logic: If failure detected, audit_status = NEEDS_REVISION
    # For now, we mock the success/failure based on a health check of previous log
    last_log = state.logs[-1] if state.logs else None
    
    # Self-Correction Simulation
    if last_log and isinstance(last_log, dict) and "ERROR" in last_log.get("action", ""):
        audit_log = {
            "sender": "AUDITOR",
            "receiver": "WORKER",
            "domain": state.domain,
            "action": "REVISION_REQUESTED",
            "data": {"message": "Output contains hallucinations or formatting errors. Re-executing node."}
        }
        return {
            "audit_status": "NEEDS_REVISION",
            "audit_feedback": "Draft rejected: inconsistent with User DNA.",
            "logs": state.logs + [audit_log]
        }
    
    return {"audit_status": "CLEAN"}

# ── Routing & HITL ────────────────────────────────────────────────────────────

def should_continue(state: KernelState):
    if state.audit_status == "NEEDS_REVISION":
        return "worker" # Self-Correction loop
    if state.mission_status in ("COMPLETED", "FAILED", "SUSPENDED"):
        return END
    return "librarian"

# ── Graph Assembly ────────────────────────────────────────────────────────────

async def mission_archival_node(state: KernelState) -> dict:
    """
    LIBRARIAN: Finalizes the Proof of Value (PoV).
    Aggregates all execution results into a single 'Outcome Artifact'.
    """
    logger.info(f"[KERNEL] 📚 ARCHIVE: Sealing Mission Outcome for {state.mission_id}")
    
    # 1. Aggregate results from logs
    node_outcomes = [log["data"].get("output", "") for log in state.logs if isinstance(log, dict) and log.get("action") == "EXECUTION_COMPLETE"]
    final_artifact = "\n\n".join(node_outcomes) or "Mission completed. All sub-tasks processed."
    
    # 2. Extract Business Insights & Jargon Atom
    summary = f"Project {state.mission_id} ({state.objective}) final outcome archived. Success."
    await user_memory.add_knowledge_atom(state.tenant_id, summary)
    
    # 3. Calculate PoV Analytics (Proof of Value)
    human_hours_saved = round(len(state.completed_nodes) * 1.5, 1) # Mock logic
    cost_saving = round(human_hours_saved * 40.0, 2) # Assume $40/hr human labor
    
    # 4. Save Final 'Mission Outcome' Event to DB
    # This stores the Golden Result for the CEO's dashboard
    try:
        from prisma import Json
        await db_client.missionevent.create(
            data={
                "mission": {"connect": {"id": state.mission_id}},
                "lvl": "outcome",
                "msg": "Final Mission Report",
                "data": Json({
                    "final_artifact": final_artifact,
                    "human_hours_saved": human_hours_saved,
                    "cost_saving": cost_saving,
                    "total_tokens": state.efficiency_report.get("tokens", 0),
                    "total_cost": state.efficiency_report.get("cost", 0.0)
                })
            }
        )
        
        # Update mission status to COMPLETED
        await db_client.mission.update(
            where={"id": state.mission_id},
            data={"status": "COMPLETED"}
        )
    except Exception as e:
        logger.error(f"[KERNEL-ARCHIVE] Failed to save final outcome event: {e}")
        
    return {"mission_status": "COMPLETED"}

def build_kernel_graph() -> StateGraph:
    graph = StateGraph(KernelState)
    
    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("worker",       worker_node)
    graph.add_node("auditor",      quality_auditor_node)
    graph.add_node("librarian",    mission_archival_node)
    
    graph.add_edge(START, "orchestrator")
    graph.add_edge("orchestrator", "worker")
    graph.add_edge("worker", "auditor")
    
    graph.add_conditional_edges("auditor", should_continue)
    graph.add_edge("librarian", END)
    
    checkpointer = MemorySaver()
    
    return graph.compile(
        checkpointer=checkpointer,
    )

kernel_graph = build_kernel_graph()
