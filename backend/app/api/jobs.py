"""Durable request state. The sync worker uses its own DB session off the event loop."""
import json
import logging
from datetime import datetime, timedelta
from typing import Literal
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.media import owned_uploads
from app.core.auth import identity
from app.core.config import get_settings
from app.core.levels import level_label
from app.services.memory_service import (
    GenerationJob, LongTermMemoryModel, MemoryService, SavedAction, SessionLocal, UploadedImage, get_db,
)
from app.services.workflow_service import get_workflow_service

router = APIRouter(prefix="/api/sessions/{session_id}", dependencies=[Depends(identity)])
Level = Literal["low_budget", "standard_budget", "sufficient_budget"]
PROGRESS = {"partial": "部分做到", "completed": "完全做到", "not_started": "尚未开始", "abandoned": "已放弃"}
TIMEOUT = timedelta(minutes=15)


class Feedback(BaseModel):
    selected_level: Level
    progress: Literal["partial", "completed", "not_started", "abandoned"]
    user_feeling: str = Field(max_length=4000)
    after_images: list[str] = Field(default_factory=list, max_length=3)
    unfinished_steps: list[str] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def consistent(self):
        if self.progress == "completed" and self.unfinished_steps:
            raise ValueError("Unfinished steps cannot be marked complete")
        return self


class ImageRequest(BaseModel):
    level: Level
    tabs: list[Literal["render1", "render2", "axonometric"]] = Field(min_length=1, max_length=3)


def expire(db, job):
    if job and job.status == "running" and job.updated_at < datetime.utcnow() - TIMEOUT:
        db.query(GenerationJob).filter_by(id=job.id, status="running").update(
            {"status": "failed", "active_key": None})
        db.commit()


def describe(job):
    return {"success": True, "data": {"jobId": job.id, "status": job.status, "kind": job.kind}}


def enqueue(db, tasks, sid, kind, payload):
    memory = MemoryService(db).get_session_memory(sid)
    level = payload.get("selected_level") or payload.get("level")
    if not isinstance(json.loads(memory.intervention_plan or "{}").get(level), dict):
        raise HTTPException(400, "Missing plan")
    if kind == "image":
        owned_uploads(db, memory.user_id, json.loads(memory.space_analysis or "{}").get("images") or [])
    key = f"{sid}:{kind}"
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    active = db.query(GenerationJob).filter_by(active_key=key).first()
    expire(db, active)
    if active and active.status == "running":
        if active.payload != encoded:
            raise HTTPException(409, "Another generation is running")
        return describe(active)

    if kind == "letter":
        previous = json.loads(memory.feedback or "{}").get("feedback_id")
        prior = db.get(GenerationJob, previous) if previous else None
        if prior and prior.session_id == sid and prior.payload == encoded and prior.status == "done":
            return describe(prior)

    job = GenerationJob(id=uuid4().hex, session_id=sid, kind=kind, payload=encoded,
                        active_key=key, status="running")
    if kind == "letter":
        memory.feedback = json.dumps({**payload, "feedback_id": job.id}, ensure_ascii=False)
        memory.letter_content = ""
        memory.status = "feedback_done"
        action = db.get(SavedAction, f"next-{sid}-{level}")
        if action:
            action.progress = payload["progress"]
    db.add(job)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        winner = db.query(GenerationJob).filter_by(active_key=key).first()
        if winner and winner.payload == encoded:
            return describe(winner)
        raise HTTPException(409, "Generation already submitted")
    tasks.add_task(run_job, job.id)
    return describe(job)


@router.post("/feedback", status_code=202)
def submit_feedback(session_id: str, req: Feedback, tasks: BackgroundTasks,
                    uid: str = Depends(identity), db: Session = Depends(get_db)):
    owned_uploads(db, uid, req.after_images)
    return enqueue(db, tasks, session_id, "letter", {
        **req.model_dump(), "completion_status": PROGRESS[req.progress],
        "selected_level_label": level_label(req.selected_level),
    })


@router.post("/generate-images", status_code=202)
def generate_images(session_id: str, req: ImageRequest, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return enqueue(db, tasks, session_id, "image", req.model_dump())


@router.get("/jobs/{job_id}")
def get_job(session_id: str, job_id: str, db: Session = Depends(get_db)):
    job = db.get(GenerationJob, job_id)
    if not job or job.session_id != session_id:
        raise HTTPException(404)
    expire(db, job)
    return describe(job)


def run_job(job_id):
    with SessionLocal() as db:
        try:
            job = db.get(GenerationJob, job_id)
            if not job or job.status != "running":
                return
            payload = json.loads(job.payload)
            sid, kind = job.session_id, job.kind
            service = MemoryService(db)
            workflow = get_workflow_service(service)
            if kind == "letter":
                feeling = payload["user_feeling"]
                if payload["unfinished_steps"]:
                    feeling += "\n尚未完成：" + "、".join(payload["unfinished_steps"])
                result = workflow.run_letter_generation(sid, payload["selected_level"],
                                                        payload["completion_status"], feeling)
                if get_settings().is_pull_request and result.get("error"):
                    raise ValueError("Preview requires a live letter")
                if not result.get("farewell_letter"):
                    raise ValueError("No letter")
            else:
                result = workflow.run_image_generation(sid, payload["level"], payload["tabs"])
                if not result.get("generated_images"):
                    raise ValueError("No images")
            # A timed-out worker may not overwrite a retry. Commit result and status together.
            claimed = db.query(GenerationJob).filter_by(id=job_id, status="running").update(
                {"status": "done", "active_key": None})
            if not claimed:
                db.rollback()
                return
            db.expire_all()
            memory = service.get_session_memory(sid)
            if kind == "letter":
                memory.letter_content = result["farewell_letter"]
                memory.status = "letter_done"
                update = result.get("memory_update")
                if update:
                    profile = db.query(LongTermMemoryModel).filter_by(user_id=memory.user_id).with_for_update().one()
                    profile.intervention_history += ("\n\n## " + datetime.utcnow().date().isoformat() + "\n"
                                                     + json.dumps({**update, "progress": payload["progress"]},
                                                                  ensure_ascii=False))
            else:
                plan = json.loads(memory.intervention_plan)
                level = payload["level"]
                generated = result["generated_images"]
                target = plan[level]
                target["generatedImages"] = {**(target.get("generatedImages") or {}), **generated}
                target["imagePrompts"] = result.get("image_prompts", {})
                if generated.get("render1"):
                    target["afterImage"] = generated["render1"]
                memory.intervention_plan = json.dumps(plan, ensure_ascii=False)
                for url in generated.values():
                    db.add(UploadedImage(path=urlsplit(url).path.removeprefix("/uploads/"), user_id=memory.user_id))
            db.commit()
        except Exception:
            db.rollback()
            logging.exception("Generation failed for job %s", job_id)
            db.query(GenerationJob).filter_by(id=job_id, status="running").update(
                {"status": "failed", "active_key": None})
            db.commit()
