"""长时序断点续跑（模块 A）：状态序列化 + CheckpointStore。

生产用 LangGraph 的 AsyncPostgresSaver；此处提供同构的内存实现，
语义一致：thread_id = project_id，每次跃迁落盘，重启后可恢复。
"""
from __future__ import annotations

from typing import Optional

from app.contracts.schemas import BOM, CutParams, DesignSpec, JobResult, NestResult
from app.modules.orchestration.state import ProjectState


def serialize_state(s: ProjectState) -> dict:
    return {
        "project_id": s.project_id,
        "user_id": s.user_id,
        "intent_text": s.intent_text,
        "image": s.image,
        "status": s.status,
        "spec": s.spec.model_dump() if s.spec else None,
        "plan": s.plan,
        "idx": s.idx,
        "design": s.design,
        "material_id": s.material_id,
        "material_name": s.material_name,
        "thickness_mm": s.thickness_mm,
        "nest": s.nest.model_dump() if s.nest else None,
        "params": s.params.model_dump() if s.params else None,
        "bom": s.bom.model_dump() if s.bom else None,
        "job": s.job.model_dump() if s.job else None,
        "errors": s.errors,
        "step_count": s.step_count,
        "max_steps": s.max_steps,
        "human_required": s.human_required,
        "human_reason": s.human_reason,
        "approved": s.approved,
    }


def deserialize_state(d: dict) -> ProjectState:
    s = ProjectState(
        project_id=d["project_id"],
        user_id=d.get("user_id", "u1"),
        intent_text=d.get("intent_text", ""),
        image=d.get("image"),
        status=d.get("status", "IDEA"),
        plan=d.get("plan", []),
        idx=d.get("idx", 0),
        design=d.get("design", {}),
        material_id=d.get("material_id", ""),
        material_name=d.get("material_name", ""),
        thickness_mm=d.get("thickness_mm", 0.0),
        errors=d.get("errors", []),
        step_count=d.get("step_count", 0),
        max_steps=d.get("max_steps", 10),
        human_required=d.get("human_required", False),
        human_reason=d.get("human_reason", ""),
        approved=d.get("approved", False),
    )
    if d.get("spec"):
        s.spec = DesignSpec(**d["spec"])
    if d.get("nest"):
        s.nest = NestResult(**d["nest"])
    if d.get("params"):
        s.params = CutParams(**d["params"])
    if d.get("bom"):
        s.bom = BOM(**d["bom"])
    if d.get("job"):
        s.job = JobResult(**d["job"])
    return s


class CheckpointStore:
    def __init__(self) -> None:
        self._d: dict[str, dict] = {}

    async def save(self, state: ProjectState) -> None:
        self._d[state.project_id] = serialize_state(state)

    async def load(self, project_id: str) -> Optional[ProjectState]:
        d = self._d.get(project_id)
        return deserialize_state(d) if d else None
