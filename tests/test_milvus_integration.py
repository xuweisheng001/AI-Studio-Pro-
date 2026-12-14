"""Milvus 真实联调测试（不可达则跳过）。"""
from __future__ import annotations

import pytest

from app.core.embedding import MockEmbeddingClient
from app.core.vector import MilvusVectorStore
from app.modules.multimodal.rag import ASSET_CATALOG, retrieve_assets


@pytest.mark.asyncio
async def test_milvus_search_if_available():
    store = MilvusVectorStore("http://localhost:19530", "assets_test", dim=64)
    try:
        store._ensure()
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"Milvus 不可达: {e}")

    embedder = MockEmbeddingClient()
    for item in ASSET_CATALOG:
        vec = await embedder.embed(" ".join([item["title"], *item["tags"]]))
        store.upsert(item["id"], vec, {"title": item["title"], "thumb": item["thumb"], "tags": item["tags"]})

    hits = await retrieve_assets("铭牌", embedder, store, top_k=2)
    assert hits, "应命中素材"
    assert hits[0]["title"] == "铭牌模板"
