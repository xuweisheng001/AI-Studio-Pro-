"""RAG 检索：素材命中排序。"""
from __future__ import annotations

import pytest

from app.core.embedding import MockEmbeddingClient
from app.modules.multimodal.rag import build_asset_store, retrieve_assets


@pytest.mark.asyncio
async def test_retrieve_assets_ranks_relevant():
    embedder = MockEmbeddingClient()
    store = build_asset_store()
    hits = await retrieve_assets("铭牌", embedder, store, top_k=3)
    assert hits, "应命中素材"
    assert hits[0]["title"] == "铭牌模板"
