"""Offline integration tests using real API dependencies and isolated SQLite."""
import json
import threading
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.api import jobs, users
from app.main import app
from app.services import memory_service as m
from app.services.storage_service import get_storage_service


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db", connect_args={"check_same_thread": False})
    monkeypatch.setattr(m, "engine", engine)
    factory = m.sessionmaker(bind=engine, autoflush=False)
    monkeypatch.setattr(m, "SessionLocal", factory)
    monkeypatch.setattr(jobs, "SessionLocal", factory)
    monkeypatch.setattr(m.MemoryService, "long_term_memory_root", tmp_path / "memory")
    storage = get_storage_service()
    monkeypatch.setattr(storage, "upload_root", tmp_path)
    monkeypatch.setattr(storage.settings, "storage_backend", "local")
    monkeypatch.setattr(storage.settings, "public_base_url", "")

    def fake_auth(endpoint, payload):
        if endpoint == "otp":
            return {}
        if payload["token"] != "123456":
            return {}
        return {"user": {"email": payload["email"], "email_confirmed_at": "today"}}

    monkeypatch.setattr(users, "auth_request", fake_auth)
    with TestClient(app) as c:
        yield c
    engine.dispose()


def data(r):
    assert r.is_success, r.text
    return r.json()["data"]


def login(c, name):
    result = data(c.post("/api/users/login", json={"displayName": name, "email": name+"@example.org", "code": "123456"}))
    return {"Authorization": "Bearer "+result["token"]}, result["id"]


def upload(c, headers, content=b"original"):
    return data(c.post("/api/upload/", files={"images": ("test.png", content, "image/png")}, headers=headers))["urls"][0]


@pytest.fixture
def ctx(client):
    a, uid = login(client, "alice")
    b, _ = login(client, "bob")
    image = upload(client, a)
    space = data(client.post("/api/spaces/", json={"images": [image]}, headers=a))["id"]
    sid = data(client.post("/api/sessions/", json={"spaceId": space}, headers=a))["id"]
    with m.SessionLocal() as db:
        m.MemoryService(db).update_session_field(sid, "intervention_plan", {
            "low_budget": {"title": "Low"}, "standard_budget": {"title": "Standard"}})
    return SimpleNamespace(c=client, a=a, b=b, uid=uid, image=image, space=space, sid=sid, url="/api/sessions/"+sid)


def test_auth(ctx):
    x = ctx
    assert x.c.post("/api/users/login", json={"displayName": "alice", "email": "alice@example.org",
                                              "code": "000000"}).status_code == 401
    for url in [x.url, x.image, "/api/spaces/"+x.space, "/api/users/"+x.uid, "/api/memory/long-term?userId="+x.uid]:
        assert x.c.get(url).status_code == 401
        assert x.c.get(url, headers=x.b).status_code in (403, 404)
        assert x.c.get(url, headers=x.a).is_success
    assert x.c.post("/api/spaces/", headers=x.b, json={"images":[x.image]}).status_code == 403
    assert x.c.post("/api/sessions/", headers=x.b, json={"spaceId":x.space}).status_code == 404
    assert x.c.post(x.url+"/generate-images", headers=x.b, json={"level":"low_budget","tabs":["render1"]}).status_code == 404
    data(x.c.post("/api/users/logout", headers=x.a))
    assert x.c.get(x.url, headers=x.a).status_code == 401


def test_publish_snapshot(ctx):
    x = ctx
    def feed():
        return data(x.c.get("/api/sessions/", headers=x.b))["feed"]
    def change(content):
        img = upload(x.c, x.a, content)
        with m.SessionLocal() as db:
            m.MemoryService(db).update_session_field(x.sid, "feedback", {"after_images": [img]})
        return img
    img = change(b"shared")
    assert feed() == []
    assert x.c.post(x.url+"/publish-feed", headers=x.a, json={"image": x.image}).status_code == 400
    post = data(x.c.post(x.url+"/publish-feed", headers=x.a, json={"image": img}))
    change(b"private")
    assert feed()[0]["sessionId"] is None
    assert x.c.get(feed()[0]["image"], headers=x.b).content == b"shared"
    path = "/api/sessions/feed/"+post["id"]
    assert x.c.delete(path, headers=x.b).status_code == 404
    data(x.c.delete(path, headers=x.a))
    assert not feed()
    assert x.c.get(post["image"], headers=x.b).status_code == 404


