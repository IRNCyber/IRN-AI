from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import ORJSONResponse

from app.schemas.tools import (
    ProjectGenRequest,
    ProjectGenResponse,
    PythonExecRequest,
    PythonExecResponse,
)
from app.services.tools.code_exec import run_python
from app.services.tools.project_gen import ProjectGenerator

router = APIRouter(prefix="/api", tags=["tools"])

_pg = ProjectGenerator()


@router.post("/tools/exec/python", response_model=PythonExecResponse)
async def exec_python(req: PythonExecRequest) -> ORJSONResponse:
    try:
        r = run_python(req.code, timeout_s=req.timeout_s)
        return ORJSONResponse(PythonExecResponse(**r.__dict__).model_dump())
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/generate/project", response_model=ProjectGenResponse)
async def generate_project(req: ProjectGenRequest) -> ORJSONResponse:
    try:
        files = await _pg.generate_manifest(req.prompt)
        written = None
        if req.write_to_disk:
            written = _pg.write_files(files)
        payload = ProjectGenResponse(
            files=[{"path": f.path, "content": f.content} for f in files],
            written_dir=written,
        )
        return ORJSONResponse(payload.model_dump())
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e

