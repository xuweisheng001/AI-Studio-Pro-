"""PG 集成测试 fixture：起库可用则运行，否则跳过。"""
from __future__ import annotations

import os
from pathlib import Path

import asyncpg
import pytest
import pytest_asyncio

DSN = os.getenv("PG_TEST_DSN", "postgresql://aisp:aisp@localhost:5433/aisp")


@pytest_asyncio.fixture
async def pg():
    try:
        pool = await asyncpg.create_pool(DSN, min_size=1, max_size=3, timeout=5)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"Postgres not available: {e}")
    async with pool.acquire() as conn:
        await conn.execute(
            "DROP TABLE IF EXISTS audit_events, outbox, idempotency_keys, "
            "tool_invocations, material_rules, checkpoints, projects CASCADE"
        )
        schema = Path("db/schema.sql").read_text(encoding="utf-8")
        for stmt in schema.split(";"):
            stmt = stmt.strip()
            if stmt:
                await conn.execute(stmt)
    yield pool
    await pool.close()
