"""Run with .venv/bin/python local.py alongside Vite on 127.0.0.1:5197."""
import os

import uvicorn
from fastapi import Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.users import start_session
from app.core.config import get_settings
from app.main import create_app
from app.services.memory_service import get_db
from app.services.storage_service import get_storage_service


class LocalProfile(BaseModel):
    displayName: str = Field(default="Nobi", max_length=80)


def local_app():
    settings = get_settings()
    if (settings.app_env != "development" or settings.is_pull_request
            or settings.render_service_id or os.getenv("RENDER")
            or not settings.database_url.startswith("sqlite:///")
            or get_storage_service().use_supabase or settings.supabase_url):
        raise RuntimeError("Local login requires offline development with SQLite")

    app = create_app()

    @app.get("/api/dev/local-session")
    def available():
        return {"local": True}

    @app.post("/api/dev/local-session")
    def local_login(request: Request, profile: LocalProfile, db: Session = Depends(get_db)):
        if (not request.client or request.client.host not in {"127.0.0.1", "::1"}
                or request.headers.get("origin") != "http://127.0.0.1:5197"
                or request.url.hostname not in {"127.0.0.1", "localhost"}
                or "x-forwarded-for" in request.headers):
            raise HTTPException(403, "Local browser required")
        return start_session(db, profile.displayName.strip() or "Nobi", "local@nestai.invalid")

    return app


if __name__ == "__main__":
    uvicorn.run(local_app(), host="127.0.0.1", port=8000, proxy_headers=False)
