"""模型适配器（共享基建）：LLM / VLM 客户端抽象 + mock / 通义千问实现。

模块 B 只依赖接口；LLM_PROVIDER / VLM_PROVIDER 切换实现：
  mock → Mock 客户端（测试/离线）
  qwen → DashScope OpenAI 兼容接口（通义千问）
"""
from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod

import httpx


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
    """OpenAI 兼容 chat/completions（通义千问 / vLLM 等）。"""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self.model = model

    async def complete(self, system: str, user: str) -> str:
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
        return resp.json()["choices"][0]["message"]["content"]

    async def complete_json(self, system: str, user: str, schema: dict) -> dict:
        # DashScope 要求消息中必须出现 "json" 字样才允许 json_object 模式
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
        content = resp.json()["choices"][0]["message"]["content"]
        return json.loads(content)

    async def aclose(self) -> None:
        await self._client.aclose()


class QwenVLMClient(VLMClient):
    """通义千问视觉理解（qwen-vl 系列，OpenAI 兼容多模态 content）。"""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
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
        resp = await self._client.post(
            "chat/completions",
            json={"model": self.model, "messages": [{"role": "user", "content": content}]},
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    async def aclose(self) -> None:
        await self._client.aclose()


def create_llm_client(provider: str | None = None) -> LLMClient:
    from app.config import settings

    p = provider or settings.llm_provider
    if p == "mock":
        return MockLLMClient()
    if p == "qwen":
        return OpenAICompatLLMClient(
            settings.dashscope_base_url, settings.dashscope_api_key, settings.llm_model
        )
    raise NotImplementedError(f"LLM provider '{p}' 未实现")


def create_vlm_client(provider: str | None = None) -> VLMClient:
    from app.config import settings

    p = provider or settings.vlm_provider
    if p == "mock":
        return MockVLMClient()
    if p == "qwen":
        return QwenVLMClient(
            settings.dashscope_base_url, settings.dashscope_api_key, settings.vlm_model
        )
    raise NotImplementedError(f"VLM provider '{p}' 未实现")
