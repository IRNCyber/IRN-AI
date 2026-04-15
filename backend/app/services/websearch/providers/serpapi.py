from __future__ import annotations

import httpx


class SerpApiClient:
    def __init__(self, *, api_key: str, max_results: int) -> None:
        self.api_key = api_key
        self.max_results = max_results
        self._client = httpx.AsyncClient(timeout=30.0)

    async def search(self, query: str) -> list[dict]:
        r = await self._client.get(
            "https://serpapi.com/search.json",
            params={"engine": "google", "q": query, "api_key": self.api_key, "num": self.max_results},
        )
        r.raise_for_status()
        data = r.json()
        return data.get("organic_results", [])[: self.max_results]

