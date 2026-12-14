"""Milvus 真实联调：建 collection、写入素材、检索。

前置：docker compose up -d etcd minio milvus
"""
from __future__ import annotations

import asyncio
import os

os.environ["VECTOR_PROVIDER"] = "milvus"

from app.core.embedding import MockEmbeddingClient
from app.core.vector import MilvusVectorStore
from app.modules.multimodal.rag import ASSET_CATALOG, retrieve_assets


async def main() -> None:
    store = MilvusVectorStore("http://localhost:19530", "assets", dim=64)
    embedder = MockEmbeddingClient()

    for item in ASSET_CATALOG:
        text = " ".join([item["title"], *item["tags"]])
        vec = await embedder.embed(text)
        store.upsert(item["id"], vec, {"title": item["title"], "thumb": item["thumb"], "tags": item["tags"]})

    hits = await retrieve_assets("铭牌", embedder, store, top_k=2)
    print("Milvus 检索命中:")
    for h in hits:
        print(f"  {h['title']} ({h['id']})")
    print("联调:", "通过" if hits else "未通过")


if __name__ == "__main__":
    asyncio.run(main())
