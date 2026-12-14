"""幂等键（共享基建）：写操作可安全重试。

切片用内存实现；生产接 PostgreSQL 的 `idempotency_keys` 表。
"""
from __future__ import annotations

import uuid
from typing import Any, Awaitable, Callable


def new_idempotency_key(scope: str) -> str:
    return f"{scope}:{uuid.uuid4().hex}"


class IdempotencyStore:
    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    async def get_or_run(self, key: str, fn: Callable[[], Awaitable[Any]]) -> Any:
        if key in self._store:
            return self._store[key]
        result = await fn()
        self._store[key] = result
        return result
