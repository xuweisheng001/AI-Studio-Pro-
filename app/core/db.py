"""持久化（共享基建）。

切片阶段使用内存存储；生产替换为 asyncpg 连接池（见 docs 的 lifespan 示例）。
DDL 见 db/schema.sql。
"""
from __future__ import annotations


class MemoryStore:
    """最小键值存储，供切片/测试使用。"""

    def __init__(self) -> None:
        self._data: dict[str, dict] = {}

    async def put(self, key: str, value: dict) -> None:
        self._data[key] = value

    async def get(self, key: str) -> dict | None:
        return self._data.get(key)
