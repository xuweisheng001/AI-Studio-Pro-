"""机器客户端适配器（模块 C）：mock / HTTP 双实现 + 端侧安全闭环。

关键约束：提交前强制 edge_safety_check 二次校验，越界即拒，不触达网络。
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from app.contracts.schemas import CutParams, JobResult
from app.errors import UnsafeParams
from app.modules.machine.edge import EdgeQueue
from app.modules.machine.params import edge_safety_check


class MachineClient(ABC):
    @abstractmethod
    async def submit_job(self, machine: str, project_id: str, params: CutParams) -> JobResult:
        """下发加工任务（幂等，端侧安全校验）。"""


class MockMachineClient(MachineClient):
    async def submit_job(self, machine: str, project_id: str, params: CutParams) -> JobResult:
        if not edge_safety_check(params):
            raise UnsafeParams("edge safety check failed")
        return JobResult(job_id=f"{machine}:{project_id}", status="queued")


class HttpMachineClient(MachineClient):
    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        timeout: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
        offline_queue: EdgeQueue | None = None,
        offline_enabled: bool = True,
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx.AsyncClient(
            base_url=base_url, headers=headers, timeout=timeout, transport=transport
        )
        self.offline_queue = offline_queue or EdgeQueue()
        self.offline_enabled = offline_enabled

    async def submit_job(self, machine: str, project_id: str, params: CutParams) -> JobResult:
        if not edge_safety_check(params):
            raise UnsafeParams("edge safety check failed")
        payload = {
            "machine": machine,
            "project_id": project_id,
            "params": params.model_dump(),
        }
        job_id = f"{machine}:{project_id}"
        try:
            resp = await self._client.post("jobs", json=payload)
            resp.raise_for_status()
            return JobResult(**resp.json())
        except (httpx.ConnectError, httpx.TransportError):
            # 断网降级：已确认任务落本地队列，网络恢复后重投
            if not self.offline_enabled:
                raise
            self.offline_queue.enqueue({"job_id": job_id, "status": "queued_offline", "payload": payload})
            return JobResult(job_id=job_id, status="queued_offline")

    async def aclose(self) -> None:
        await self._client.aclose()


def create_machine_client(provider: str | None = None) -> MachineClient:
    from app.config import settings

    p = provider or settings.machine_provider
    if p == "mock":
        return MockMachineClient()
    if p == "http":
        return HttpMachineClient(settings.machine_api_url, settings.machine_api_key)
    raise NotImplementedError(f"machine provider '{p}' 未实现")
