"""
Colony.OS — Sovereign Neural State (2026)
Multi-Tenant Persistent Memory | Neural Jargon Extraction | Enterprise-Grade Context
Replaces local JSON storage with Production Database Persistence (AgentMemory Table).
"""
import json
from typing import Dict, Any, List, Optional
from loguru import logger
from db.session import db_client

class SovereignMemory:
    """
    The 'Persistent Brain' for a Tenant. 
    It stores preferences, writing DNA, and mission-learnt context.
    """

    async def get_context_summary(self, tenant_id: str) -> str:
        """
        Retrieves the most recent knowledge atoms for a specific tenant.
        This is injected into the Kernel's System Prompts.
        """
        try:
            # Fetch the most recent 15 knowledge atoms
            memories = await db_client.agentmemory.find_many(
                where={"tenantId": tenant_id},
                order={"createdAt": "desc"},
                take=15
            )
            
            if not memories:
                return "No historical context available. This is a fresh project."

            knowledge_blocks = [m.content for m in memories]
            summary = "\n- ".join(knowledge_blocks)
            return f"Known Business Context (Tenant {tenant_id}):\n- {summary}"
        except Exception as e:
            logger.error(f"[SOV-MEMORY] Failed to retrieve context: {e}")
            return "Context retrieval engine suspended. Proceeding with general logic."

    async def add_knowledge_atom(self, tenant_id: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Persistently stores a new atom of knowledge learnt from a mission.
        """
        if not content:
            return

        try:
            logger.info(f"[SOV-MEMORY] Storing Neural Atom for Tenant: {tenant_id}")
            await db_client.agentmemory.create(
                data={
                    "tenantId": tenant_id,
                    "content": content,
                    "metadata": json.dumps(metadata or {})
                }
            )
        except Exception as e:
            logger.error(f"[SOV-MEMORY] Knowledge storage failure: {e}")

    async def update_tenant_preference(self, tenant_id: str, key: str, value: str):
        """
        Updates specific 'DNA' preferences like writing tone or constraints.
        """
        # We store preferences as a special type of knowledge atom or in the Tenant config
        pref_content = f"PREFERENCE: {key}={value}"
        await self.add_knowledge_atom(tenant_id, pref_content, {"type": "preference", "key": key})

# Pre-instantiated for kernel use
sovereign_memory = SovereignMemory()
