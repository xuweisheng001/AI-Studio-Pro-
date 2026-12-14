"""API 全链路接 PG：请求 → 编排 → 状态落 checkpoints → 事件落 outbox。"""
from __future__ import annotations

import asyncio

import asyncpg
import pytest
from fastapi.testclient import TestClient

from app.main import app

DSN = "postgresql://aisp:aisp@localhost:5433/aisp"


def test_api_e2e_persists_to_pg():
    with TestClient(app) as client:
        r = client.post("/api/v1/projects", json={"project_id": "e2e-pg"})
        assert r.status_code == 200
        r = client.post("/api/v1/projects/e2e-pg/chat", json={"intent_text": "做个枫木铭牌"})
        assert r.status_code == 200
        assert r.json()["status"] == "DONE"
        mode = client.app.state.stores.mode

    if mode != "pg":
        pytest.skip("Postgres not available, skipped PG assertions")

    async def check():
        conn = await asyncpg.connect(DSN)
        try:
            ckpt = await conn.fetchval(
                "SELECT count(*) FROM checkpoints WHERE project_id = 'e2e-pg'"
            )
            out = await conn.fetchval(
                "SELECT count(*) FROM outbox WHERE payload->>'project_id' = 'e2e-pg'"
            )
            return ckpt, out
        finally:
            await conn.close()

    ckpt, out = asyncio.run(check())
    assert ckpt >= 1
    assert out >= 1
