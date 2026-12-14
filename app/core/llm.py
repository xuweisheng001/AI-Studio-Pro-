"""模型适配器（共享基建）：LLM / VLM 客户端抽象 + provider 注册表。

内置 provider：mock / qwen / openai / vllm（后三者均为 OpenAI 兼容接口）。
新增模型只需实现 LLMClient / VLMClient 并 register 一个名字。
"""
from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Callable

import httpx

from app.core.cost import estimate_cost
from app.core.langfuse import LANGFUSE


class LLMClient(ABC):
    @abstractmethod
    async def complete(self, system: str, user: str) -> str:
        """文本补全。"""

    @abstractmethod
    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        """结构化 JSON 输出（按 schema 约束）。"""


class VLMClient(ABC):
    @abstractmethod
    async def describe(self, image: str, prompt: str) -> str:
        """视觉理解：图像 → 文本描述。"""


class MockLLMClient(LLMClient):
    async def complete(self, system: str, user: str) -> str:
        return "mock"

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        return {
            "item": "木质铭牌",
            "material_hint": "maple_3mm",
            "size_mm": [120.0, 80.0],
            "style": "简约雕刻",
            "confidence": 0.9,
        }


class MockVLMClient(VLMClient):
    async def describe(self, image: str, prompt: str) -> str:
        return "木质铭牌"


class OpenAICompatLLMClient(LLMClient):
    """OpenAI 兼容 chat/completions（通义千问 / OpenAI / vLLM 等）。"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
        )
        self.model = model

    async def complete(self, system: str, user: str) -> str:
        span = LANGFUSE.start_span("llm.complete", version="v4")
        span.model = self.model
        resp = await self._client.post(
            "chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        self._record_usage(span, data)
        return data["choices"][0]["message"]["content"]

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        span = LANGFUSE.start_span("llm.complete_json", version="v4")
        span.model = self.model
        # OpenAI 兼容 json_object 模式要求消息中出现 "json" 字样
        schema_hint = json.dumps(schema, ensure_ascii=False)
        system = f"{system}\n请严格输出 JSON 对象，字段必须符合该 JSON Schema：{schema_hint}"
        resp = await self._client.post(
            "chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        data = resp.json()
        self._record_usage(span, data)
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)

    @staticmethod
    def _record_usage(span, data: dict) -> None:
        usage = data.get("usage", {})
        ti = usage.get("prompt_tokens", 0)
        to = usage.get("completion_tokens", 0)
        span.log(tokens_in=ti, tokens_out=to, cost=estimate_cost(ti, to, span.model))
        span.end()

    async def aclose(self) -> None:
        await self._client.aclose()


class OpenAICompatVLMClient(VLMClient):
    """OpenAI 兼容多模态 content（qwen-vl / gpt-4o 视觉 / 本地 VLM）。"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
            transport=transport,
        )
        self.model = model

    async def describe(self, image: str, prompt: str) -> str:
        content: list[dict] = [{"type": "text", "text": prompt}]
        if image.startswith("data:"):
            content.append({"type": "image_url", "image_url": {"url": image}})
        elif image.startswith(("http://", "https://")):
            content.append({"type": "image_url", "image_url": {"url": image}})
        else:
            content.append(
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}}
            )
        span = LANGFUSE.start_span("vlm.describe", version="v4")
        span.model = self.model
        resp = await self._client.post(
            "chat/completions",
            json={"model": self.model, "messages": [{"role": "user", "content": content}]},
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        ti = usage.get("prompt_tokens", 0)
        to = usage.get("completion_tokens", 0)
        span.log(tokens_in=ti, tokens_out=to, cost=estimate_cost(ti, to, self.model))
        span.end()
        return data["choices"][0]["message"]["content"]

    async def aclose(self) -> None:
        await self._client.aclose()


def _dashscope_llm() -> LLMClient:
    from app.config import settings

    return OpenAICompatLLMClient(
        settings.dashscope_base_url, settings.dashscope_api_key, settings.llm_model
    )


def _dashscope_vlm() -> VLMClient:
    from app.config import settings

    return OpenAICompatVLMClient(
        settings.dashscope_base_url, settings.dashscope_api_key, settings.vlm_model
    )


def _openai_llm() -> LLMClient:
    return OpenAICompatLLMClient(
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        os.getenv("OPENAI_API_KEY", ""),
        os.getenv("OPENAI_MODEL", "gpt-4o"),
    )


def _openai_vlm() -> VLMClient:
    return OpenAICompatVLMClient(
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        os.getenv("OPENAI_API_KEY", ""),
        os.getenv("OPENAI_MODEL", "gpt-4o"),
    )


def _vllm_llm() -> LLMClient:
    return OpenAICompatLLMClient(
        os.getenv("VLLM_BASE_URL", "http://localhost:8000/v1"),
        os.getenv("VLLM_API_KEY", ""),
        os.getenv("LLM_MODEL", "qwen2.5-72b-instruct"),
    )


def _edge_llm() -> LLMClient:
    from app.config import settings

    return OpenAICompatLLMClient(settings.edge_base_url, "", settings.edge_llm_model, timeout=1.0)


def _edge_vlm() -> VLMClient:
    from app.config import settings

    return OpenAICompatVLMClient(settings.edge_base_url, "", settings.edge_vlm_model, timeout=1.0)


LLM_PROVIDERS: dict[str, Callable[[], LLMClient]] = {
    "mock": MockLLMClient,
    "qwen": _dashscope_llm,
    "openai": _openai_llm,
    "vllm": _vllm_llm,
    "edge": _edge_llm,
}

VLM_PROVIDERS: dict[str, Callable[[], VLMClient]] = {
    "mock": MockVLMClient,
    "qwen": _dashscope_vlm,
    "openai": _openai_vlm,
    "edge": _edge_vlm,
}


def register_llm_provider(name: str, factory: Callable[[], LLMClient]) -> None:
    LLM_PROVIDERS[name] = factory


def register_vlm_provider(name: str, factory: Callable[[], VLMClient]) -> None:
    VLM_PROVIDERS[name] = factory


def create_llm_client(provider: str | None = None) -> LLMClient:
    from app.config import settings

    p = provider or settings.llm_provider
    if p not in LLM_PROVIDERS:
        raise NotImplementedError(f"LLM provider '{p}' 未注册")
    return LLM_PROVIDERS[p]()


def create_vlm_client(provider: str | None = None) -> VLMClient:
    from app.config import settings

    p = provider or settings.vlm_provider
    if p not in VLM_PROVIDERS:
        raise NotImplementedError(f"VLM provider '{p}' 未注册")
    return VLM_PROVIDERS[p]()
