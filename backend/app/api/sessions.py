"""
会话管理API路由 - 对应前端需求
"""

from typing import Literal
from sqlalchemy.exc import IntegrityError
from app.core.auth import identity, check_owner
from app.core.config import get_settings
from app.api.media import owned_uploads
from app.services.memory_service import FeedPostModel, SavedAction, GenerationJob
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
from sqlalchemy.orm import Session

from app.core.levels import DEFAULT_LEVEL, get_plan_for_level, level_label, normalize_level
from app.services.memory_service import MemoryService, get_db
from app.services.workflow_service import get_workflow_service
from app.services.vision_service import get_vision_service

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


def create_display_summary(space_summary: str) -> str:
    """Turn internal Memory01 markdown into one user-facing opening sentence."""
    import re

    readable_summary = space_summary or ""
    lowered = readable_summary.lower()
    refusal_markers = (
        "i can't help",
        "i cannot help",
        "i'm sorry",
        "unable to assist",
        "无法协助",
        "无法处理",
        "不能协助",
        "不能处理",
        "抱歉",
    )
    if any(marker in lowered for marker in refusal_markers):
        return "我看见了你的空间。可见线索暂时不够完整，我们先用几个小问题确认你真正想让它支持的生活状态。"

    frontend_label = "\u7ed9\u524d\u7aef\u7684\u4e00\u53e5\u8bdd\u6982\u8ff0"
    one_liner = re.search(rf"##\s*{frontend_label}\s*\n(.+)", readable_summary)
    if one_liner:
        sentence = one_liner.group(1).strip()
        if sentence:
            return f"{sentence} \u5728\u7ee7\u7eed\u4e4b\u524d\uff0c\u6211\u60f3\u518d\u786e\u8ba4\u51e0\u4e2a\u548c\u4f60\u65e5\u5e38\u6709\u5173\u7684\u5c0f\u95ee\u9898\u3002"

    cn_fields = {
        "space_type": re.search(r"-\s*\u7c7b\u578b[:\uff1a]\s*(.+)", readable_summary, re.MULTILINE),
        "density": re.search(r"-\s*\u7269\u54c1\u5bc6\u5ea6[:\uff1a]\s*(.+)", readable_summary, re.MULTILINE),
        "storage": re.search(r"-\s*\u6536\u7eb3\u72b6\u6001[:\uff1a]\s*(.+)", readable_summary, re.MULTILINE),
    }
    cn_parts = [match.group(1).strip() for match in cn_fields.values() if match]
    if cn_parts:
        return f"\u6211\u770b\u89c1\u4e86\u4e00\u4e2a{'、'.join(cn_parts)}\u7684\u7a7a\u95f4\u3002\u5728\u7ee7\u7eed\u4e4b\u524d\uff0c\u6211\u60f3\u518d\u786e\u8ba4\u51e0\u4e2a\u548c\u4f60\u65e5\u5e38\u6709\u5173\u7684\u5c0f\u95ee\u9898\u3002"

    one_liner = re.search(r"##\s*给前端的一句话概述\s*\n(.+)", space_summary or "")
    if one_liner:
        sentence = one_liner.group(1).strip()
        if sentence:
            return f"{sentence} 在继续之前，我想再确认几个和你日常有关的小问题。"

    def extract_cn(pattern: str) -> str:
        match = re.search(pattern, space_summary or "", re.MULTILINE)
        return match.group(1).strip() if match else ""

    cn_space_type = extract_cn(r"-\s*类型[:：]\s*(.+)")
    cn_density = extract_cn(r"-\s*物品密度[:：]\s*(.+)")
    cn_storage = extract_cn(r"-\s*收纳状态[:：]\s*(.+)")

    if cn_space_type or cn_density or cn_storage:
        parts = []
        if cn_space_type:
            parts.append(cn_space_type)
        if cn_density:
            parts.append(f"物品{cn_density}")
        if cn_storage:
            parts.append(cn_storage)
        return f"我看见了一个{'、'.join(parts)}的空间。在继续之前，我想再确认几个和你日常有关的小问题。"

    def extract(pattern: str) -> str:
        match = re.search(pattern, space_summary, re.MULTILINE)
        return match.group(1).strip() if match else ""

    space_type = extract(r"-\s*类型[:：]\s*(.+)")
    item_count = extract(r"-\s*物品总量[:：]\s*(.+)")
    aesthetic = extract(r"-\s*整体品味[:：]\s*(.+)")
    color = extract(r"-\s*色彩[:：]\s*(.+)")

    if space_type or item_count or aesthetic or color:
        parts = []
        if space_type:
            parts.append(f"一个{space_type}")
        if item_count:
            parts.append(f"物品{item_count}")
        if aesthetic:
            parts.append(aesthetic.rstrip("。"))
        elif color:
            parts.append(color.rstrip("。"))

        return f"我看见了{ '，'.join(parts) }。在继续之前，我想再确认几个和你日常有关的小问题。"

    compact = re.sub(r"#+\s*", "", space_summary)
    compact = re.sub(r"\s+", " ", compact).strip()
    if compact:
        return f"我看见了你的空间：{compact[:80]}。在继续之前，我想再确认几个和你日常有关的小问题。"

    return "我看见了你的空间。在继续之前，我想再确认几个和你日常有关的小问题。"


