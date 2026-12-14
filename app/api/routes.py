"""项目 API：创建 / 对话 / 状态查询 / 人工恢复（含 Checkpoint 断点续跑）。"""
from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.outbox import Outbox
from app.core.observability import new_trace_id
from app.modules.orchestration.checkpoint import CheckpointStore, serialize_state
from app.modules.orchestration.graph import build_orchestrator
from app.modules.orchestration.state import ProjectState

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])

_PROJECTS: dict[str, ProjectState] = {}
_LOCK = asyncio.Lock()
_ORCHESTRATOR = build_orchestrator()
_CHECKPOINT = CheckpointStore()
_OUTBOX = Outbox()


def configure_stores(checkpoint, outbox) -> None:
    """由 lifespan 注入 PG 或内存实现。"""
    global _CHECKPOINT, _OUTBOX
    _CHECKPOINT = checkpoint
    _OUTBOX = outbox


class CreateProjectIn(BaseModel):
    project_id: str
    user_id: str = "u1"


class ChatIn(BaseModel):
    intent_text: str = ""
    image: Optional[str] = None


class ResumeIn(BaseModel):
    approved: bool


async def _load(project_id: str) -> ProjectState | None:
    if project_id in _PROJECTS:
        return _PROJECTS[project_id]
    return await _CHECKPOINT.load(project_id)  # 内存未命中 → 从检查点恢复（模拟重启）


@router.post("")
async def create_project(body: CreateProjectIn):
    async with _LOCK:
        if body.project_id in _PROJECTS:
            raise HTTPException(409, detail="project exists")
        _PROJECTS[body.project_id] = ProjectState(project_id=body.project_id, user_id=body.user_id)
    return {"project_id": body.project_id, "status": "IDEA"}


@router.post("/{project_id}/chat")
async def chat(project_id: str, body: ChatIn):
    state = await _load(project_id)
    if state is None:
        raise HTTPException(404, detail="project not found")
    new_trace_id()
    state.intent_text = body.intent_text
    state.image = body.image
    state = await _ORCHESTRATOR.run(state)
    async with _LOCK:
        _PROJECTS[project_id] = state
    await _CHECKPOINT.save(state)
    await _OUTBOX.publish("project.updated", {"project_id": project_id, "status": state.status})
    return serialize_state(state)


@router.get("/{project_id}")
async def get_project(project_id: str):
    state = await _load(project_id)
    if state is None:
        raise HTTPException(404, detail="project not found")
    return serialize_state(state)


@router.post("/{project_id}/resume")
async def resume(project_id: str, body: ResumeIn):
    state = await _load(project_id)
    if state is None:
        raise HTTPException(404, detail="project not found")
    state = await _ORCHESTRATOR.resume(state, body.approved)
    async with _LOCK:
        _PROJECTS[project_id] = state
    await _CHECKPOINT.save(state)
    return serialize_state(state)
