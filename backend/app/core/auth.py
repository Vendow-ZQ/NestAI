"""A verified mailbox owns a profile. Store only digests of short-lived sessions."""
import hashlib
from datetime import datetime

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.services.memory_service import LoginSession, MemoryService, get_db


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def identity(request: Request, credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False)),
             db: Session = Depends(get_db)) -> str:
    login = db.get(LoginSession, digest(credentials.credentials)) if credentials else None
    if not login or login.expires_at <= datetime.utcnow():
        raise HTTPException(401, "Sign in required")
    uid = login.user_id
    request.state.login = login
    if request.query_params.get("userId", uid) != uid:
        raise HTTPException(403, "Wrong account")
    for param, lookup in (("session_id", MemoryService(db).get_session_memory),
                          ("space_id", MemoryService(db).get_space)):
        if param in request.path_params:
            item = lookup(request.path_params[param])
            if not item or item.user_id != uid:
                raise HTTPException(404, "Resource not found")
    return uid


def check_owner(uid, supplied):
    if supplied and supplied != uid:
        raise HTTPException(403, "Wrong account")
