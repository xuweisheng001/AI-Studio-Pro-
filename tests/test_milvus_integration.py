"""Milvus 本地联调测试（Milvus Lite，无需 Docker）。"""
from __future__ import annotations

import pytest

from app.core.embedding import MockEmbeddingClient
from app.core.vector import MilvusVectorStore
from app.modules.multimodal.rag import ASSET_CATALOG, retrieve_assets


@pytest.mark.asyncio
async def test_milvus_local_search(tmp_path):
    uri = str(tmp_path / "milvus_lite.db")
    store = MilvusVectorStore(uri, "assets_test", dim=64)
    try:
        store._ensure()
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"本地 Milvus 不可用: {e}")

    embedder = MockEmbeddingClient()
    for item in ASSET_CATALOG:
        vec = await embedder.embed(" ".join([item["title"], *item["tags"]]))
        store.upsert(item["id"], vec, {"title": item["title"], "thumb": item["thumb"], "tags": item["tags"]})

    hits = await retrieve_assets("铭牌", embedder, store, top_k=2)
    assert hits, "应命中素材"
    assert hits[0]["title"] == "铭牌模板"
