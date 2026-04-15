from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", description="Client-provided session identifier")
    message: str = Field(..., min_length=1)

    force_domain: str | None = Field(default=None, description="legal|medical|coding|general")
    force_tool: str | None = Field(default=None, description="llm|rag|web")


class SourceItem(BaseModel):
    kind: str  # rag|web|memory
    title: str | None = None
    url: str | None = None
    snippet: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    domain: str
    tool_used: str
    answer_markdown: str
    sources: list[SourceItem] = Field(default_factory=list)