# ============== 数据模型 ==============

class CreateSessionRequest(BaseModel):
    spaceId: str
    userId: Optional[str] = None
    images: Optional[List[str]] = []  # 图片URL列表，避免依赖spaces_db


class AnalyzeResponse(BaseModel):
    success: bool
    data: Dict[str, Any]
    message: Optional[str] = None


class GenerateInterventionRequest(BaseModel):
    aspiration: List[str]
    current_state: List[str]
    constraints: Dict[str, str]


class PublishFeedRequest(BaseModel):
    level: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    image: Optional[str] = None
    lifestyle_keywords: Optional[List[str]] = None


class DismissNextRequest(BaseModel):
    user_id: Optional[str] = None
    next_action_id: str
    session_id: Optional[str] = ""
    intervention_id: Optional[str] = ""
    reason: Optional[str] = "dismissed"


class ChatMessage(BaseModel):
    role: str  # user, assistant
    content: str


def safe_json_loads(value: Optional[str], default: Any):
    if not value:
        return default
    try:
        return json.loads(value)
    except Exception:
        return default


def is_frontend_questionnaire(value: Any) -> bool:
    if not isinstance(value, list) or len(value) != 3:
        return False
    for item in value:
        if not isinstance(item, dict):
            return False
        if not isinstance(item.get("q"), str) or not item["q"].strip():
            return False
        options = item.get("options")
        if not isinstance(options, list) or len(options) != 4:
            return False
        if any(not isinstance(option, str) or not option.strip() for option in options):
            return False
    return True


def build_next_action_from_plan(memory, selected_level):
    plan = safe_json_loads(memory.intervention_plan, {}).get(selected_level)
    if not isinstance(plan, dict):
        raise HTTPException(400, "Plan unavailable")
    space_analysis = safe_json_loads(memory.space_analysis, {})
    first_steps = plan.get("firstSteps") or []
    images = space_analysis.get("images") or []

    return {
        "id": f"next-{memory.session_id}-{selected_level}",
        "sessionId": memory.session_id,
        "title": plan.get("title") or "继续改造这个空间",
        "spaceName": "我的空间",
        "lifestyleGoal": plan.get("shortNote") or "",
        "firstStep": first_steps[0] if first_steps else "先选择一个最小动作开始",
        "estimatedTime": plan.get("estimatedTime") or "约 10 分钟",
        "costRange": plan.get("costRange") or level_label(selected_level),
        "previewImage": plan.get("afterImage") or (images[0] if images else ""),
        "completed": False,
        "interventionId": f"{memory.session_id}-{selected_level}",
        "level": selected_level,
        "sceneId": memory.space_id,
    }

