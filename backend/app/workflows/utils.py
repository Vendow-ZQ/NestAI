import json
import mimetypes
import re
from pathlib import Path
from typing import Any, Dict

from app.core.levels import BUDGET_LEVELS, DEFAULT_LEVEL, get_plan_for_level, level_label, normalize_level
from app.services.storage_service import get_storage_service

from .state import NestAIState


LEVEL_DEFAULTS = {
    "low_budget": ("低预算微调", "低预算", "约 20 分钟"),
    "standard_budget": ("标准预算升级", "标准预算", "约 1-2 小时"),
    "sufficient_budget": ("预算充足改造", "预算充足", "半天到一天"),
}


def load_prompt3() -> str:
    project_root = Path(__file__).resolve().parents[3]
    prompt_path = project_root / "prompts" / "P003_Image_Prompt.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8").strip()

    return (
        "Turn the selected intervention tier into a realistic image-to-image edit prompt. "
        "Keep the original room recognizable and apply only the selected tier changes."
    )


def resolve_upload_path(image_url: str) -> Path:
    return get_storage_service().materialize(image_url)


def image_url_to_data_url(image_url: str) -> str:
    import base64

    content, mime_type = get_storage_service().read_bytes(image_url)
    mime_type = mime_type or mimetypes.guess_type(image_url)[0] or "image/jpeg"
    encoded = base64.b64encode(content).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def intervention_action_text(level: str, plan: Dict[str, Any], state: NestAIState) -> str:
    intervention_plan = state.get("intervention_plan") or {}
    canonical_level = normalize_level(level)
    return json.dumps(
        {
            "selected_tier": canonical_level,
            "selected_tier_label": level_label(canonical_level),
            "core_intent": intervention_plan.get("core_intent", ""),
            "title": plan.get("title", ""),
            "diagnosis": plan.get("diagnosis", ""),
            "changes": plan.get("changes") or [],
            "first_steps": plan.get("firstSteps") or [],
            "recommendations": plan.get("recommendations") or [],
            "estimated_time": plan.get("estimatedTime", ""),
            "cost_range": plan.get("costRange", ""),
            "memory01_excerpt": (state.get("space_summary") or "")[:3500],
            "long_term_memory_compact": (state.get("long_term_context") or "")[:1200],
            "aspiration": state.get("aspiration") or [],
            "current_state": state.get("current_state") or [],
            "constraints": state.get("constraints") or {},
        },
        ensure_ascii=False,
        indent=2,
    )


def extract_json_object(text: str) -> Dict[str, Any]:
    """Parse a JSON object from raw LLM text."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    fenced = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if fenced:
        return json.loads(fenced.group(1))

    loose = re.search(r"\{.*\}", text, re.DOTALL)
    if loose:
        return json.loads(loose.group())

    raise ValueError("No JSON object found in model response")


def build_image_prompts(level: str, plan: Dict[str, Any], state: NestAIState) -> Dict[str, str]:
    """Build provider-neutral image prompts from memory, questionnaire, and plan."""
    level = normalize_level(level)
    space_summary = (state.get("space_summary") or "")[:900]
    long_term_context = (state.get("long_term_context") or "")[:900]
    aspiration = " / ".join(state.get("aspiration") or [])
    current_state = " / ".join(state.get("current_state") or [])
    changes = " / ".join(plan.get("changes") or [])
    first_steps = " / ".join(plan.get("firstSteps") or [])
    recommendations = json.dumps(plan.get("recommendations") or [], ensure_ascii=False)

    selected_intervention = (
        f"Selected tier: {level_label(level)} ({level}). "
        f"Core intervention intent: {(state.get('intervention_plan') or {}).get('core_intent', '')}. "
        f"Selected plan title: {plan.get('title', '')}. "
        f"Memory01 object inventory, object relationships, behavior tendencies, and lifestyle mismatch cues: {space_summary}. "
        f"Long-term user memory cues: {long_term_context}. "
        f"Desired lifestyle: {aspiration}. Current friction: {current_state}. "
        f"Visible intervention changes: {changes}. First steps: {first_steps}. "
        f"Recommended objects or constraints: {recommendations}."
    )

    if level == "low_budget":
        style_direction = (
            "Keep the user's existing style and make budget-conscious visual improvements: smarter grouping, clearer "
            "task zones, reused existing objects, and at most 1-2 inexpensive anchors if they are present in the selected "
            "plan, such as a tray, cable clip, small textile, simple lamp, poster, or compact organizer."
        )
    elif level == "standard_budget":
        style_direction = (
            "Choose one clear, feasible style direction that fits the room and user cues: Bauhaus, Memphis, New Chinese, "
            "Industrial, Cream, or Biophilic/greenery. Make it visibly present through palette, lighting, materials, and "
            "2-3 practical anchor objects such as a warm lamp, compact stool/chair, small plant, textile/cushion, tray, "
            "basket, poster, or desk organizer. Keep the room lived-in and recognizable."
        )
    else:
        style_direction = (
            "Choose one strong but realistic style direction that fits the room and user cues: Bauhaus, Memphis, New Chinese, "
            "Industrial, Cream, or Biophilic/greenery. Make the style clearly visible through lighting, palette, materials, "
            "zoning, and 2-3 feasible anchor objects such as a statement chair, layered lamp, plant cluster, rug/textile, "
            "wall accent, modular shelving, or side table. Preserve architecture and major room identity."
        )

    base_xml = f"""<image_edit_prompt id="P003-{level}-fallback">
  <task>
    Edit the provided input image into a photorealistic after-image based on the selected NestAI intervention.
  </task>
  <source_image_interpretation>
    Use the input image as the fixed visual base. Preserve the original camera angle, perspective, room proportions, major furniture layout, object scale, and recognizable identity of the space.
  </source_image_interpretation>
  <must_preserve>
    <item>Do not change wall positions, wall openings, room boundaries, ceiling height, windows, doors, ceiling, or floor structure.</item>
    <item>Do not expand the room or create impossible extra space.</item>
    <item>Keep the visual result recognizably the same room.</item>
    <item>Preserve identity-bearing personal objects from Memory01, such as photos, handmade items, plush toys, flowers, camera, daily care objects, drinks, and core work devices, unless the selected intervention explicitly moves or removes them.</item>
  </must_preserve>
  <memory01_visual_continuity>
    Use Memory01 object inventory, object relationships, behavior tendencies, and lifestyle mismatch cues to decide what should be preserved, regrouped, moved, displayed, or visually softened.
  </memory01_visual_continuity>
  <selected_intervention>
    {selected_intervention}
  </selected_intervention>
  <object_relationship_changes>
    Make the selected intervention visible through object-cluster relationships: work/study cluster, food/drink support cluster, self-care cluster, memory/display cluster, and comfort/identity objects should become better positioned for the selected lifestyle without erasing the room's identity.
  </object_relationship_changes>
  <style_direction>
    {style_direction}
  </style_direction>
  <rendering_requirements>
    <item>Photorealistic interior image edit.</item>
    <item>Natural lighting and realistic materials consistent with the original photo.</item>
    <item>Make the chosen style direction visibly legible, not just a subtle tidying pass.</item>
    <item>Warm, practical, achievable, lived-in result rather than a luxury showroom.</item>
    <item>Output only the transformed after-image.</item>
  </rendering_requirements>
  <negative_constraints>
    No unrealistic architecture, no extra windows, no impossible room expansion, no people, no text, no watermark, no unrelated decor, no over-styled showroom, no generic hotel room.
  </negative_constraints>
  <final_instruction>
    Edit the input image directly according to the selected intervention while preserving the original space structure.
  </final_instruction>
