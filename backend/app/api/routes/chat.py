from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import ORJSONResponse, StreamingResponse

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.orchestrator.service import OrchestratorService

router = APIRouter(prefix="/api", tags=["chat"])

_orchestrator = OrchestratorService()


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ORJSONResponse:
    try:
        out = await _orchestrator.run(req)
        return ORJSONResponse(out.model_dump())
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    async def event_iter() -> AsyncIterator[bytes]:
        try:
            async for evt in _orchestrator.run_stream(req):
                yield f"event: {evt['type']}\n".encode("utf-8")
                yield f"data: {json.dumps(evt['data'], ensure_ascii=False)}\n\n".encode("utf-8")
        except asyncio.CancelledError:
            return
        except Exception as e:  # noqa: BLE001
            yield b"event: error\n"
            yield f"data: {json.dumps({'message': str(e)})}\n\n".encode("utf-8")

    return StreamingResponse(event_iter(), media_type="text/event-stream")