def collect_effect_images(feedback: Dict[str, Any], plan: Dict[str, Any]) -> List[str]:
    """Return only post-change / generated-result images, never original uploads."""
    images: List[str] = []

    after_images = feedback.get("after_images") if isinstance(feedback, dict) else []
    if isinstance(after_images, list):
        images.extend([img for img in after_images if isinstance(img, str) and img])

    generated_images = plan.get("generatedImages") if isinstance(plan, dict) else {}
    if isinstance(generated_images, dict):
        for key in ("render1", "render2", "axonometric"):
            value = generated_images.get(key)
            if isinstance(value, str) and value:
                images.append(value)
        for value in generated_images.values():
            if isinstance(value, str) and value and value not in images:
                images.append(value)

    after_image = plan.get("afterImage") if isinstance(plan, dict) else ""
    if isinstance(after_image, str) and after_image:
        images.append(after_image)

    return images


def display_user_name(user_id: str) -> str:
    if not user_id or user_id == "dev_user":
        return "NestAI User"
    compact = user_id.replace("_", " ").replace("-", " ").strip()
    return compact.title() if compact else "NestAI User"


def build_feed_item_from_post(post, uid):
    session_id = None
    if post.user_id == uid and post.id.startswith("feed-session-"):
        session_id = post.id.removeprefix("feed-session-")
    image_url = post.image_url
    if post.id.startswith("feed-session-") or "/uploads/" in image_url:
        image_url = f"/api/feed-image/{post.id}"
    return {
        "id": post.id,
        "sessionId": session_id,
        "userId": post.user_id,
        "userName": post.user_name,
        "userAvatar": post.user_avatar,
        "title": post.title,
        "description": post.description,
        "image": image_url,
        "location": post.location,
        "lifestyleKeywords": safe_json_loads(post.lifestyle_keywords, []),
        "createdAt": post.created_at.isoformat(),
    }


