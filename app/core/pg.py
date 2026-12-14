"""PostgreSQL 连接与建表（共享基建）。"""
from __future__ import annotations

import os
from pathlib import Path

import asyncpg

DEFAULT_DSN = os.getenv("PG_DSN", "postgresql://aisp:aisp@localhost:5433/aisp")


async def create_pool(dsn: str | None = None) -> asyncpg.Pool:
    return await asyncpg.create_pool(dsn or DEFAULT_DSN, min_size=1, max_size=5)


async def apply_schema(pool: asyncpg.Pool, schema_path: str | Path = "db/schema.sql") -> None:
    sql = Path(schema_path).read_text(encoding="utf-8")
    async with pool.acquire() as conn:
        for stmt in sql.split(";"):
            stmt = stmt.strip()
            if stmt:
                await conn.execute(stmt)
