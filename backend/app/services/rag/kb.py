from __future__ import annotations

import json
import os
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings
from app.services.llm.service import LLMService
from app.services.rag.text import chunk_text


class KnowledgeBase:
    def __init__(self) -> None:
        self.index_dir = Path(settings.rag_index_dir)
        self._llm = LLMService()

    def available(self) -> bool:
        return (self.index_dir / "index.faiss").exists() and (self.index_dir / "meta.jsonl").exists()

    async def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        if not self.available():
            return []

        index = faiss.read_index(str(self.index_dir / "index.faiss"))
        meta_path = self.index_dir / "meta.jsonl"
        meta: list[dict] = []
        with meta_path.open("r", encoding="utf-8") as f:
            for line in f:
                meta.append(json.loads(line))

        q_emb = await self._llm.embed([query])
        qv = np.array(q_emb, dtype="float32")
        faiss.normalize_L2(qv)
        _, idxs = index.search(qv, top_k)

        results: list[dict] = []
        for i in idxs[0]:
            if i < 0 or i >= len(meta):
                continue
            m = meta[i]
            snippet = m.get("text", "")
            results.append(
                {
                    "title": m.get("title") or os.path.basename(m.get("source", "") or "") or "Document",
                    "source": m.get("source"),
                    "snippet": snippet[:1200],
                }
            )
        return results


async def build_kb_from_docs(docs_dir: str, index_dir: str) -> None:
    docs_path = Path(docs_dir)
    out_dir = Path(index_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    llm = LLMService()
    texts: list[str] = []
    meta: list[dict] = []

    for p in docs_path.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() not in [".md", ".txt"]:
            continue
        raw = p.read_text(encoding="utf-8", errors="ignore")
        for c in chunk_text(raw, chunk_size=900, chunk_overlap=150):
            texts.append(c)
            meta.append({"source": str(p), "title": p.name, "text": c})

    if not texts:
        raise RuntimeError(f"No .md/.txt documents found under {docs_dir}")

    embeddings = await llm.embed(texts)
    X = np.array(embeddings, dtype="float32")
    faiss.normalize_L2(X)

    dim = X.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(X)

    faiss.write_index(index, str(out_dir / "index.faiss"))
    with (out_dir / "meta.jsonl").open("w", encoding="utf-8") as f:
        for m in meta:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")

