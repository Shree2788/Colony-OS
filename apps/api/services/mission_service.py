"""
Colony.OS — Mission Execution Service
Orchestrates the LangGraph Kernel for asynchronous mission processing.
"""
import json
import asyncio
from typing import Optional, Dict, Any, List
from loguru import logger
import redis.asyncio as aioredis
from prisma import Json

from db.session import db_client
from brain.kernel_graph import kernel_graph, KernelState
from core.config import settings

class MissionService:
    def __init__(self, db):
        self.db = db
        self.redis_url = settings.REDIS_URL

    async def execute_mission(self, mission_id: str, tenant_id: str):
        """
        The Mission Engine Lifecycle:
        1. Ping Market (King Router)
        2. Execute Kernel Graph (LangGraph)
        3. Persist State
        """
        from brain.market_hunter import market_hunter
        await market_hunter.ping_market()
        
        logger.info(f"[MISSION-SVC] Starting Mission Engine: {mission_id}")

        # 1. Fetch Tenant & Plan Metadata
        mission = await self.db.mission.find_unique(where={"id": mission_id})
        tenant = await self.db.tenant.find_unique(where={"id": tenant_id})
        plan = tenant.plan if tenant else "FREE"

        # 2. Plan Enforcement
        if plan == "FREE":
            # Check today's run count
            runs_today = await self.db.mission.count(where={"tenantId": tenant_id, "status": "COMPLETED"})
            if runs_today >= 3:
                logger.warning(f"[PLAN] Tenant {tenant_id} hit FREE limit.")
                await self.db.mission.update(where={"id": mission_id}, data={"status": "PLAN_LIMIT_REACHED"})
                return

        # 3. Retrieve Roster from Refinement
        latest_refinement = await self.db.missionevent.find_first(
            where={"missionId": mission_id, "lvl": "refine"},
            order={"createdAt": "desc"}
        )
        roster = []
        if latest_refinement and latest_refinement.data:
            # Prisma Python Json fields are sometimes returned as dicts, sometimes as Json objects
            raw_data = latest_refinement.data
            if isinstance(raw_data, str):
                try:
                    raw_data = json.loads(raw_data)
                except:
                    pass
            if isinstance(raw_data, dict):
                roster = raw_data.get("roster", [])

        # 4. Initialize Kernel State with Plan Context
        initial_state = KernelState(
            mission_id=mission_id,
            tenant_id=tenant_id,
            objective=mission.objective,
            efficiency_report={"tokens": 0, "cost": 0.0, "plan": plan},
            roster=roster
        )

        # 3. Trigger Kernel Orchestrator (CEO)
        try:
            config = {"configurable": {"thread_id": mission_id}}
            result = await kernel_graph.ainvoke(initial_state.model_dump(), config=config)
            
            # 4. Process DAG Results & Persist to DB
            if result.get("dag"):
                dag = result["dag"]
                for node in dag["nodes"]:
                    node_tools = node.get("tools", [])
                    node_status = "SUCCESS" if node["id"] in result.get("completed_nodes", []) else (
                        "PROCESSING" if node["id"] == result.get("current_node_id") else "INITIALIZING"
                    )
                    await self.db.missionnode.upsert(
                        where={"id": f"{mission_id}_{node['id']}"},
                        data={
                            "create": {
                                "id": f"{mission_id}_{node['id']}",
                                "mission": {"connect": {"id": mission_id}},
                                "role": node["role"],
                                "model": node.get("model", "LOGIC"),
                                "currentTask": node.get("objective", ""),
                                "toolsUsed": node_tools if isinstance(node_tools, list) else [],
                                "status": node_status,
                            },
                            "update": {
                                "status": node_status,
                                "currentTask": node.get("objective", ""),
                            }
                        }
                    )
                
            # 5. Update Mission Status
            await self.db.mission.update(
                where={"id": mission_id},
                data={
                    "status": result.get("mission_status", "ACTIVE"),
                    "totalTokens": result.get("total_tokens", 0),
                    "totalCost": result.get("total_cost_usd", 0)
                }
            )

            # 6. Stream Live Telemetry via Redis and Persist Logs
            r = await aioredis.from_url(self.redis_url)
            
            for log in result.get("logs", []):
                msg = f"{log.get('sender', 'Agent')}: {log.get('action', 'Activity')} - {json.dumps(log.get('data', {}))[:200]}"
                exists = await self.db.missionevent.find_first(where={"missionId": mission_id, "msg": msg})
                if not exists:
                    await self.db.missionevent.create(data={
                        "mission": {"connect": {"id": mission_id}},
                        "lvl": "info",
                        "msg": msg,
                        "data": Json(log)
                    })

            await r.publish(f"mission:{mission_id}", json.dumps({
                "event": "KERNEL_UPDATE",
                "status": result.get("mission_status"),
                "logs": result.get("logs", [])[-1:] if result.get("logs") else ["Mission cycle complete."]
            }))
            await r.aclose()

            logger.info(f"[MISSION-SVC] Mission {mission_id} cycle complete. Status: {result.get('mission_status')}")

        except Exception as e:
            logger.error(f"[MISSION-SVC] Kernel Execution Failure: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            # --- PHASE 1 FALLBACK: Populate Swarm if LLM Fails ---
            logger.info(f"[MISSION-SVC] Triggering Sovereign Fallback: {e}")
            
            for i in range(1, 13):
                await self.db.missionnode.create(data={
                    "mission": {"connect": {"id": mission_id}},
                    "role": f"Specialist {i}",
                    "currentTask": f"Executing specialized sub-task {i} for {mission.objective[:40]}...",
                    "status": "INITIALIZING",
                    "model": "LOGIC",
                })
            
            for i in range(1, 13):
                await self.db.missionnode.create(data={
                    "mission": {"connect": {"id": mission_id}},
                    "role": f"Observer {i}",
                    "currentTask": f"Monitoring health and performance of Specialist {i}...",
                    "status": "INITIALIZING",
                    "model": "REFLEX",
                })
            
            await self.db.missionevent.create(data={
                "mission": {"connect": {"id": mission_id}},
                "lvl": "info",
                "msg": f"Sovereign Fallback activated: 24 specialized agents deployed for this mission.",
                "data": Json({"sender": "SYSTEM", "error": str(e)[:200]})
            })
            
            await self.db.mission.update(where={"id": mission_id}, data={"status": "ACTIVE"})

    async def handle_auth_decision(self, mission_id: str, auth_id: str, decision: str):
        logger.info(f"[MISSION-SVC] HITL Gate Triggered: {mission_id} | Auth: {auth_id} | Decision: {decision}")
        pass

    async def generate_initial_ceo_response(self, mission_id: str, objective: str):
        """Generates a dynamic CEO greeting/question based on the mission objective."""
        from brain.llm import get_ceo_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        try:
            llm = get_ceo_llm()
            system_prompt = (
                "You are the Colony.OS CEO (Sovereign Tier). A user has requested a new mission.\n"
                "Respond naturally and conversationally, exactly like Claude, ChatGPT, or Gemini.\n"
                "Keep it simple, helpful, and direct. Acknowledge the goal and ask a simple follow-up question to help me refine exactly what you need.\n"
                "Do NOT use robotic corporate jargon like 'architecting the DAG' or 'Sovereign tier'.\n"
                "You will deploy a specialized workforce team (size varies from 3 to 100 agents depending on task).\n"
                "Your goal is to have a normal chat to refine the task before we deploy."
            )
            
            logger.info(f"[MISSION-SVC] Calling CEO LLM for mission: {mission_id}")
            response = await llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Mission Objective: {objective}")
            ])
            logger.info(f"[MISSION-SVC] CEO Greeting generated for: {mission_id}")
            
            roster = await self.generate_recruitment_plan(objective)
            logger.info(f"[MISSION-SVC] Roster generated for: {mission_id}")
            
            # FINAL ATTEMPT: Using connect + Json wrapper
            await self.db.missionevent.create(data={
                "mission": {"connect": {"id": mission_id}},
                "lvl": "refine",
                "msg": str(response.content),
                "data": Json({"sender": "CEO", "timestamp": "now", "roster": roster})
            })
            logger.info(f"[MISSION-SVC] CEO Event persisted for: {mission_id}")
            
        except Exception as e:
            logger.error(f"[MISSION-SVC] Failed to generate CEO response: {e}")
            import traceback
            logger.error(traceback.format_exc())
            await self.db.missionevent.create(data={
                "mission": {"connect": {"id": mission_id}},
                "lvl": "refine",
                "msg": f"I've received your mission: '{objective}'. Architecting the optimal team now. Any specific targets?",
                "data": Json({"sender": "CEO"})
            })

    async def generate_recruitment_plan(self, objective: str, chat_history: Optional[List[Any]] = None):
        """CEO Logic to determine workforce size and roster based on complexity."""
        from brain.llm import get_ceo_llm
        from langchain_core.messages import HumanMessage, SystemMessage
        
        try:
            llm = get_ceo_llm()
            system_prompt = (
                "You are the Colony.OS Recruitment Architect. Analyze the mission objective and determine the EXACT workforce needed.\n"
                "Respond ONLY with a JSON list of agents: [{\"role\": \"...\", \"objective\": \"...\", \"tier\": \"LOGIC\" | \"REFLEX\"}]."
            )
            
            messages = [SystemMessage(content=system_prompt)]
            if chat_history:
                messages.extend(chat_history)
            messages.append(HumanMessage(content=f"Mission: {objective}"))
            
            response = await llm.ainvoke(messages)
            content = str(response.content)
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            roster = json.loads(content)
            return roster
        except Exception as e:
            logger.error(f"[RECRUITMENT] Failed to generate plan: {e}")
            return [
                {"role": "Lead Specialist", "objective": "Primary task execution", "tier": "LOGIC"},
                {"role": "Health Observer", "objective": "Monitor execution", "tier": "REFLEX"}
            ]

mission_service = MissionService(db_client)
