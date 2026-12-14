"""Embedding 客户端适配器（共享基建）：mock / qwen / openai / vllm。"""
from __future__ import annotations

import hashlib
import math
import os
from abc import ABC, abstractmethod
from typing import Callable

import httpx


class EmbeddingClient(ABC):
    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """文本 → 向量。"""


def hash_embed(text: str, dim: int = 64) -> list[float]:
    """确定性哈希向量（字符 bigram），离线可用。"""
    v = [0.0] * dim
    s = text.lower()
    grams = [s[i : i + 2] for i in range(len(s) - 1)] + list(s)
    for g in grams:
        h = int(hashlib.md5(g.encode("utf-8")).hexdigest(), 16) % dim
        v[h] += 1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


class MockEmbeddingClient(EmbeddingClient):
    """确定性哈希向量，离线可用，用于检索逻辑验证。"""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim

    async def embed(self, text: str) -> list[float]:
        return hash_embed(text, self.dim)


class OpenAICompatEmbeddingClient(EmbeddingClient):
    """OpenAI 兼容 /embeddings（通义千问 / OpenAI / vLLM）。"""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.model = model

    async def embed(self, text: str) -> list[float]:
        resp = await self._client.post(
            "embeddings", json={"model": self.model, "input": text}
        )
        resp.raise_for_status()
        return resp.json()["data"][0]["embedding"]

    async def aclose(self) -> None:
        await self._client.aclose()


def _dashscope_embedding() -> EmbeddingClient:
    from app.config import settings

    return OpenAICompatEmbeddingClient(
        settings.dashscope_base_url, settings.dashscope_api_key, settings.embedding_model
    )


EMBEDDING_PROVIDERS: dict[str, Callable[[], EmbeddingClient]] = {
    "mock": MockEmbeddingClient,
    "qwen": _dashscope_embedding,
}


def register_embedding_provider(name: str, factory: Callable[[], EmbeddingClient]) -> None:
    EMBEDDING_PROVIDERS[name] = factory


def create_embedding_client(provider: str | None = None) -> EmbeddingClient:
    from app.config import settings

    p = provider or settings.embedding_provider
    if p not in EMBEDDING_PROVIDERS:
        raise NotImplementedError(f"embedding provider '{p}' 未注册")
    return EMBEDDING_PROVIDERS[p]()
