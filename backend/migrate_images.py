"""Inventory legacy object references and import an explicitly reviewed subset."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from app.services.memory_service import SessionLocal, SessionMemoryModel, SpaceModel, UploadedImage, UserModel

# Only historic upload and render names. Never import debug, cache or arbitrary files.
OBJECT = re.compile(
    r"(?:\d{8}/[a-f0-9]{32}|generated/\d{8}/[a-f0-9-]{36}-(?:render1|render2|axonometric)-[a-f0-9]{32})"
    r"\.(?:png|jpe?g|gif|webp)"
)


def inventory(db):
    owners = {}
    registered = {path for path, in db.query(UploadedImage.path)}
    users = {uid for uid, in db.query(UserModel.id).filter(UserModel.email.isnot(None))}

    def collect(uid, urls):
        for url in urls:
            if not isinstance(url, str):
                continue
            path = urlsplit(url).path.removeprefix("/uploads/")
            if OBJECT.fullmatch(path) and path not in registered:
                owners.setdefault(path, set()).add(uid)

    for row in db.query(SpaceModel):
        collect(row.user_id, json.loads(row.images or "[]"))
    for row in db.query(SessionMemoryModel):
        collect(row.user_id, json.loads(row.space_analysis or "{}").get("images") or [])
        collect(row.user_id, json.loads(row.feedback or "{}").get("after_images") or [])
        for plan in json.loads(row.intervention_plan or "{}").values():
            if isinstance(plan, dict):
                collect(row.user_id, [plan.get("afterImage"), *(plan.get("generatedImages") or {}).values()])
    return {path: next(iter(ids)) for path, ids in owners.items() if len(ids) == 1 and ids <= users}


def apply_reviewed(db, reviewed):
    candidates = inventory(db)
    if not isinstance(reviewed, dict) or any(not uid or candidates.get(path) != uid for path, uid in reviewed.items()):
        raise ValueError("Review file contains unknown, conflicting or already registered paths")
    db.add_all([UploadedImage(path=path, user_id=uid) for path, uid in reviewed.items()])
    db.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply-reviewed", type=Path)
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.apply_reviewed:
            apply_reviewed(db, json.loads(args.apply_reviewed.read_text()))
        else:
            print(json.dumps(inventory(db), indent=2, sort_keys=True))
