"""模型适配器：mock 客户端接口 + 模块 B 依赖注入。"""
from __future__ import annotations

import pytest

from app.contracts.schemas import DesignSpec
from app.core.llm import LLMClient, MockLLMClient, MockVLMClient, VLMClient
from app.modules.multimodal.tools import build_multimodal_tools


@pytest.mark.asyncio
async def test_mock_clients_implement_interface():
    llm = MockLLMClient()
    vlm = MockVLMClient()
    assert await llm.complete("s", "u") == "mock"
    assert (await llm.complete_json("s", "u", {}))["item"] == "木质铭牌"
    assert await vlm.describe("img", "p") == "木质铭牌"


class SpyLLM(LLMClient):
    def __init__(self):
        self.calls = 0

    async def complete(self, system, user):
        self.calls += 1
        return "x"

    async def complete_json(self, system, user, schema):
        self.calls += 1
        return {
            "item": "木质铭牌",
            "material_hint": "maple_3mm",
            "size_mm": [120.0, 80.0],
            "style": "简约雕刻",
            "confidence": 0.9,
        }


class SpyVLM(VLMClient):
    def __init__(self):
        self.calls = 0

    async def describe(self, image, prompt):
        self.calls += 1
        return "木质铭牌"


@pytest.mark.asyncio
async def test_multimodal_tools_use_injected_clients():
    llm = SpyLLM()
    vlm = SpyVLM()
    tools = build_multimodal_tools(llm=llm, vlm=vlm)
    spec = await tools["intent_from_image"]("https://mock/img.jpg")
    assert isinstance(spec, DesignSpec)
    assert llm.calls == 1
    assert vlm.calls == 1
