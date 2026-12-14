"""断点续跑（Checkpoint）：模拟服务重启后恢复。"""
from __future__ import annotations

import pytest

from app.modules.orchestration.checkpoint import CheckpointStore, deserialize_state, serialize_state
from app.modules.orchestration.graph import build_orchestrator
from app.modules.orchestration.state import ProjectState


def test_serialize_roundtrip():
    s = ProjectState(project_id="p", intent_text="铭牌", status="DONE")
    assert deserialize_state(serialize_state(s)).project_id == "p"


@pytest.mark.asyncio
async def test_resume_after_restart():
    store = CheckpointStore()
    orch = build_orchestrator()

    s = ProjectState(project_id="p", intent_text="做个铭牌", human_required=True, human_reason="新材料")
    s = await orch.run(s)
    assert s.status == "AWAIT_USER_CONFIRM"
    await store.save(s)

    # 模拟重启：新 orchestrator + 从检查点恢复
    recovered = await store.load("p")
    assert recovered is not None and recovered.status == "AWAIT_USER_CONFIRM"
    fresh_orch = build_orchestrator()
    recovered = await fresh_orch.resume(recovered, approved=True)
    assert recovered.status == "DONE"