@router.post("", include_in_schema=False)
@router.post("/")
def create_session(
    req: CreateSessionRequest,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """
    创建新会话
    对应前端：上传图片后创建session
    """
    memory_service = MemoryService(db)

    # 生成session_id
    import uuid
    session_id = str(uuid.uuid4())

    # 创建短期记忆记录
    check_owner(uid, req.userId)
    space = memory_service.get_space(req.spaceId)
    if not space or space.user_id != uid:
        raise HTTPException(404, "Space not found")
    req.images = owned_uploads(db, uid, req.images or json.loads(space.images))
    user_id = uid
    if not memory_service.get_long_term_memory(user_id):
        memory_service.create_long_term_memory(user_id)

    memory = memory_service.create_session_memory(
        session_id=session_id,
        space_id=req.spaceId,
        user_id=user_id
    )

    # 保存图片URL到session（避免依赖内存中的spaces_db）
    if req.images:
        memory_service.update_session_field(
            session_id,
            "space_analysis",
            {"images": req.images, "summary": "", "questions": []}
        )

    return JSONResponse({
        "success": True,
        "data": {
            "id": session_id,
            "spaceId": req.spaceId,
            "status": memory.status,
            "createdAt": memory.created_at.isoformat()
        }
    })


@router.post("/{session_id}/analyze")
def analyze_space(
    session_id: str,
    force: bool = Query(False, description="Re-run P001 image analysis even when cached questions exist."),
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """
    分析空间图片 (P001)
    对应前端：GeneratingPage调用，type=space
    使用多模态视觉模型分析图片
    """
    try:
        import json

        memory_service = MemoryService(db)

        # 获取session信息
        memory = memory_service.get_session_memory(session_id)
        if not memory:
            raise HTTPException(status_code=404, detail="Session not found")

        # 获取空间图片URL（从session的space_analysis字段获取）
        image_urls = []
        if memory.space_analysis:
            try:
                analysis_data = json.loads(memory.space_analysis)
                image_urls = analysis_data.get("images", [])
            except:
                pass

        if not image_urls:
            raise HTTPException(status_code=400, detail="No images found for this space")

        owned_uploads(db, uid, image_urls)
        if not force and memory.status == "analyzed" and memory.space_analysis:
            try:
                existing = json.loads(memory.space_analysis)
                existing_questions = existing.get("questions", [])
                if is_frontend_questionnaire(existing_questions):
                    return JSONResponse({
                        "success": True,
                        "data": {
                            "spaceSummary": existing.get("display_summary") or create_display_summary(existing.get("summary", "")),
                            "questions": existing_questions
                        }
                    })
            except Exception:
                pass

        print(f"Analyzing {len(image_urls)} images for session {session_id}")

        # 使用视觉服务分析图片
        vision_service = get_vision_service()
        long_term_context = memory_service.get_compact_long_term_memory(memory.user_id, space_id=memory.space_id)
        space_id = memory.space_id
        db.rollback()  # Release the read transaction before the model call.
        result = vision_service.analyze_space_image(
            image_urls=image_urls,
            space_id=space_id,
            long_term_context=long_term_context
        )

        if get_settings().is_pull_request and (result.get("error") or result.get("fallback_used")):
            raise HTTPException(502, "Preview requires live vision results")

        # 保存结果到数据库（保留原有的images + 新的人格洞察数据）
        if result.get("space_summary"):
            import json
            analysis_data = {
                "generic": bool(result.get("error") or result.get("fallback_used")),
                "summary": result["space_summary"],
                "display_summary": create_display_summary(result["space_summary"]),
                "questions": result.get("questions", []),
                "qa_markdown": result.get("qa_markdown", ""),  # 完整QA markdown
                "personality_insights": result.get("personality_insights", {}),
                "images": image_urls  # 保留图片URL
            }
            memory_service.update_session_field(
                session_id,
                "space_analysis",
                analysis_data
            )
            memory_service.update_session_status(session_id, "analyzed")

            # 同时保存人格洞察到单独的长期记忆字段
            if result.get("personality_insights"):
                memory_service.append_to_session_memory(
                    session_id,
                    f"## 人格洞察摘要\n{result['space_summary'][:500]}...",
                    "personality_analysis"
                )

        if result.get("error"):
            print(f"Vision analysis returned error: {result['error']}")
            # 即使有错误也返回默认问题，让流程继续

        return JSONResponse({
            "success": True,
            "data": {
                "spaceSummary": create_display_summary(result["space_summary"]),
                "questions": result["questions"]
            }
        })

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, "Analysis failed") from exc


@router.get("", include_in_schema=False)
@router.get("/")
def list_sessions(
    userId: Optional[str] = None,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """List persisted sessions and derive lightweight feed/next data."""
    memory_service = MemoryService(db)
    memories = memory_service.list_session_memories(uid)
    feed = [build_feed_item_from_post(post, uid) for post in memory_service.list_feed_posts()]
    actions = db.query(SavedAction).filter_by(user_id=uid).order_by(SavedAction.created_at.desc())
    next_actions = [serialize_action(row) for row in actions]
    sessions = []

    for memory in memories:
        space_analysis = safe_json_loads(memory.space_analysis, {})
        intervention_plan = safe_json_loads(memory.intervention_plan, {})
        feedback = safe_json_loads(memory.feedback, {})

        sessions.append({
            "sessionId": memory.session_id,
            "spaceId": memory.space_id,
            "userId": memory.user_id,
            "status": memory.status,
            "spaceAnalysis": space_analysis,
            "interventionPlan": intervention_plan,
            "feedback": feedback,
            "letter": memory.letter_content if memory.letter_content else None,
            "createdAt": memory.created_at.isoformat(),
            "updatedAt": memory.updated_at.isoformat(),
        })

    return JSONResponse({
        "success": True,
        "data": {
            "sessions": sessions,
            "feed": feed,
            "nextActions": next_actions,
        },
    })


def serialize_action(row):
    return {**json.loads(row.snapshot), "progress": row.progress, "completed": row.progress == "completed"}


class SaveActionRequest(BaseModel):
    level: Literal["low_budget", "standard_budget", "sufficient_budget"]


@router.post("/{session_id}/next")
def save_action(session_id: str, req: SaveActionRequest, uid: str = Depends(identity), db: Session = Depends(get_db)):
    memory = MemoryService(db).get_session_memory(session_id)
    item = build_next_action_from_plan(memory, req.level)
    row = db.get(SavedAction, item["id"])
    if not row:
        feedback = safe_json_loads(memory.feedback, {})
        progress = feedback.get("progress", "saved") if feedback.get("selected_level") == req.level else "saved"
        row = SavedAction(id=item["id"], session_id=session_id, user_id=uid, level=req.level,
                          snapshot=json.dumps(item, ensure_ascii=False), progress=progress)
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            row = db.get(SavedAction, item["id"])
            if not row:
                raise
    return {"success": True, "data": serialize_action(row)}


@router.post("/next/dismiss")
def dismiss_next_action(req: DismissNextRequest, uid: str = Depends(identity), db: Session = Depends(get_db)):
    check_owner(uid, req.user_id)
    db.query(SavedAction).filter_by(user_id=uid, id=req.next_action_id).delete()
    db.commit()
    return {"success": True, "data": {"dismissed": True, "nextActionId": req.next_action_id}}


@router.post("/next/clear")
def clear_next_actions(uid: str = Depends(identity), db: Session = Depends(get_db)):
    count = db.query(SavedAction).filter_by(user_id=uid).delete()
    db.commit()
    return {"success": True, "data": {"cleared": True, "count": count}}


@router.delete("/feed/{feed_id}")
def delete_feed_post(feed_id: str, uid: str = Depends(identity), db: Session = Depends(get_db)):
    post = db.get(FeedPostModel, feed_id)
    if not post or post.user_id != uid:
        raise HTTPException(404, "Post not found")
    db.delete(post)
    db.commit()
    return {"success": True, "data": {"deleted": True, "feedId": feed_id}}


@router.get("/{session_id}")
def get_session(
    session_id: str,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """
    获取会话详情
    对应前端：ChatPage获取分析结果
    """
    try:
        memory_service = MemoryService(db)
        memory = memory_service.get_session_memory(session_id)

        if not memory:
            raise HTTPException(status_code=404, detail="Session not found")

        import json

        # 解析存储的JSON数据
        space_analysis = {}
        if memory.space_analysis:
            try:
                space_analysis = json.loads(memory.space_analysis)
                if space_analysis.get("summary") and not space_analysis.get("display_summary"):
                    space_analysis["display_summary"] = create_display_summary(space_analysis["summary"])
            except:
                pass

        intervention_plan = {}
        if memory.intervention_plan:
            try:
                intervention_plan = json.loads(memory.intervention_plan)
            except:
                pass

        # 构建响应数据
        image_job = db.query(GenerationJob).filter_by(active_key=f"{session_id}:image").first()
        response_data = {
            "imageJob": image_job.id if image_job else None,
            "sessionId": memory.session_id,
            "spaceId": memory.space_id,
            "userId": memory.user_id,
            "status": memory.status,
            "savedLevels": [row.level for row in db.query(SavedAction).filter_by(session_id=session_id, user_id=uid)],
            "shortTermMemory": memory.content,
            "spaceAnalysis": space_analysis,
            "interventionPlan": intervention_plan,
            "feedback": json.loads(memory.feedback) if memory.feedback else {},
            "letter": memory.letter_content if memory.letter_content else None,
            "questions": space_analysis.get("questions", []),
            "createdAt": memory.created_at.isoformat(),
            "updatedAt": memory.updated_at.isoformat()
        }

        # 如果有人格洞察数据，添加到响应
        if "personality_insights" in space_analysis:
            response_data["personalityInsights"] = space_analysis["personality_insights"]

        # 如果有QA markdown，也返回（供前端展示用）
        if "qa_markdown" in space_analysis:
            response_data["qaMarkdown"] = space_analysis["qa_markdown"]

        return JSONResponse({
            "success": True,
            "data": response_data
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Session operation failed") from e


@router.post("/{session_id}/intervention")
def generate_intervention(
    session_id: str,
    req: GenerateInterventionRequest,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """
    生成干预方案 (P002)
    对应前端：用户完成Chat对话后
    """
    try:
        memory_service = MemoryService(db)
        workflow_service = get_workflow_service(memory_service)

        # 检查session是否存在
        memory = memory_service.get_session_memory(session_id)
        if not memory:
            raise HTTPException(status_code=404, detail="Session not found")

        # 运行干预方案生成工作流
        result = workflow_service.run_intervention_generation(
            session_id=session_id,
            aspiration=req.aspiration,
            current_state=req.current_state,
            constraints=req.constraints
        )

        if get_settings().is_pull_request and result.get("error"):
            raise HTTPException(502, "Preview requires a live intervention plan")
        if result.get("error") and not result.get("intervention_plan"):
            return JSONResponse({
                "success": False,
                "error": result["error"]
            }, status_code=500)

        return JSONResponse({
            "success": True,
            "data": {
                "interventionPlan": result["intervention_plan"]
            }
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Session operation failed") from e


@router.post("/{session_id}/publish-feed")
def publish_session_to_feed(
    session_id: str,
    req: PublishFeedRequest,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """Persist the current session's visible result as a real Grow feed post."""
    try:
        memory_service = MemoryService(db)
        memory = memory_service.get_session_memory(session_id)
        if not memory:
            raise HTTPException(status_code=404, detail="Session not found")

        space_analysis = safe_json_loads(memory.space_analysis, {})
        intervention_plan = safe_json_loads(memory.intervention_plan, {})
        feedback = safe_json_loads(memory.feedback, {})

        level = normalize_level(req.level or feedback.get("selected_level") or DEFAULT_LEVEL)
        plan = {}
        if isinstance(intervention_plan, dict):
            plan = get_plan_for_level(intervention_plan, level, {}) or {}
        if not isinstance(plan, dict):
            plan = {}

        allowed = collect_effect_images(feedback, plan)
        image_url = req.image
        if not image_url or image_url not in allowed or image_url in space_analysis.get("images", []):
            raise HTTPException(400, "Select an available result image")
        owned_uploads(db, uid, [image_url])

        title = req.title or "我的空间变化"
        description = req.description or ""
        if isinstance(description, str):
            description = description.replace("\n", " ").strip()[:180]

        keywords = req.lifestyle_keywords
        if not keywords:
            keywords = ["空间", "Next", str(level)]

        post = memory_service.upsert_feed_post({
            "id": f"feed-session-{session_id}",
            "user_id": memory.user_id,
            "user_name": display_user_name(memory.user_id),
            "user_avatar": "",
            "title": title,
            "description": description,
            "image_url": image_url,
            "location": "Shared from Letter",
            "lifestyle_keywords": keywords,
            "status": "published",
            "source": "letter",
        })

        return JSONResponse({
            "success": True,
            "data": build_feed_item_from_post(post, uid),
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Session operation failed") from e


@router.get("/{session_id}/letter")
def get_letter(
    session_id: str,
    uid: str = Depends(identity), db: Session = Depends(get_db)
):
    """
    获取已生成的告别信
    """
    try:
        memory_service = MemoryService(db)
        memory = memory_service.get_session_memory(session_id)

        if not memory:
            raise HTTPException(status_code=404, detail="Session not found")

        return JSONResponse({
            "success": True,
            "data": {
                "letter": memory.letter_content if memory.letter_content else None
            }
        })

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Session operation failed") from e
