"""出站箱（PostgreSQL 实现）：事件不丢不重。"""
from __future__ import annotations

import json
from typing import Any

import asyncpg


class PgOutbox:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def publish(self, topic: str, payload: dict) -> int:
        async with self._pool.acquire() as conn:
            return await conn.fetchval(
                "INSERT INTO outbox (topic, payload, status) "
                "VALUES ($1, $2::jsonb, 'pending') RETURNING id",
                topic, json.dumps(payload),
            )

    async def pending(self) -> list[dict]:
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, topic, payload, status FROM outbox WHERE status = 'pending'"
            )
            return [
                {"id": r["id"], "topic": r["topic"], "payload": _loads(r["payload"]), "status": r["status"]}
                for r in rows
            ]

    async def mark_sent(self, event_id: int) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute("UPDATE outbox SET status = 'sent' WHERE id = $1", event_id)


def _loads(value: Any) -> Any:
    return json.loads(value) if isinstance(value, str) else value
