"""幂等键（PostgreSQL 实现）：写操作可安全重试。"""
from __future__ import annotations

import json
from typing import Any, Awaitable, Callable

import asyncpg


class PgIdempotencyStore:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def get_or_run(self, key: str, fn: Callable[[], Awaitable[Any]]) -> Any:
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT result FROM idempotency_keys WHERE key = $1", key
            )
            if row is not None:
                return _loads(row["result"])

            result = await fn()
            inserted = await conn.fetchrow(
                "INSERT INTO idempotency_keys (key, scope, result) "
                "VALUES ($1, $2, $3::jsonb) "
                "ON CONFLICT (key) DO NOTHING RETURNING key",
                key, "tool", json.dumps(result),
            )
            if inserted is not None:
                return result
            row = await conn.fetchrow(
                "SELECT result FROM idempotency_keys WHERE key = $1", key
            )
            return _loads(row["result"]) if row else result


def _loads(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value
