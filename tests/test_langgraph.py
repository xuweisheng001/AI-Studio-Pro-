"""真 LangGraph 编排测试。"""
from __future__ import annotations

import pytest

from app.modules.orchestration.graph_langgraph import run_langgraph


@pytest.mark.asyncio
async def test_langgraph_runs_to_done():
    result = await run_langgraph("做一块木质铭牌")
    assert result["status"] == "DONE"
    assert result["params"] is not None
    assert result["bom"] is not None
