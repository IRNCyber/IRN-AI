from __future__ import annotations

import httpx


class TavilyClient:
    def __init__(self, *, api_key: str, max_results: int) -> None:
        self.api_key = api_key
        self.max_results = max_results
        self._client = httpx.AsyncClient(timeout=30.0)

    async def search(self, query: str) -> list[dict]:
        r = await self._client.post(
            "https://api.tavily.com/search",
            json={"api_key": self.api_key, "query": query, "max_results": self.max_results, "include_answer": False},
        )
        r.raise_for_status()
        data = r.json()
        return data.get("results", [])

