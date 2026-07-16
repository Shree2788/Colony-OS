"""
Colony.OS — Intelligence Service
Handles external data gathering (Web Search) and summarization.
"""
from typing import List, Dict
import httpx
from loguru import logger
from core.config import settings

class IntelligenceService:
    def __init__(self):
        # We'll use a mocked search for dev if no TAVILY_API_KEY is found
        self.tavily_key = getattr(settings, "TAVILY_API_KEY", None)

    async def search_web(self, query: str) -> List[Dict[str, str]]:
        """
        Performs a web search to gather external context.
        """
        logger.info(f"[INTEL] Searching for: '{query}'")
        
        if not self.tavily_key:
            # High-quality mock results for demonstration
            return [
                {
                    "title": f"Recent trends in {query}",
                    "url": "https://intelligence.colony.os/reports/1",
                    "content": f"Synthesized research on {query}: Industrial adoption of Multi-Agent systems is rising by 40% YoY. Key players include Colony.OS and enterprise orchestrators."
                },
                {
                    "title": f"Market Analysis: {query}",
                    "url": "https://intelligence.colony.os/reports/2",
                    "content": f"Financial impact of {query} integration shows a 3.2x ROI on average within the first 6 months of deployment in medium-sized enterprises."
                }
            ]

        # Real Tavily implementation if key exists
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": self.tavily_key,
                        "query": query,
                        "search_depth": "advanced",
                        "max_results": 3
                    }
                )
                data = resp.json()
                return data.get("results", [])
            except Exception as e:
                logger.error(f"[INTEL] Search failed: {e}")
                return []

intelligence_service = IntelligenceService()
