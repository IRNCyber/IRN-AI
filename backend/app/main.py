from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.chat import router as chat_router
from app.api.routes.health import router as health_router
from app.api.routes.tools import router as tools_router
from app.core.config import settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title="IRN-AI Backend", version="1.0.0")

    allowed = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/", tags=["Root"])
    def root():
        return {
            "status": "ok",
            "service": "IRN-AI Backend",
            "version": "1.0.0"
        }

    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(tools_router)
    return app


app = create_app()
