"""Email verification through Supabase Auth, followed by a revocable NestAI session."""
import secrets
from datetime import datetime, timedelta

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import identity, digest
from app.core.config import get_settings
from app.services.memory_service import MemoryService, LoginSession, get_db

router = APIRouter(prefix="/api/users", tags=["users"])


class EmailRequest(BaseModel):
    email: str = Field(min_length=3, max_length=160, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LoginRequest(EmailRequest):
    displayName: str = Field(min_length=1, max_length=80)
    code: str = Field(pattern=r"^\d{6,10}$")


def auth_request(endpoint, payload):
    config = get_settings()
    key = config.supabase_publishable_key or config.supabase_service_role_key
    if not config.supabase_url or not key:
        raise HTTPException(503, "Configure Supabase Auth")
    try:
        response = httpx.post(f"{config.supabase_url.rstrip('/')}/auth/v1/{endpoint}",
                              headers={"apikey": key}, json=payload, timeout=15)
        if response.status_code == 429:
            raise HTTPException(429, "Please wait before retrying")
        if not response.is_success:
            raise HTTPException(400, "Email verification failed")
        return response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "Email provider unavailable")


def profile(user):
    return {"id": user.id, "displayName": user.display_name, "email": user.email,
            "avatarUrl": user.avatar_url or "", "profileSummary": user.profile_summary or ""}


@router.post("/code")
def send_code(req: EmailRequest):
    auth_request("otp", {"email": req.email.lower(), "create_user": True})
    return {"success": True, "data": {"sent": True}}


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    email = req.email.lower()
    result = auth_request("verify", {"email": email, "type": "email", "token": req.code})
    verified = result.get("user") or {}
    if not verified.get("email_confirmed_at") or (verified.get("email") or "").lower() != email:
        raise HTTPException(401, "Unverified email")
    return start_session(db, req.displayName, email)


def start_session(db: Session, display_name: str, email: str):
    user = MemoryService(db).upsert_user(display_name=display_name, email=email)
    token = secrets.token_urlsafe(32)
    db.query(LoginSession).filter_by(user_id=user.id).filter(LoginSession.expires_at <= datetime.utcnow()).delete()
    db.add(LoginSession(token_hash=digest(token), user_id=user.id,
                        expires_at=datetime.utcnow() + timedelta(hours=12)))
    db.commit()
    return {"success": True, "data": {**profile(user), "token": token}}


@router.post("/logout")
def logout(request: Request, uid: str = Depends(identity), db: Session = Depends(get_db)):
    db.delete(request.state.login)
    db.commit()
    return {"success": True, "data": {"signedOut": True}}


@router.get("/{user_id}")
def get_user(user_id: str, uid: str = Depends(identity), db: Session = Depends(get_db)):
    if uid != user_id:
        raise HTTPException(404, "User not found")
    return {"success": True, "data": profile(MemoryService(db).get_user(uid))}
