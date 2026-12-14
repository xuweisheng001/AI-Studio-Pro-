"""工具框架（共享基建）：注册、超时、重试、熔断、幂等。

业务模块只写"做什么"，可靠性由框架保证。
纯标准库实现，避免额外依赖；生产可替换为 tenacity + pybreaker。
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Awaitable, Callable

from app.errors import CircuitOpenError, ToolError

logger = logging.getLogger("aisp.toolkit")


class Tool:
    def __init__(
        self,
        name: str,
        func: Callable[..., Awaitable[Any]],
        *,
        retries: int = 3,
        timeout: float = 3.0,
        idempotent: bool = False,
        fail_max: int = 5,
        reset_timeout: float = 30.0,
    ) -> None:
        self.name = name
        self.func = func
        self.retries = retries
        self.timeout = timeout
        self.idempotent = idempotent
        self.fail_max = fail_max
        self.reset_timeout = reset_timeout
        self._failures = 0
        self._opened_at: float | None = None
        self._lock = asyncio.Lock()

    async def call(self, *args: Any, **kwargs: Any) -> Any:
        if self._opened_at and (time.monotonic() - self._opened_at) < self.reset_timeout:
            raise CircuitOpenError(f"circuit open for tool {self.name}")
        last_exc: Exception | None = None
        for attempt in range(self.retries):
            try:
                result = await asyncio.wait_for(self.func(*args, **kwargs), timeout=self.timeout)
                await self._record_success()
                return result
            except asyncio.TimeoutError as e:
                last_exc = e
                logger.warning("tool %s timeout attempt %d", self.name, attempt + 1)
            except Exception as e:  # noqa: BLE001
                last_exc = e
                logger.warning("tool %s error attempt %d: %s", self.name, attempt + 1, e)
            if attempt < self.retries - 1:
                await asyncio.sleep(min(2 ** attempt, 5))
        await self._record_failure()
        raise ToolError(f"tool {self.name} failed: {last_exc}")

    async def _record_success(self) -> None:
        async with self._lock:
            self._failures = 0

    async def _record_failure(self) -> None:
        async with self._lock:
            self._failures += 1
            if self._failures >= self.fail_max:
                self._opened_at = time.monotonic()
                self._failures = 0
                logger.error("circuit opened for tool %s", self.name)


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise ToolError(f"unknown tool: {name}")
        return self._tools[name]
