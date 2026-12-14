"""断点续跑（PostgreSQL 实现）：state 存 jsonb，按 project_id upsert。"""
from __future__ import annotations

import json
from typing import Any, Optional

import asyncpg

from app.modules.orchestration.checkpoint import deserialize_state, serialize_state
from app.modules.orchestration.state import ProjectState


class PgCheckpointStore:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def save(self, state: ProjectState) -> None:
        payload = json.dumps(serialize_state(state))
        async with self._pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO checkpoints (project_id, state, updated_at) "
                "VALUES ($1, $2::jsonb, now()) "
                "ON CONFLICT (project_id) DO UPDATE "
                "SET state = EXCLUDED.state, updated_at = now()",
                state.project_id, payload,
            )

    async def load(self, project_id: str) -> Optional[ProjectState]:
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT state FROM checkpoints WHERE project_id = $1", project_id
            )
        if row is None:
            return None
        return deserialize_state(_loads(row["state"]))


def _loads(value: Any) -> Any:
    return json.loads(value) if isinstance(value, str) else value
