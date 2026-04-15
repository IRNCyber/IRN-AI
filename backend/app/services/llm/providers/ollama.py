from __future__ import annotations

import json
from typing import AsyncIterator

import httpx

from app.services.llm.providers.base import ChatMessage


class OllamaProvider:
    def __init__(self, *, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.AsyncClient(timeout=60.0)

    async def complete(self, messages: list[ChatMessage]) -> str:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
        }
        r = await self._client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        return (data.get("message", {}).get("content") or "").strip()

    async def stream(self, messages: list[ChatMessage]) -> AsyncIterator[str]:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True,
        }
        async with self._client.stream("POST", url, json=payload) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if not line:
                    continue
                obj = json.loads(line)
                if "message" in obj and obj["message"].get("content"):
                    yield obj["message"]["content"]

    async def embed(self, texts: list[str]) -> list[list[float]]:
        url = f"{self.base_url}/api/embeddings"
        out: list[list[float]] = []
        for t in texts:
            r = await self._client.post(url, json={"model": self.model, "prompt": t})
            r.raise_for_status()
            data = r.json()
            emb = data.get("embedding")
            if not emb:
                raise RuntimeError("Ollama embeddings returned empty embedding")
            out.append(emb)
        return out

