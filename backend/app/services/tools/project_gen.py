from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.services.llm.service import LLMService


@dataclass(frozen=True)
class GeneratedFile:
    path: str
    content: str


class ProjectGenerator:
    def __init__(self) -> None:
        self.llm = LLMService()

    async def generate_manifest(self, prompt: str) -> list[GeneratedFile]:
        sys_prompt = (
            "Return ONLY a valid JSON object with schema:\n"
            "{'files':[{'path':string,'content':string}]}\n"
            "Rules:\n"
            "- Include all needed config and README.\n"
            "- No placeholders like TODO.\n"
            "- Keep file paths relative and safe (no '..').\n"
        )
        out = await self.llm.complete_structured_markdown(
            domain="coding",
            safety_prefix="",
            chat_history=[],
            user_message=f"{sys_prompt}\n\nPROJECT REQUEST:\n{prompt}",
            context_blocks=[],
        )
        json_text = out.strip()
        if "```" in json_text:
            json_text = json_text.split("```")[1]
            json_text = json_text.replace("json", "", 1).strip()
            if "```" in json_text:
                json_text = json_text.split("```")[0].strip()
        import json  # noqa: WPS433

        obj = json.loads(json_text)
        files = []
        for f in obj.get("files", []):
            p = f.get("path", "")
            if not p or ".." in p or p.startswith(("/", "\\")):
                continue
            files.append(GeneratedFile(path=p, content=f.get("content", "")))
        return files

    def write_files(self, files: list[GeneratedFile]) -> str:
        if not settings.project_write_enabled:
            raise PermissionError("Project writing is disabled. Set PROJECT_WRITE_ENABLED=true to enable.")
        out_dir = Path(settings.generated_projects_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        existing = [p for p in out_dir.iterdir() if p.is_dir() and p.name.isdigit()]
        next_id = (max([int(p.name) for p in existing], default=0) + 1) if existing else 1
        run_dir = out_dir / str(next_id)
        run_dir.mkdir(parents=True, exist_ok=True)

        for f in files:
            dest = run_dir / f.path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(f.content, encoding="utf-8")
        return os.fspath(run_dir)

