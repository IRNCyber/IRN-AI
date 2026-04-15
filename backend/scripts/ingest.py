from __future__ import annotations

import argparse
import asyncio

from app.services.rag.kb import build_kb_from_docs


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build FAISS knowledge-base index from docs folder")
    p.add_argument("--docs-dir", required=True, help="Path to folder with .md/.txt documents")
    p.add_argument("--index-dir", required=True, help="Output index directory")
    return p.parse_args()


async def main() -> None:
    args = parse_args()
    await build_kb_from_docs(args.docs_dir, args.index_dir)
    print(f"Built index at {args.index_dir}")


if __name__ == "__main__":
    asyncio.run(main())

