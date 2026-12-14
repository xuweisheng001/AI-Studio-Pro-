"""preview_check：用 LLM 比对设计 SVG 与用户意图。"""
from __future__ import annotations

import pytest

from app.contracts.schemas import PreviewCheck
from app.core.llm import LLMClient, MockVLMClient
from app.modules.multimodal.tools import build_multimodal_tools


class SpyLLM(LLMClient):
    def __init__(self, result: dict):
        self.result = result
        self.calls = 0

    async def complete(self, system, user):
        return "x"

    async def complete_json(self, system, user, schema):
        self.calls += 1
        return self.result


@pytest.mark.asyncio
async def test_preview_detects_deviation():
    llm = SpyLLM({"ok": False, "issues": ["文字与意图不符"], "score": 0.4})
    tools = build_multimodal_tools(llm=llm, vlm=MockVLMClient())
    result = await tools["preview_check"]("<svg/>", "做一块木质铭牌")
    assert isinstance(result, PreviewCheck)
    assert result.ok is False
    assert "文字与意图不符" in result.issues
    assert result.score == 0.4
    assert llm.calls == 1


@pytest.mark.asyncio
async def test_preview_passes_when_ok():
    llm = SpyLLM({"ok": True, "score": 0.95})
    tools = build_multimodal_tools(llm=llm, vlm=MockVLMClient())
    result = await tools["preview_check"]("<svg/>", "做一块木质铭牌")
    assert result.ok is True
    assert result.score == 0.95
