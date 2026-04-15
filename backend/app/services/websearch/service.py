from __future__ import annotations

import asyncio
from typing import Tuple

from app.core.config import settings
from app.schemas.chat import SourceItem
from app.services.llm.service import LLMService
from app.services.websearch.fetch import fetch_clean_text
from app.services.websearch.providers.serpapi import SerpApiClient
from app.services.websearch.providers.tavily import TavilyClient


class WebSearchService:
    def __init__(self) -> None:
        self.provider = settings.web_search_provider.strip().lower()
        self.max_results = settings.web_max_results
        self.timeout_s = settings.web_fetch_timeout_s
        self.llm = LLMService()
        self._client = None

    async def search_and_summarize(self, query: str) -> Tuple[str, list[SourceItem]]:
        client = self._get_client()
        raw = await client.search(query)
        results = self._normalize(raw)
        sources: list[SourceItem] = [
            SourceItem(kind="web", title=r.get("title"), url=r.get("url"), snippet=r.get("snippet")) for r in results
        ]

        urls = [r["url"] for r in results if r.get("url")]
        pages = await self._fetch_pages(urls[: min(3, len(urls))])

        context = ""
        if pages:
            context = await self._summarize_pages(query, pages)
        return context, sources

    def _get_client(self):
        if self._client is not None:
            return self._client
        if self.provider == "serpapi":
            if not settings.serpapi_api_key:
                raise ValueError("Missing SERPAPI_API_KEY (needed when WEB_SEARCH_PROVIDER=serpapi)")
            self._client = SerpApiClient(api_key=settings.serpapi_api_key, max_results=self.max_results)
        else:
            if not settings.tavily_api_key:
                raise ValueError("Missing TAVILY_API_KEY (needed when WEB_SEARCH_PROVIDER=tavily)")
            self._client = TavilyClient(api_key=settings.tavily_api_key, max_results=self.max_results)
        return self._client

    def _normalize(self, raw: list[dict]) -> list[dict]:
        norm: list[dict] = []
        for r in raw[: self.max_results]:
            if self.provider == "serpapi":
                norm.append({"title": r.get("title"), "url": r.get("link"), "snippet": r.get("snippet")})
            else:
                norm.append({"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content") or r.get("snippet")})
        return norm

    async def _fetch_pages(self, urls: list[str]) -> list[dict]:
        sem = asyncio.Semaphore(3)

        async def one(u: str) -> dict | None:
            try:
                async with sem:
                    txt = await fetch_clean_text(u, timeout_s=self.timeout_s)
                if not txt:
                    return None
                return {"url": u, "text": txt[:5000]}
            except Exception:  # noqa: BLE001
                return None

        pages = await asyncio.gather(*[one(u) for u in urls])
        return [p for p in pages if p]

    async def _summarize_pages(self, query: str, pages: list[dict]) -> str:
        blocks = []
        for p in pages:
            blocks.append(f"URL: {p['url']}\nTEXT:\n{p['text']}")
        prompt = (
            "Summarize the following web pages for the user query.\n"
            "Rules:\n"
            "- Prefer factual statements supported by the page text.\n"
            "- If sources disagree, explicitly say so.\n"
            "- Include key numbers/dates verbatim when present.\n\n"
            f"USER QUERY: {query}\n\n"
            "PAGES:\n"
            + "\n\n---\n\n".join(blocks)
        )
        # Keep concise: this is context fed into the main answer.
        return await self.llm.complete_structured_markdown(
            domain="general",
            safety_prefix="",
            chat_history=[],
            user_message=prompt,
            context_blocks=[],
        )
