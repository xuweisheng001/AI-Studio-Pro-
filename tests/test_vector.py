"""向量存储：内存实现 + 工厂（Milvus）。"""
from __future__ import annotations

from app.core.vector import InMemoryVectorStore, MilvusVectorStore, create_vector_store


def test_factory_mock():
    assert isinstance(create_vector_store("mock"), InMemoryVectorStore)


def test_factory_milvus():
    # 只构造不连接，不触发网络
    assert isinstance(create_vector_store("milvus"), MilvusVectorStore)


def test_inmemory_search_orders_by_cosine():
    store = InMemoryVectorStore()
    store.upsert("a", [1.0, 0.0], {"t": "A"})
    store.upsert("b", [0.0, 1.0], {"t": "B"})
    hits = store.search([1.0, 0.0], top_k=2)
    assert hits[0]["id"] == "a"