def test_actions_and_progress(ctx, monkeypatch):
    x = ctx
    def actions():
        return data(x.c.get("/api/sessions/", headers=x.a))["nextActions"]
    assert not actions()
    for _ in range(2):
        action = data(x.c.post(x.url+"/next", headers=x.a, json={"level":"low_budget"}))
    assert actions() == [action] and action["title"] == "Low"
    calls = []
    def generate(*args):
        calls.append(args)
        return {"farewell_letter":"letter","memory_update":{"user_feeling":args[-1]}}
    monkeypatch.setattr(jobs, "get_workflow_service", lambda _: SimpleNamespace(run_letter_generation=generate))
    payload = {"selected_level":"low_budget", "progress":"partial","user_feeling":"real","unfinished_steps":["desk"]}
    def submit():
        return data(x.c.post(x.url+"/feedback", headers=x.a, json=payload))["jobId"]
    job = submit()
    assert data(x.c.get(x.url+"/jobs/"+job, headers=x.a))["status"] == "done"
    assert submit() == job and len(calls) == 1
    assert data(x.c.get(x.url, headers=x.a))["feedback"]["user_feeling"] == "real"
    assert not actions()[0]["completed"]
    with m.SessionLocal() as db:
        assert m.MemoryService(db).get_long_term_memory(x.uid).intervention_history.count("real") == 1
    assert "markdown" not in data(x.c.get("/api/memory/long-term", headers=x.a))
    payload["progress"] = "completed"
    assert x.c.post(x.url+"/feedback", headers=x.a, json=payload).status_code == 422
    payload["unfinished_steps"] = []
    submit()
    assert actions()[0]["completed"]
    data(x.c.post("/api/sessions/next/dismiss", headers=x.a, json={"next_action_id": action["id"]}))
    assert not actions()


def test_background_and_recovery(ctx, monkeypatch):
    x = ctx
    started, release = threading.Event(), threading.Event()
    calls = []
    def generate(*args):
        calls.append(args)
        started.set()
        assert release.wait(6)
        url = get_storage_service().save_bytes("generated/result.png", b"result")
        return {"generated_images": {"render1":url}}
    monkeypatch.setattr(jobs, "get_workflow_service", lambda _: SimpleNamespace(run_image_generation=generate))
    def submit():
        return data(x.c.post(x.url+"/generate-images", headers=x.a, json={"level":"low_budget","tabs":["render1"]}))
    thread = threading.Thread(target=submit)
    thread.start()
    try:
        assert started.wait(3)
        assert x.c.get("/health").is_success
        job = data(x.c.get(x.url, headers=x.a))["imageJob"]
        assert submit()["jobId"] == job
    finally:
        release.set()
        thread.join(8)
    assert len(calls) == 1
    assert data(x.c.get(x.url+"/jobs/"+job, headers=x.a))["status"] == "done"
    url = data(x.c.get(x.url, headers=x.a))["interventionPlan"]["low_budget"]["afterImage"]
    assert x.c.get(url, headers=x.a).content == b"result"
    assert x.c.get(url, headers=x.b).status_code == 404


