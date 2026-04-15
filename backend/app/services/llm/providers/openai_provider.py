from __future__ import annotations

from typing import AsyncIterator

from openai import AsyncOpenAI

from app.services.llm.providers.base import ChatMessage


class OpenAIProvider:
    def __init__(self, *, api_key: str | None, model: str, embed_model: str) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required for LLM_PROVIDER=openai")
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.embed_model = embed_model

    async def complete(self, messages: list[ChatMessage]) -> str:
        resp = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=0.2,
        )
        return (resp.choices[0].message.content or "").strip()

    async def stream(self, messages: list[ChatMessage]) -> AsyncIterator[str]:
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=0.2,
            stream=True,
        )
        async for evt in stream:
            for ch in evt.choices:
                if ch.delta and ch.delta.content:
                    yield ch.delta.content

    async def embed(self, texts: list[str]) -> list[list[float]]:
        resp = await self.client.embeddings.create(model=self.embed_model, input=texts)
        return [d.embedding for d in resp.data]

