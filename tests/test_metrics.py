"""可观测指标：工具埋点 + /metrics 端点。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.main import app
from app.modules.orchestration.graph import build_orchestrator
from app.modules.orchestration.state import ProjectState


@pytest.mark.asyncio
async def test_tool_metrics_recorded():
    orch = build_orchestrator()
    await orch.run(ProjectState(project_id="m", intent_text="铭牌"))
    v = REGISTRY.get_sample_value("aisp_tool_calls_total", {"tool": "calc_params", "status": "ok"})
    assert v is not None and v >= 1


def test_metrics_endpoint():
    with TestClient(app) as client:
        client.get("/health")
        r = client.get("/metrics")
    assert r.status_code == 200
    assert "aisp_tool_calls_total" in r.text
    assert "aisp_api_requests_total" in r.text
