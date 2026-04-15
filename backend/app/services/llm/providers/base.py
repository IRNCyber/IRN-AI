from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator, Literal, Protocol


Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


class LLMProvider(Protocol):
    async def complete(self, messages: list[ChatMessage]) -> str: ...

    async def stream(self, messages: list[ChatMessage]) -> AsyncIterator[str]: ...

    async def embed(self, texts: list[str]) -> list[list[float]]: ...

