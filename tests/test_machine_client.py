"""机器客户端：端侧安全闭环 + HTTP 适配器。"""
from __future__ import annotations

import httpx
import pytest

from app.contracts.schemas import JobResult
from app.errors import UnsafeParams
from app.modules.machine.client import HttpMachineClient, MockMachineClient
from app.modules.machine.params import MaterialRules, calc_params


def _valid_params():
    return calc_params("P2", "maple_3mm", 3.0, MaterialRules())


@pytest.mark.asyncio
async def test_mock_client_submits_valid_job():
    job = await MockMachineClient().submit_job("P2", "p1", _valid_params())
    assert job.job_id == "P2:p1"
    assert job.status == "queued"


@pytest.mark.asyncio
async def test_edge_safety_rejects_tampered_params():
    bad = _valid_params().model_copy(update={"power": 999})
    with pytest.raises(UnsafeParams):
        await MockMachineClient().submit_job("P2", "p1", bad)


@pytest.mark.asyncio
async def test_http_client_posts_and_parses():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["json"] = request.headers.get("authorization")
        seen["body"] = request.json if hasattr(request, "json") else None
        return httpx.Response(200, json={"job_id": "P2:p1", "status": "queued"})

    client = HttpMachineClient("http://machine", api_key="k", transport=httpx.MockTransport(handler))
    job = await client.submit_job("P2", "p1", _valid_params())
    assert isinstance(job, JobResult)
    assert job.job_id == "P2:p1"
    assert seen["json"] == "Bearer k"


@pytest.mark.asyncio
async def test_http_client_safety_before_network():
    bad = _valid_params().model_copy(update={"power": 999})

    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("should not reach network")

    client = HttpMachineClient("http://machine", transport=httpx.MockTransport(handler))
    with pytest.raises(UnsafeParams):
        await client.submit_job("P2", "p1", bad)