def test_graph_letter_and_failed_retry(ctx, monkeypatch):
    from app.workflows import nodes
    x = ctx
    calls = []
    def invoke(messages):
        calls.append(messages)
        return SimpleNamespace(content="Verified graph letter")
    monkeypatch.setattr(nodes.llm_manager, "get_model", lambda: SimpleNamespace(invoke=invoke))
    payload = {"selected_level": "low_budget", "progress":"partial", "user_feeling":"good"}
    with monkeypatch.context() as mp:
        mp.setattr(jobs, "get_workflow_service", lambda _: None)
        failed = data(x.c.post(x.url+"/feedback", headers=x.a, json=payload))["jobId"]
        assert data(x.c.get(x.url+"/jobs/"+failed, headers=x.a))["status"] == "failed"
        assert data(x.c.get(x.url, headers=x.a))["feedback"]["user_feeling"] == "good"
    job = data(x.c.post(x.url+"/feedback", headers=x.a, json=payload))["jobId"]
    assert data(x.c.get(x.url+"/jobs/"+job, headers=x.a))["status"] == "done"
    assert data(x.c.get(x.url, headers=x.a))["letter"] == "Verified graph letter"
    assert data(x.c.post(x.url+"/feedback", headers=x.a, json=payload))["jobId"] == job
    assert len(calls) == 1
    with m.SessionLocal() as db:
        assert m.MemoryService(db).get_long_term_memory(x.uid).intervention_history.count("good") == 1
    assert "markdown" not in data(x.c.get("/api/memory/long-term", headers=x.a))


def test_reviewed_legacy_import(ctx):
    from migrate_images import inventory, apply_reviewed
    x = ctx
    path = x.image.removeprefix("/uploads/")
    with m.SessionLocal() as db:
        db.query(m.UploadedImage).filter_by(path=path).delete()
        db.commit()
        assert x.c.get(x.image, headers=x.a).status_code == 404
        assert inventory(db) == {path:x.uid}
        with pytest.raises(ValueError):
            apply_reviewed(db, {path:"other"})
        apply_reviewed(db, {path:x.uid})
        assert inventory(db) == {}
    assert x.c.get(x.image, headers=x.a).content == b"original"
    assert x.c.get(x.image, headers=x.b).status_code == 404


def test_graph_image(ctx, monkeypatch):
    from app.workflows import nodes
    x = ctx
    def invoke(messages):
        return SimpleNamespace(content='{"render1":"desk"}')
    def generate(**kwargs):
        assert kwargs["prompts"]["render1"] == "desk"
        return {"render1": get_storage_service().save_bytes("generated/desk.png", b"desk")}
    monkeypatch.setattr(nodes.llm_manager, "get_model", lambda: SimpleNamespace(invoke=invoke))
    monkeypatch.setattr(nodes, "get_image_generation_service", lambda: SimpleNamespace(generate_from_original=generate))
    job = data(x.c.post(x.url+"/generate-images", headers=x.a, json={"level":"low_budget","tabs":["render1"]}))
    assert data(x.c.get(x.url+"/jobs/"+job["jobId"], headers=x.a))["status"] == "done"
    plan = data(x.c.get(x.url, headers=x.a))["interventionPlan"]
    assert plan["low_budget"]["afterImage"] == "/uploads/generated/desk.png"
    assert "afterImage" not in plan["standard_budget"]


def test_expired_job_and_session(ctx):
    from datetime import datetime, timedelta
    x = ctx
    old = datetime.utcnow() - timedelta(hours=1)
    with m.SessionLocal() as db:
        db.add(m.GenerationJob(id="old", session_id=x.sid, kind="image", active_key=x.sid+":image",
                               payload="{}", status="running", updated_at=old))
        db.commit()
    assert data(x.c.get(x.url+"/jobs/old", headers=x.a))["status"] == "failed"
    assert not data(x.c.get(x.url, headers=x.a))["imageJob"]
    with m.SessionLocal() as db:
        db.query(m.LoginSession).filter_by(user_id=x.uid).update({"expires_at":old})
        db.commit()
    assert x.c.get(x.url, headers=x.a).status_code == 401


