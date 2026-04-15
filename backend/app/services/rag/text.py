from __future__ import annotations


def chunk_text(text: str, *, chunk_size: int = 900, chunk_overlap: int = 150) -> list[str]:
    text = (text or "").replace("\r\n", "\n")
    if not text.strip():
        return []
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be < chunk_size")

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = end - chunk_overlap
    return chunks

