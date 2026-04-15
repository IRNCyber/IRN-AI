from __future__ import annotations

from typing import AsyncIterator

from app.core.config import settings
from app.services.llm.providers.base import ChatMessage, LLMProvider
from app.services.llm.providers.ollama import OllamaProvider
from app.services.llm.providers.openai_provider import OpenAIProvider
from app.services.safety.prompts import SYSTEM_STYLE_PROMPT


class LLMService:
    def __init__(self) -> None:
        self.provider: LLMProvider = self._make_provider()

    def _make_provider(self) -> LLMProvider:
        prov = settings.llm_provider.strip().lower()
        if prov == "ollama":
            return OllamaProvider(base_url=settings.ollama_base_url, model=settings.ollama_model)
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            embed_model=settings.openai_embed_model,
        )

    def _build_messages(
        self,
        *,
        domain: str,
        safety_prefix: str,
        chat_history: list[dict],
        user_message: str,
        context_blocks: list[str],
    ) -> list[ChatMessage]:
        msgs: list[ChatMessage] = []
        msgs.append(ChatMessage(role="system", content=SYSTEM_STYLE_PROMPT.format(domain=domain)))
        if safety_prefix:
            msgs.append(ChatMessage(role="system", content=safety_prefix))
        if context_blocks:
            msgs.append(ChatMessage(role="system", content="\n\n".join(context_blocks)))
        for m in chat_history:
            msgs.append(ChatMessage(role=m["role"], content=m["content"]))
        msgs.append(ChatMessage(role="user", content=user_message))
        return msgs

    async def complete_structured_markdown(
        self,
        *,
        domain: str,
        safety_prefix: str,
        chat_history: list[dict],
        user_message: str,
        context_blocks: list[str],
    ) -> str:
        messages = self._build_messages(
            domain=domain,
            safety_prefix=safety_prefix,
            chat_history=chat_history,
            user_message=user_message,
            context_blocks=context_blocks,
        )
        return await self.provider.complete(messages)

    async def stream_markdown(
        self,
        *,
        domain: str,
        safety_prefix: str,
        chat_history: list[dict],
        user_message: str,
        context_blocks: list[str],
    ) -> AsyncIterator[str]:
        messages = self._build_messages(
            domain=domain,
            safety_prefix=safety_prefix,
            chat_history=chat_history,
            user_message=user_message,
            context_blocks=context_blocks,
        )
        async for c in self.provider.stream(messages):
            yield c

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return await self.provider.embed(texts)