def test_preview_namespace(monkeypatch):
    from app.core.config import Settings
    from app.services.storage_service import StorageService
    settings = Settings(_env_file=None, is_pull_request=True, render_service_id="srv-abc123",
                        supabase_url="https://example.invalid", supabase_storage_bucket="test")
    storage = StorageService()
    monkeypatch.setattr(storage, "settings", settings)
    assert storage._supabase_object_endpoint("a.png").endswith("/test/nestai_preview_abc123/a.png")
    settings.render_service_id = ""
    with pytest.raises(ValueError):
        storage._supabase_object_endpoint("a.png")
    settings.is_pull_request = False
    assert storage._supabase_object_endpoint("a.png").endswith("/test/a.png")


def test_preview_does_not_accept_fallback_letter(ctx, monkeypatch):
    x = ctx
    monkeypatch.setattr(jobs.get_settings(), "is_pull_request", True)
    monkeypatch.setattr(jobs.get_settings(), "render_service_id", "srv-test")
    monkeypatch.setattr(jobs, "get_workflow_service", lambda _: SimpleNamespace(
        run_letter_generation=lambda *args: {"farewell_letter":"placeholder", "error":"fallback"}))
    payload = {"selected_level":"low_budget", "progress":"partial", "user_feeling":"test"}
    job = data(x.c.post(x.url+"/feedback", headers=x.a, json=payload))
    assert data(x.c.get(x.url+"/jobs/"+job["jobId"], headers=x.a))["status"] == "failed"
    assert not data(x.c.get(x.url, headers=x.a))["letter"]


def test_local_login_is_opt_in(client, monkeypatch):
    from local import local_app

    path = "/api/dev/local-session"
    assert client.post(path, json={}).status_code == 404
    if users.get_settings().is_pull_request:
        with pytest.raises(RuntimeError):
            local_app()
        return
    with TestClient(local_app(), base_url="http://localhost:8000") as dev:
        assert dev.get(path).json()["local"]
        assert dev.post(path, json={}, headers={"Origin": "https://example.org"}).status_code == 403
    monkeypatch.setattr(users.get_settings(), "app_env", "production")
    with pytest.raises(RuntimeError):
        local_app()


def test_confirmed_preferences(ctx):
    x = ctx
    path = "/api/memory/long-term"
    def put(book):
        return x.c.put(path, headers=x.a, json=book)
    def prompt(space):
        with m.SessionLocal() as db:
            return m.MemoryService(db).get_compact_long_term_memory(x.uid, space_id=space)

    note = {"kind":"keep", "text":"Keep bear", "scope": x.space}
    book = data(put({"notes":[note]}))
    assert "Keep bear" in prompt(x.space) and not prompt("elsewhere")
    assert data(x.c.get(path, headers=x.b))["notes"] == []
    paused = data(put({**book, "paused":True}))
    assert not prompt(x.space)
    data(put({**paused, "paused":False, "notes":[]}))
    assert put(book).status_code == 409
    assert not prompt(x.space)


def test_offline_plan_and_private_attempt(ctx, monkeypatch):
    from app.workflows import nodes

    def offline():
        raise RuntimeError("offline")

    monkeypatch.setattr(nodes.llm_manager, "get_model", offline)
    x = ctx
    req = {"aspiration": [], "current_state": [], "constraints": {"language": "en"}}
    response = x.c.post(x.url + "/intervention", headers=x.a, json=req)
    if users.get_settings().is_pull_request:
        assert response.status_code == 502
        return
    plan = data(response)["interventionPlan"]
    assert plan["standard_budget"]["generic"] and "spot" in plan["standard_budget"]["title"]
    item = data(x.c.post(x.url+"/next", headers=x.a, json={"level":"standard_budget"}))
    assert not item["lifestyleGoal"]
    path = "/api/memory/long-term"
    payload = {"attempts": {item["id"]: {"stage": "trying", "day": "2026-12-30"}}}
    data(x.c.put(path, headers=x.a, json=payload))
    assert data(x.c.get(path, headers=x.a))["attempts"][item["id"]]["stage"] == "trying"
    assert not data(x.c.put(path, headers=x.b, json=payload))["attempts"]
