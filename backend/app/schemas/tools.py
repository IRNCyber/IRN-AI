from __future__ import annotations

from pydantic import BaseModel, Field


class PythonExecRequest(BaseModel):
    code: str = Field(..., min_length=1)
    timeout_s: int = Field(default=5, ge=1, le=20)


class PythonExecResponse(BaseModel):
    stdout: str
    stderr: str
    exit_code: int


class ProjectGenRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    write_to_disk: bool = False


class ProjectGenResponse(BaseModel):
    files: list[dict]
    written_dir: str | None = None

