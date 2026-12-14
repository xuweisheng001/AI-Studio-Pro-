"""机器客户端适配器（模块 C）：mock / HTTP 双实现 + 端侧安全闭环。

关键约束：提交前强制 edge_safety_check 二次校验，越界即拒，不触达网络。
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from app.contracts.schemas import CutParams, JobResult
from app.errors import UnsafeParams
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
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx.AsyncClient(
            base_url=base_url, headers=headers, timeout=timeout, transport=transport
        )

    async def submit_job(self, machine: str, project_id: str, params: CutParams) -> JobResult:
        if not edge_safety_check(params):
            raise UnsafeParams("edge safety check failed")
        resp = await self._client.post(
            "jobs",
            json={
                "machine": machine,
                "project_id": project_id,
                "params": params.model_dump(),
            },
        )
        resp.raise_for_status()
        return JobResult(**resp.json())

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
