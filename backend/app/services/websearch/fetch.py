from __future__ import annotations

import httpx
import trafilatura


async def fetch_clean_text(url: str, timeout_s: int) -> str:
    async with httpx.AsyncClient(timeout=timeout_s, follow_redirects=True) as client:
        r = await client.get(url, headers={"User-Agent": "IRN-AI/1.0"})
        r.raise_for_status()
        html = r.text
    extracted = trafilatura.extract(html, include_comments=False, include_tables=False)
    return (extracted or "").strip()

