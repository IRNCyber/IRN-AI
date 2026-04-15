from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings
from app.services.llm.service import LLMService


class MemoryStore:
    def __init__(self) -> None:
        Path(os.path.dirname(settings.memory_db_path) or ".").mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(settings.memory_db_path, check_same_thread=False)
        self._init_db()
        self.llm = LLMService()

        self.lt_dir = Path(settings.memory_longterm_index_dir)
        self.lt_dir.mkdir(parents=True, exist_ok=True)

    def _init_db(self) -> None:
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                ts DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.conn.commit()

    def add_message(self, session_id: str, role: str, content: str) -> None:
        self.conn.execute(
            "INSERT INTO messages(session_id, role, content) VALUES(?,?,?)",
            (session_id, role, content),
        )
        self.conn.commit()

    def get_recent_messages(self, session_id: str, limit: int = 12) -> list[dict]:
        cur = self.conn.execute(
            "SELECT role, content FROM messages WHERE session_id=? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        )
        rows = list(reversed(cur.fetchall()))
        return [{"role": r[0], "content": r[1]} for r in rows]

    def kb_available(self) -> bool:
        return Path(settings.rag_index_dir, "index.faiss").exists()

    def _lt_index_path(self, session_id: str) -> Path:
        safe = "".join([c for c in session_id if c.isalnum() or c in ("-", "_")]) or "default"
        return self.lt_dir / f"{safe}.faiss"

    def _lt_meta_path(self, session_id: str) -> Path:
        safe = "".join([c for c in session_id if c.isalnum() or c in ("-", "_")]) or "default"
        return self.lt_dir / f"{safe}.jsonl"

    async def upsert_longterm(self, session_id: str, user_text: str, assistant_text: str) -> None:
        combined = f"User: {user_text}\nAssistant: {assistant_text}"
        emb = await self.llm.embed([combined])
        vec = np.array(emb, dtype="float32")
        faiss.normalize_L2(vec)

        idx_path = self._lt_index_path(session_id)
        meta_path = self._lt_meta_path(session_id)

        if idx_path.exists():
            index = faiss.read_index(str(idx_path))
        else:
            index = faiss.IndexFlatIP(vec.shape[1])

        index.add(vec)
        faiss.write_index(index, str(idx_path))

        with meta_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"text": combined}, ensure_ascii=False) + "\n")

    async def search_longterm(self, session_id: str, query: str, top_k: int = 4) -> list[str]:
        idx_path = self._lt_index_path(session_id)
        meta_path = self._lt_meta_path(session_id)
        if not idx_path.exists() or not meta_path.exists():
            return []

        index = faiss.read_index(str(idx_path))
        meta: list[str] = []
        with meta_path.open("r", encoding="utf-8") as f:
            for line in f:
                try:
                    meta.append(json.loads(line).get("text", ""))
                except Exception:  # noqa: BLE001
                    continue

        q_emb = await self.llm.embed([query])
        qv = np.array(q_emb, dtype="float32")
        faiss.normalize_L2(qv)
        _, idxs = index.search(qv, top_k)
        hits: list[str] = []
        for i in idxs[0]:
            if 0 <= i < len(meta):
                hits.append(meta[i][:1200])
        return hits

