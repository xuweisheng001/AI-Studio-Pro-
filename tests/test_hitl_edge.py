"""人工介入（HITL）与端侧安全校验。"""
from __future__ import annotations

import pytest

from app.modules.machine.params import calc_params, edge_safety_check, MaterialRules
from app.modules.orchestration.graph import build_orchestrator
from app.modules.orchestration.state import ProjectState


@pytest.mark.asyncio
async def test_high_risk_confirm_awaits_human():
    orch = build_orchestrator()
    s = ProjectState(project_id="p", intent_text="做个铭牌", human_required=True, human_reason="首次使用新材料")
    s = await orch.run(s)
    assert s.status == "AWAIT_USER_CONFIRM"
    s = await orch.resume(s, approved=True)
    assert s.status == "DONE"


@pytest.mark.asyncio
async def test_human_reject_hands_off():
    orch = build_orchestrator()
    s = ProjectState(project_id="p", intent_text="做个铭牌", human_required=True)
    s = await orch.run(s)
    s = await orch.resume(s, approved=False)
    assert s.status == "HUMAN_HANDOFF"


def test_edge_safety_check_rejects_out_of_bounds():
    p = calc_params("P2", "maple_3mm", 3.0, MaterialRules())
    assert edge_safety_check(p) is True
    bad = p.model_copy(update={"power": 999})
    assert edge_safety_check(bad) is False
