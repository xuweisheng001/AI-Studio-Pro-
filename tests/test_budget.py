"""P4-A3：token 预算控制，超限转人工。"""
from __future__ import annotations

import pytest

from app.modules.orchestration.graph import build_orchestrator, run_project
from app.modules.orchestration.state import ProjectState


@pytest.mark.asyncio
async def test_token_budget_exceeded_hands_off():
    orch = build_orchestrator()
    s = ProjectState(project_id="p", image="https://mock/img.jpg", token_budget=100)
    s = await orch.run(s)
    assert s.status == "HUMAN_HANDOFF"
    assert any("token budget exceeded" in e for e in s.errors)


@pytest.mark.asyncio
async def test_normal_budget_completes():
    s = await run_project(intent_text="做一块木质铭牌")
    assert s.status == "DONE"
    assert s.tokens_used <= s.token_budget
