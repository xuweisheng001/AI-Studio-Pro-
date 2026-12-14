"""模型 provider 注册表。"""
from __future__ import annotations

from app.core.llm import (
    MockLLMClient,
    MockVLMClient,
    OpenAICompatLLMClient,
    OpenAICompatVLMClient,
    create_llm_client,
    create_vlm_client,
    register_llm_provider,
)


def test_registry_mock():
    assert isinstance(create_llm_client("mock"), MockLLMClient)
    assert isinstance(create_vlm_client("mock"), MockVLMClient)


def test_registry_qwen_types():
    assert isinstance(create_llm_client("qwen"), OpenAICompatLLMClient)
    assert isinstance(create_vlm_client("qwen"), OpenAICompatVLMClient)


def test_register_custom_provider():
    register_llm_provider("fake", lambda: MockLLMClient())
    assert isinstance(create_llm_client("fake"), MockLLMClient)
