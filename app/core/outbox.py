"""出站箱（共享基建）：事件不丢不重。

切片用内存队列；生产接 PostgreSQL `outbox` 表 + 独立投递器。
"""
from __future__ import annotations

import asyncio
import itertools
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Event:
    id: int
    topic: str
    payload: dict
    status: str = "pending"
    attempts: int = 0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Outbox:
    def __init__(self) -> None:
        self._events: list[Event] = []
        self._ids = itertools.count(1)
        self._lock = asyncio.Lock()

    async def publish(self, topic: str, payload: dict) -> Event:
        async with self._lock:
            ev = Event(id=next(self._ids), topic=topic, payload=payload)
            self._events.append(ev)
            return ev

    async def pending(self) -> list[Event]:
        return [e for e in self._events if e.status == "pending"]

    async def mark_sent(self, event_id: int) -> None:
        for e in self._events:
            if e.id == event_id:
                e.status = "sent"
