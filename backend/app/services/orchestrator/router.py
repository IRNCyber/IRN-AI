from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.chat import ChatRequest
from app.core.config import settings
from app.services.memory.store import MemoryStore


@dataclass(frozen=True)
class RouteDecision:
    domain: str  # legal|medical|coding|general
    tool: str  # llm|rag|web
    rag_top_k: int = 5
    use_longterm_memory: bool = True


class Router:
    def __init__(self) -> None:
        self.legal_kw = [
            "contract",
            "lawsuit",
            "liability",
            "terms",
            "nda",
            "employment law",
            "llc",
            "incorporate",
            "copyright",
            "trademark",
            "jurisdiction",
            "statute",
            "legal",
        ]
        self.med_kw = [
            "symptom",
            "diagnosis",
            "treatment",
            "dose",
            "mg",
            "side effect",
            "fever",
            "pain",
            "rash",
            "blood pressure",
            "diabetes",
            "medical",
        ]
        self.code_kw = [
            "bug",
            "stack trace",
            "compile",
            "typescript",
            "python",
            "java",
            "rust",
            "react",
            "next.js",
            "docker",
            "kubernetes",
            "ci/cd",
            "api",
            "database",
            "sql",
            "leetcode",
        ]

    async def decide(self, req: ChatRequest, memory: MemoryStore) -> RouteDecision:
        msg = req.message.strip().lower()

        domain = (req.force_domain or "").strip().lower() or self._classify_domain(msg)
        tool = (req.force_tool or "").strip().lower() or self._select_tool(msg)

        if tool == "rag" and not memory.kb_available():
            tool = "llm"
        return RouteDecision(domain=domain, tool=tool, rag_top_k=settings.rag_top_k, use_longterm_memory=True)

    def _classify_domain(self, msg: str) -> str:
        if any(k in msg for k in self.legal_kw):
            return "legal"
        if any(k in msg for k in self.med_kw):
            return "medical"
        if any(k in msg for k in self.code_kw) or re.search(r"```|error:|exception|traceback", msg):
            return "coding"
        return "general"

    def _select_tool(self, msg: str) -> str:
        if any(x in msg for x in ["latest", "today", "current", "news", "price", "release", "as of"]):
            return "web"
        if any(x in msg for x in ["in our docs", "from the knowledge base", "kb:", "policy:", "handbook"]):
            return "rag"
        return "llm"
