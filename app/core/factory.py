"""存储工厂：优先 PG，失败回退内存。

内存版与 PG 版接口一致（save/load、publish、get_or_run），
切 DSN 即切实现，业务层无感知。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import asyncpg

from app.core.idempotency import IdempotencyStore
from app.core.idempotency_pg import PgIdempotencyStore
from app.core.outbox import Outbox
from app.core.outbox_pg import PgOutbox
from app.core.pg import apply_schema, create_pool
from app.modules.orchestration.checkpoint import CheckpointStore
from app.modules.orchestration.checkpoint_pg import PgCheckpointStore


@dataclass
class Stores:
    checkpoint: Any
    outbox: Any
    idempotency: Any
    mode: str
    _pool: Optional[asyncpg.Pool] = None

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()


async def create_stores(dsn: str | None = None, prefer_pg: bool = True) -> Stores:
    if prefer_pg:
        try:
            pool = await create_pool(dsn)
            await apply_schema(pool)
            return Stores(
                checkpoint=PgCheckpointStore(pool),
                outbox=PgOutbox(pool),
                idempotency=PgIdempotencyStore(pool),
                mode="pg",
                _pool=pool,
            )
        except Exception:  # noqa: BLE001  PG 不可用则回退内存
            pass
    return Stores(
        checkpoint=CheckpointStore(),
        outbox=Outbox(),
        idempotency=IdempotencyStore(),
        mode="memory",
    )
