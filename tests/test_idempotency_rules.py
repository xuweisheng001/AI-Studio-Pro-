"""写工具幂等 + 材料规则版本化。"""
from __future__ import annotations

import pytest

from app.core.idempotency import IdempotencyStore
from app.errors import UnsafeParams
from app.modules.machine.params import MaterialRule, MaterialRules, calc_params
from app.modules.machine.repo import MaterialRulesRepo
from app.modules.machine.tools import build_machine_tools


@pytest.mark.asyncio
async def test_send_job_idempotent():
    calls = {"n": 0}

    async def _do():
        calls["n"] += 1
        return {"job_id": "P2:p1", "status": "queued"}

    store = IdempotencyStore()
    key = "send:P2:p1"
    r1 = await store.get_or_run(key, _do)
    r2 = await store.get_or_run(key, _do)
    assert r1["job_id"] == r2["job_id"]
    assert calls["n"] == 1  # 只执行一次


def test_material_rules_repo_returns_latest_version():
    repo = MaterialRulesRepo()
    old = MaterialRule("P2", "maple_3mm", 3.0, 60, 300, 1, 6.0, 20, 90, "v2024.12")
    new = MaterialRule("P2", "maple_3mm", 3.0, 55, 320, 1, 6.0, 20, 90, "v2025.01")
    repo.add(new)
    assert repo.active("P2", "maple_3mm", 3.0).version == "v2025.01"
    assert repo.active("P2", "maple_3mm", 3.0).power == 55


def test_material_rules_repo_missing_raises():
    repo = MaterialRulesRepo()
    with pytest.raises(UnsafeParams):
        repo.active("P2", "steel_1mm", 1.0)


@pytest.mark.asyncio
async def test_machine_tools_use_idempotency():
    tools = build_machine_tools()
    params = calc_params("P2", "maple_3mm", 3.0, MaterialRules())
    j1 = await tools["send_job"]("P2", "p1", params)
    j2 = await tools["send_job"]("P2", "p1", params)
    assert j1.job_id == j2.job_id
