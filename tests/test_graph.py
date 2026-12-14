"""垂直切片测试：IDEA → DONE 全链路。"""
from __future__ import annotations

import pytest

from app.modules.orchestration.graph import run_project


@pytest.mark.asyncio
async def test_text_slice_runs_to_done():
    s = await run_project(intent_text="做一个枫木铭牌")
    assert s.status == "DONE"
    assert s.spec is not None
    assert s.design.get("svg")
    assert s.params is not None
    assert s.params.power <= s.params.max_power
    assert s.bom is not None and len(s.bom.items) == 1
    assert s.job is not None and s.job.status == "queued"


@pytest.mark.asyncio
async def test_image_slice_runs_to_done():
    s = await run_project(image="https://mock/photo.jpg")
    assert s.status == "DONE"
    assert s.spec.item == "木质铭牌"
