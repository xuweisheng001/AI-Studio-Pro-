"""PostgreSQL 持久化集成测试（幂等 / outbox / checkpoint）。"""
from __future__ import annotations

import pytest

from app.core.idempotency_pg import PgIdempotencyStore
from app.core.outbox_pg import PgOutbox
from app.modules.orchestration.checkpoint_pg import PgCheckpointStore
from app.modules.orchestration.state import ProjectState


@pytest.mark.asyncio
async def test_pg_idempotency_runs_once(pg):
    store = PgIdempotencyStore(pg)
    calls = {"n": 0}

    async def do():
        calls["n"] += 1
        return {"job_id": "P2:p1"}

    r1 = await store.get_or_run("send:P2:p1", do)
    r2 = await store.get_or_run("send:P2:p1", do)
    assert r1 == r2 == {"job_id": "P2:p1"}
    assert calls["n"] == 1


@pytest.mark.asyncio
async def test_pg_outbox_publish_and_mark_sent(pg):
    ob = PgOutbox(pg)
    eid = await ob.publish("project.updated", {"project_id": "p1", "status": "DONE"})
    pending = await ob.pending()
    assert any(e["id"] == eid for e in pending)
    await ob.mark_sent(eid)
    assert all(e["id"] != eid for e in await ob.pending())


@pytest.mark.asyncio
async def test_pg_checkpoint_roundtrip(pg):
    cp = PgCheckpointStore(pg)
    s = ProjectState(project_id="p1", intent_text="铭牌", status="AWAIT_USER_CONFIRM")
    await cp.save(s)
    got = await cp.load("p1")
    assert got is not None
    assert got.status == "AWAIT_USER_CONFIRM"
