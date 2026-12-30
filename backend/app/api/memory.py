"""Only explicit, user-editable notes are returned to the personal pages."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import identity
from app.services.memory_service import Journal, SavedAction, SessionMemoryModel, get_db

router = APIRouter(prefix="/api/memory", tags=["memory"])


class Note(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    text: str = Field(min_length=1, max_length=160)
    kind: Literal["daily", "keep", "works"]
    scope: str = Field(default="", max_length=120)


class Attempt(BaseModel):
    stage: Literal["trying", "later", "helped", "hard", "partial"]
    day: date
    asked: bool = False
    step: int = Field(default=0, ge=0, le=50)


class Notebook(BaseModel):
    revision: int = Field(default=0, ge=0)
    paused: bool = False
    notes: list[Note] = Field(default_factory=list, max_length=100)
    attempts: dict[str, Attempt] = Field(default_factory=dict, max_length=500)


@router.get("/long-term")
def read(uid: str = Depends(identity), db: Session = Depends(get_db)):
    row = db.get(Journal, uid)
    book = Notebook.model_validate_json(row.content) if row else Notebook()
    return {"success": True, "data": book}


@router.put("/long-term")
def save(book: Notebook, uid: str = Depends(identity), db: Session = Depends(get_db)):
    # A stale tab must never reintroduce a forgotten preference.
    if any(n.scope for n in book.notes):
        spaces = {s for s, in db.query(SessionMemoryModel.space_id).filter_by(user_id=uid)}
        if any(n.scope and n.scope not in spaces for n in book.notes):
            raise HTTPException(400, "Unknown space")
    owned = {i for i, in db.query(SavedAction.id).filter_by(user_id=uid)}
    book.attempts = {k: v for k, v in book.attempts.items() if k in owned}
    old = book.revision
    book.revision += 1
    content = book.model_dump_json()
    if old:
        changed = db.query(Journal).filter_by(user_id=uid, revision=old).update(
            {"revision": book.revision, "content": content})
        if not changed:
            raise HTTPException(409, "Reload your notebook")
    else:
        db.add(Journal(user_id=uid, revision=1, content=content))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Reload your notebook")
    return {"success": True, "data": book}
