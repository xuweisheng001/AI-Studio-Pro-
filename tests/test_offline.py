"""P4-C5：端侧断网降级。"""
from __future__ import annotations

import httpx
import pytest

from app.modules.machine.client import HttpMachineClient
from app.modules.machine.edge import EdgeQueue
from app.modules.machine.params import MaterialRules, calc_params


def _valid_params():
    return calc_params("P2", "maple_3mm", 3.0, MaterialRules())


@pytest.mark.asyncio
async def test_offline_fallback_enqueues_job():
    queue = EdgeQueue()

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down")

    client = HttpMachineClient("http://machine", transport=httpx.MockTransport(handler), offline_queue=queue)
    job = await client.submit_job("P2", "p1", _valid_params())
    assert job.status == "queued_offline"
    assert len(queue.pending()) == 1
    assert queue.pending()[0]["job_id"] == "P2:p1"


@pytest.mark.asyncio
async def test_offline_disabled_raises_on_network_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down")

    client = HttpMachineClient("http://machine", transport=httpx.MockTransport(handler), offline_enabled=False)
    with pytest.raises(httpx.ConnectError):
        await client.submit_job("P2", "p1", _valid_params())


@pytest.mark.asyncio
async def test_edge_queue_dedupe():
    q = EdgeQueue()
    q.enqueue({"job_id": "P2:p1", "status": "queued_offline"})
    q.enqueue({"job_id": "P2:p1", "status": "queued_offline"})
    assert len(q.pending()) == 1
