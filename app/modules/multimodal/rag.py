"""RAG 检索（模块 B）：素材目录 + embedding 检索。"""
from __future__ import annotations

from app.core.embedding import EmbeddingClient, hash_embed
from app.core.vector import VectorStore, create_vector_store

ASSET_CATALOG = [
    {"id": "asset-1", "title": "铭牌模板", "thumb": "https://cdn/asset-1.png", "tags": ["nameplate", "铭牌", "wood"]},
    {"id": "asset-2", "title": "亚克力灯牌", "thumb": "https://cdn/asset-2.png", "tags": ["lamp", "灯牌", "acrylic"]},
    {"id": "asset-3", "title": "木制相框", "thumb": "https://cdn/asset-3.png", "tags": ["frame", "相框", "wood"]},
]


def build_asset_store() -> VectorStore:
    # 离线用哈希向量建索引；生产用 create_vector_store("milvus") + 真实 embedding
    store = create_vector_store()
    for item in ASSET_CATALOG:
        vector = hash_embed(" ".join([item["title"], *item["tags"]]))
        store.upsert(item["id"], vector, {"title": item["title"], "thumb": item["thumb"], "tags": item["tags"]})
    return store


async def retrieve_assets(query: str, embedder: EmbeddingClient, store: VectorStore, top_k: int = 3) -> list[dict]:
    q = await embedder.embed(query)
    hits = store.search(q, top_k=top_k)
    return [
        {
            "id": h["id"],
            "title": h["metadata"]["title"],
            "thumb": h["metadata"]["thumb"],
            "tags": h["metadata"]["tags"],
        }
        for h in hits
    ]
