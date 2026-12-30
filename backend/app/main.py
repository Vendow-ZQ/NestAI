"""NestAI Backend - FastAPI application."""

import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.jobs import router as jobs_router
from app.api.media import router as media_router
from app.api import memory_router, sessions_router, spaces_router, upload_router, users_router
from app.core.config import get_settings
from app.services.memory_service import init_db
from app.services.storage_service import get_storage_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[START] NestAI Backend Starting...")
    init_db()
    print("[OK] Database initialized")

    settings = get_settings()
    print(f"[OK] Environment: {settings.app_env}")

    print(f"[OK] Storage backend: {'supabase' if get_storage_service().use_supabase else 'local'}")

    yield

    print("[STOP] NestAI Backend Shutting down...")


def create_app() -> FastAPI:
    app = FastAPI(
        title="NestAI API",
        description="NestAI smart space intervention API",
        version="1.0.0",
        lifespan=lifespan,
    )

    settings = get_settings()
    origins = [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()] or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(sessions_router)
    app.include_router(upload_router)
    app.include_router(spaces_router)
    app.include_router(memory_router)
    app.include_router(users_router)
    app.include_router(media_router)
    app.include_router(jobs_router)

    @app.get("/")
    async def root():
        return {
            "name": "NestAI API",
            "version": "1.0.0",
            "status": "running",
            "docs": "/docs",
        }

    @app.get("/health")
    async def health_check():
        return {
            "status": "healthy",
            "timestamp": datetime.datetime.utcnow().isoformat(),
            "preview": bool(settings.preview_namespace),
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_env == "development",
        log_level="info",
    )
