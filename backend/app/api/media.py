"""Serve only registered private objects or the exact image of a published post."""
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.auth import identity
from app.services.memory_service import FeedPostModel, UploadedImage, get_db
from app.services.storage_service import get_storage_service

router = APIRouter()


def owned_uploads(db, uid, urls):
    for url in urls:
        parsed = urlsplit(url)
        if parsed.query or parsed.fragment or not parsed.path.startswith("/uploads/") or (parsed.netloc and not parsed.scheme):
            raise HTTPException(400, "Invalid image URL")
        path = parsed.path.removeprefix("/uploads/")
        image = db.get(UploadedImage, path)
        if not image or image.user_id != uid:
            raise HTTPException(403, "Invalid image reference")
    return urls


def serve(url):
    if not urlsplit(url).path.startswith("/uploads/"):
        raise HTTPException(404)
    content, mime = get_storage_service().read_bytes(url)
    return Response(content, media_type=mime, headers={"Cache-Control": "private, no-store",
                                                       "X-Content-Type-Options": "nosniff"})


@router.get("/uploads/{path:path}")
def private_image(path: str, uid: str = Depends(identity), db: Session = Depends(get_db)):
    image = db.get(UploadedImage, path)
    if not image or image.user_id != uid:
        raise HTTPException(404)
    return serve("/uploads/" + path)


@router.get("/api/feed-image/{post_id}")
def published_image(post_id: str, uid: str = Depends(identity), db: Session = Depends(get_db)):
    post = db.get(FeedPostModel, post_id)
    if not post or post.status != "published":
        raise HTTPException(404)
    if post.id.startswith("feed-session-"):
        owned_uploads(db, post.user_id, [post.image_url])
    return serve(post.image_url)
