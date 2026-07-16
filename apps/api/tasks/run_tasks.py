"""Colony.OS — Celery Task: Execute a LangGraph Run"""
import asyncio
import json
from datetime import datetime

import redis
from loguru import logger

from core.celery_app import celery_app
from core.config import settings


def publish_event(r: redis.Redis, run_id: str, event_type: str, agent_tier: str, payload: dict):
    """Publish a run event to the Redis channel for WebSocket streaming."""
    r.publish(
        f"run:{run_id}",
        json.dumps({
            "event_type": event_type,
            "agent_tier": agent_tier,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
        }),
    )


@celery_app.task(name="tasks.run_tasks.execute_run", bind=True, max_retries=1)
def execute_run(self, run_id: str, tenant_id: str, task_input: str, agent_id: str):
    """
    Background Celery task that:
    1. Runs the LangGraph CEO Orchestrator
    2. Streams events via Redis pub/sub → WebSocket
    3. Persists final state to PostgreSQL
    """
    logger.info(f"[TASK] Starting run={run_id} tenant={tenant_id}")

    r = redis.from_url(settings.REDIS_URL)

    async def _run():
        from prisma import Prisma
        from brain.ceo_graph import ceo_graph
        from brain.state import ColonyState

        db = Prisma()
        await db.connect()

        try:
            # Update run status to RUNNING
            await db.run.update(
                where={"id": run_id},
                data={"status": "RUNNING", "startedAt": datetime.utcnow()},
            )
            publish_event(r, run_id, "run_started", "system", {"run_id": run_id})

            # Build initial state
            initial_state: ColonyState = {
                "tenant_id": tenant_id,
                "run_id": run_id,
                "messages": [],
                "task_input": task_input,
                "intent": None,
                "plan": [],
                "current_step_idx": 0,
                "worker_results": [],
                "pending_auth_id": None,
                "auth_decision": None,
                "total_cost_usd": 0.0,
                "total_tokens": 0,
                "status": "RUNNING",
                "error": None,
            }

            config = {"configurable": {"thread_id": run_id}}

            # ── Stream graph events ──────────────────────────────────────────
            async for event in ceo_graph.astream_events(initial_state, config=config, version="v2"):
                event_name = event.get("event", "")
                event_data = event.get("data", {})
                node = event.get("name", "unknown")

                # Map node names to agent tiers for War Room color coding
                tier_map = {
                    "router":     "router",
                    "ceo":        "ceo",
                    "worker":     "worker",
                    "memory":     "memory",
                    "aggregator": "system",
                }
                tier = tier_map.get(node, "system")

                if event_name == "on_chat_model_stream":
                    chunk = event_data.get("chunk", {})
                    content = getattr(chunk, "content", "")
                    if content:
                        publish_event(r, run_id, "stream_chunk", tier, {
                            "node": node,
                            "content": content,
                        })

                elif event_name == "on_chain_end":
                    output = event_data.get("output", {})
                    # Publish cost update if available
                    if "total_cost_usd" in output:
                        publish_event(r, run_id, "cost_update", "system", {
                            "total_cost_usd": output["total_cost_usd"],
                            "total_tokens":   output.get("total_tokens", 0),
                        })

                    # Check for auth required
                    if output.get("status") == "AWAITING_AUTH":
                        publish_event(r, run_id, "awaiting_auth", "system", {
                            "auth_id": output.get("pending_auth_id"),
                        })

            # ── Retrieve final state ─────────────────────────────────────────
            final_state = ceo_graph.get_state(config).values

            final_status = final_state.get("status", "DONE")
            cost = final_state.get("total_cost_usd", 0.0)
            tokens = final_state.get("total_tokens", 0)

            # Persist results
            await db.run.update(
                where={"id": run_id},
                data={
                    "status": final_status,
                    "finishedAt": datetime.utcnow(),
                    "costUsd": cost,
                    "tokensUsed": tokens,
                    "outputJson": {
                        "worker_results": final_state.get("worker_results", []),
                        "plan": final_state.get("plan", []),
                    },
                },
            )

            # Persist all messages as RunEvents
            for msg in final_state.get("messages", []):
                tier_map_msg = {"[CEO]": "ceo", "[Worker]": "worker", "[Router]": "router", "[Memory]": "memory"}
                content = getattr(msg, "content", str(msg))
                tier = next((v for k, v in tier_map_msg.items() if content.startswith(k)), "system")
                await db.runevent.create(data={
                    "runId": run_id,
                    "eventType": "message",
                    "agentTier": tier,
                    "payload": {"content": content},
                })

            publish_event(r, run_id, "run_complete", "system", {
                "status": final_status,
                "cost_usd": cost,
                "tokens": tokens,
            })
            logger.info(f"[TASK] Run {run_id} completed — ${cost:.6f}")

        except Exception as e:
            logger.error(f"[TASK] Run {run_id} FAILED: {e}")
            await db.run.update(
                where={"id": run_id},
                data={"status": "FAILED", "finishedAt": datetime.utcnow()},
            )
            publish_event(r, run_id, "run_failed", "system", {"error": str(e)})
            raise

        finally:
            await db.disconnect()
            r.close()

    asyncio.run(_run())
