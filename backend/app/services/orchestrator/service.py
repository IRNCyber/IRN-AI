from __future__ import annotations

from typing import AsyncIterator

from app.schemas.chat import ChatRequest, ChatResponse, SourceItem
from app.services.llm.service import LLMService
from app.services.memory.store import MemoryStore
from app.services.orchestrator.router import Router
from app.services.rag.kb import KnowledgeBase
from app.services.safety.guardrails import apply_domain_safety_prefix, postprocess_safety
from app.services.websearch.service import WebSearchService


class OrchestratorService:
    def __init__(self) -> None:
        self.router = Router()
        self.kb = KnowledgeBase()
        self.web = WebSearchService()
        self.llm = LLMService()
        self.memory = MemoryStore()

    async def run(self, req: ChatRequest) -> ChatResponse:
        decision = await self.router.decide(req, self.memory)
        memory_messages = self.memory.get_recent_messages(req.session_id, limit=12)

        sources: list[SourceItem] = []
        context_blocks: list[str] = []

        if decision.use_longterm_memory:
            mem_hits = await self.memory.search_longterm(req.session_id, req.message, top_k=4)
            for h in mem_hits:
                sources.append(SourceItem(kind="memory", title="Long-term memory", snippet=h))
            if mem_hits:
                context_blocks.append("Long-term memory (may be imperfect):\n" + "\n---\n".join(mem_hits))

        if decision.tool == "rag":
            rag = await self.kb.retrieve(req.message, top_k=decision.rag_top_k)
            for r in rag:
                sources.append(SourceItem(kind="rag", title=r.get("title"), url=r.get("source"), snippet=r.get("snippet")))
            if rag:
                context_blocks.append("Knowledge base snippets:\n" + "\n---\n".join([r["snippet"] for r in rag]))

        if decision.tool == "web":
            web_ctx, web_sources = await self.web.search_and_summarize(req.message)
            sources.extend(web_sources)
            if web_ctx:
                context_blocks.append("Web context:\n" + web_ctx)

        safety_prefix = apply_domain_safety_prefix(decision.domain)
        answer = await self.llm.complete_structured_markdown(
            domain=decision.domain,
            safety_prefix=safety_prefix,
            chat_history=memory_messages,
            user_message=req.message,
            context_blocks=context_blocks,
        )
        answer = postprocess_safety(decision.domain, answer)

        self.memory.add_message(req.session_id, role="user", content=req.message)
        self.memory.add_message(req.session_id, role="assistant", content=answer)
        await self.memory.upsert_longterm(req.session_id, req.message, answer)

        return ChatResponse(
            session_id=req.session_id,
            domain=decision.domain,
            tool_used=decision.tool,
            answer_markdown=answer,
            sources=sources,
        )

    async def run_stream(self, req: ChatRequest) -> AsyncIterator[dict]:
        decision = await self.router.decide(req, self.memory)
        yield {"type": "meta", "data": {"domain": decision.domain, "tool": decision.tool}}

        memory_messages = self.memory.get_recent_messages(req.session_id, limit=12)
        context_blocks: list[str] = []
        sources: list[SourceItem] = []

        if decision.use_longterm_memory:
            mem_hits = await self.memory.search_longterm(req.session_id, req.message, top_k=4)
            for h in mem_hits:
                sources.append(SourceItem(kind="memory", title="Long-term memory", snippet=h))
            if mem_hits:
                context_blocks.append("Long-term memory (may be imperfect):\n" + "\n---\n".join(mem_hits))

        if decision.tool == "rag":
            rag = await self.kb.retrieve(req.message, top_k=decision.rag_top_k)
            for r in rag:
                sources.append(SourceItem(kind="rag", title=r.get("title"), url=r.get("source"), snippet=r.get("snippet")))
            if rag:
                context_blocks.append("Knowledge base snippets:\n" + "\n---\n".join([r["snippet"] for r in rag]))

        if decision.tool == "web":
            web_ctx, web_sources = await self.web.search_and_summarize(req.message)
            sources.extend(web_sources)
            if web_ctx:
                context_blocks.append("Web context:\n" + web_ctx)

        safety_prefix = apply_domain_safety_prefix(decision.domain)

        full = ""
        async for chunk in self.llm.stream_markdown(
            domain=decision.domain,
            safety_prefix=safety_prefix,
            chat_history=memory_messages,
            user_message=req.message,
            context_blocks=context_blocks,
        ):
            full += chunk
            yield {"type": "delta", "data": {"text": chunk}}

        answer = postprocess_safety(decision.domain, full)

        self.memory.add_message(req.session_id, role="user", content=req.message)
        self.memory.add_message(req.session_id, role="assistant", content=answer)
        await self.memory.upsert_longterm(req.session_id, req.message, answer)

        yield {"type": "final", "data": {"answer_markdown": answer, "sources": [s.model_dump() for s in sources]}}