</image_edit_prompt>"""

    return {
        "axonometric": base_xml.replace('id="P003-' + level + '-fallback"', 'id="P003-' + level + '-axonometric"'),
        "render1": base_xml.replace('id="P003-' + level + '-fallback"', 'id="P003-' + level + '-render1"'),
        "render2": base_xml.replace('id="P003-' + level + '-fallback"', 'id="P003-' + level + '-render2"'),
        "negative": "no unrealistic architecture, no extra windows, no impossible room expansion, no text watermark, no over-styled showroom",
    }


def fallback_intervention_plan(state: NestAIState) -> Dict[str, Any]:
    english = (state.get("constraints") or {}).get("language") == "en"
    def text(zh, en):
        return en if english else zh

    ideas = [
        ("low_budget", text("给手边留一点空白", "Make room within reach"),
         text("把一件不常用的东西暂时挪开，试试顺不顺手。", "Move one rarely used item aside for a moment."),
         text("也可以把常用的两件东西放在一起。", "Try putting two everyday items together.")),
        ("standard_budget", text("给小东西找个落脚处", "A spot for little things"),
         text("找个手边的小碟子，试着把钥匙放进去。", "Try keeping your keys on a small saucer."),
         text("也可以在进门处留一个固定的位置。", "Try a regular spot by the door.")),
        ("sufficient_budget", text("留一个安静的角落", "Find a quiet corner"),
         text("选一处坐下来，看看哪里的光最舒服。", "Sit for a moment and notice where the light feels best."),
         text("换个朝向，试试眼前少一点干扰的感觉。", "Face another way and see if it feels calmer.")),
    ]
    plan = {"core_intent": text("试一个小改变", "Try a small change")}
    for level, title, step, other in ideas:
        plan[level] = {
            "level": level, "title": title, "changes": [step],
            "diagnosis": text("先用已有的东西试一天。觉得顺手，再决定要不要添置。",
                              "Try what you have for a day before buying anything."),
            "firstSteps": [step, other], "recommendations": [],
            "estimatedTime": text("约 5 分钟", "About 5 min"),
            "costRange": text("不用花钱", "No cost"),
        }
    return plan


def normalize_intervention_plan(plan: Dict[str, Any], state: NestAIState) -> Dict[str, Any]:
    fallback = fallback_intervention_plan(state)
    normalized: Dict[str, Any] = {
        "core_intent": (
            plan.get("core_intent")
            if isinstance(plan, dict) and isinstance(plan.get("core_intent"), str)
            else fallback["core_intent"]
        )
    }

    for level in BUDGET_LEVELS:
        source = get_plan_for_level(plan, level, None)
        if not isinstance(source, dict):
            source = {}

        merged = {**fallback[level], **source, "level": level}
        for key in ("changes", "firstSteps", "recommendations"):
            if not isinstance(merged.get(key), list):
                merged[key] = fallback[level][key]

        if not isinstance(merged.get("imagePrompts"), dict):
            merged["imagePrompts"] = build_image_prompts(level, merged, state)

        normalized[level] = merged

    return normalized


def fallback_letter(state: NestAIState) -> str:
    selected_level = normalize_level(state.get("selected_level") or DEFAULT_LEVEL)
    return (
        "我记住的不是你完成了多少步骤，而是你真的回到自己的空间里，试着让它更靠近你一点。\n\n"
        f"这次你选择的是 {level_label(selected_level)} 方案。哪怕只是挪开一些东西、留出一点空白、换一种光线，"
        "它都在告诉这个房间：这里不只是被使用的地方，也是你可以慢慢安放自己的地方。\n\n"
        "如果有些步骤还没做到，也没关系。空间的改变不需要一次完成，它更像是一种很轻的对话："
        "你动一点，它回应一点。"
    )
