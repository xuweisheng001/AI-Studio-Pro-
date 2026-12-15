"""向量存储（共享基建）：内存 / Milvus 实现 + 工厂。

生产用 Milvus；内存实现用于离线/测试，接口一致：
  upsert(id, vector, metadata) / search(query, top_k) -> [{id, score, metadata}]
"""
from __future__ import annotations

import json
import math
from abc import ABC, abstractmethod


class VectorStore(ABC):
    @abstractmethod
    def upsert(self, item_id: str, vector: list[float], metadata: dict) -> None:
        """写入/更新一条向量。"""

    @abstractmethod
    def search(self, query: list[float], top_k: int = 5) -> list[dict]:
        """返回 [{id, score, metadata}]，按相似度降序。"""


class InMemoryVectorStore(VectorStore):
    def __init__(self) -> None:
        self._items: list[dict] = []

    def upsert(self, item_id: str, vector: list[float], metadata: dict) -> None:
        for it in self._items:
            if it["id"] == item_id:
                it["vector"] = vector
                it["metadata"] = metadata
                return
        self._items.append({"id": item_id, "vector": vector, "metadata": metadata})

    def search(self, query: list[float], top_k: int = 5) -> list[dict]:
        scored = [
            {"id": it["id"], "score": _cosine(query, it["vector"]), "metadata": it["metadata"]}
            for it in self._items
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]


class MilvusVectorStore(VectorStore):
    """Milvus 后端（需运行 Milvus，并安装 pymilvus）。"""

    def __init__(self, uri: str, collection: str = "assets", dim: int = 64) -> None:
        self.uri = uri
        self.collection = collection
        self.dim = dim
        self._client = None

    def _ensure(self):
        if self._client is None:
            try:
                from pymilvus import DataType, MilvusClient  # noqa: PLC0415
            except ImportError as e:
                raise RuntimeError("pymilvus 未安装，请 pip install pymilvus") from e
            self._client = MilvusClient(uri=self.uri)
            if not self._client.has_collection(self.collection):
                schema = self._client.create_schema(auto_id=False, enable_dynamic_field=False)
                schema.add_field("id", DataType.VARCHAR, is_primary=True, max_length=128)
                schema.add_field("vector", DataType.FLOAT_VECTOR, dim=self.dim)
                schema.add_field("meta", DataType.VARCHAR, max_length=4096)
                self._client.create_collection(self.collection, schema=schema, metric_type="COSINE")
                index_params = self._client.prepare_index_params()
                index_params.add_index(field_name="vector", index_type="AUTOINDEX", metric_type="COSINE")
                self._client.create_index(self.collection, index_params)
        return self._client

    def upsert(self, item_id: str, vector: list[float], metadata: dict) -> None:
        client = self._ensure()
        client.upsert(
            self.collection,
            [{"id": item_id, "vector": vector, "meta": json.dumps(metadata, ensure_ascii=False)}],
        )

    def search(self, query: list[float], top_k: int = 5) -> list[dict]:
        client = self._ensure()
        res = client.search(
            self.collection,
            data=[query],
            limit=top_k,
            output_fields=["meta"],
        )
        hits = res[0] if res else []
        out = []
        for h in hits:
            entity = h.get("entity", {})
            meta_raw = entity.get("meta") or "{}"
            out.append({"id": h["id"], "score": h["distance"], "metadata": json.loads(meta_raw)})
        return out


def create_vector_store(provider: str | None = None, dim: int = 64) -> VectorStore:
    from app.config import settings

    p = provider or settings.vector_provider
    if p == "mock":
        return InMemoryVectorStore()
    if p == "milvus":
        return MilvusVectorStore(settings.milvus_uri, settings.milvus_collection, dim)
    raise NotImplementedError(f"vector provider '{p}' 未实现")


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(x * x for x in b)) or 1.0
    return dot / (na * nb)
