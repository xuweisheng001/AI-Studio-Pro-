"""模块 B 工具实现：依赖 LLM / VLM / Embedding / VectorStore 抽象，mock 为默认。"""
from __future__ import annotations

from app.contracts.schemas import DesignSpec, PreviewCheck
from app.core.embedding import EmbeddingClient, create_embedding_client
from app.core.llm import LLMClient, MockLLMClient, MockVLMClient, VLMClient
from app.core.vector import VectorStore
from app.errors import ValidationError
from app.modules.multimodal.rag import build_asset_store, retrieve_assets
from app.modules.multimodal.svg import render_svg, validate_svg

INTENT_PROMPT = "识别图片中的目标物品、推荐材料、大致尺寸(mm)与风格"
DESIGN_SCHEMA = {
    "type": "object",
    "properties": {
        "item": {"type": "string"},
        "material_hint": {"type": "string"},
        "size_mm": {"type": "array", "items": {"type": "number"}},
        "style": {"type": "string"},
        "confidence": {"type": "number"},
    },
    "required": ["item", "size_mm"],
}


def _coerce_spec(spec: dict) -> DesignSpec:
    size = spec.get("size_mm")
    if not isinstance(size, (list, tuple)) or len(size) != 2:
        size = [120.0, 80.0]
    return DesignSpec(
        item=spec.get("item") or "木质铭牌",
        material_hint=spec.get("material_hint") or "maple_3mm",
        size_mm=(float(size[0]), float(size[1])),
        style=spec.get("style") or "",
        confidence=float(spec.get("confidence") or 0.5),
    )


def generate_svg(spec: DesignSpec) -> dict:
    svg = render_svg(spec)
    issues = validate_svg(svg)
    if issues:
        raise ValidationError("; ".join(issues))
    return {"svg": svg, "preview_url": "https://mock/preview.png", "asset_refs": []}


PREVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "ok": {"type": "boolean"},
        "issues": {"type": "array", "items": {"type": "string"}},
        "score": {"type": "number"},
    },
    "required": ["ok"],
}


def _coerce_preview(result: dict) -> PreviewCheck:
    ok = bool(result.get("ok", True))
    score = result.get("score")
    score = float(score) if score is not None else (1.0 if ok else 0.0)
    score = max(0.0, min(1.0, score))  # 模型可能给 0-10 或 0-100，统一钳位到 [0,1]
    return PreviewCheck(ok=ok, issues=list(result.get("issues") or []), score=score)


def build_multimodal_tools(
    llm: LLMClient | None = None,
    vlm: VLMClient | None = None,
    embedder: EmbeddingClient | None = None,
    store: VectorStore | None = None,
) -> dict:
    llm = llm or MockLLMClient()
    vlm = vlm or MockVLMClient()
    embedder = embedder or create_embedding_client()
    store = store or build_asset_store()

    async def _intent(image: str):
        raw = await vlm.describe(image, INTENT_PROMPT)
        spec = await llm.complete_json("你是 xTool 创意助手，把描述整理成设计规格。", raw, DESIGN_SCHEMA)
        return _coerce_spec(spec)

    async def _svg(spec):
        if isinstance(spec, dict):
            spec = DesignSpec(**spec)
        return generate_svg(spec)

    async def _assets(query: str):
        return await retrieve_assets(query, embedder, store)

    async def _preview(svg: str, intent: str):
        result = await llm.complete_json(
            "你是质检助手，判断生成的设计是否符合用户意图。",
            f"用户意图：{intent}\n设计 SVG：{svg[:2000]}",
            PREVIEW_SCHEMA,
        )
        return _coerce_preview(result)

    return {
        "intent_from_image": _intent,
        "generate_svg": _svg,
        "retrieve_assets": _assets,
        "preview_check": _preview,
    }
