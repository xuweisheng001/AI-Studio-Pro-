"""语音识别适配器（ASR）：mock / qwen 双实现。"""
from __future__ import annotations

from abc import ABC, abstractmethod


class ASRClient(ABC):
    @abstractmethod
    async def transcribe(self, audio: str) -> str:
        """语音 → 文本。"""


class MockASRClient(ASRClient):
    async def transcribe(self, audio: str) -> str:
        return audio  # 测试/离线：文本直通


class QwenASRClient(ASRClient):
    def __init__(self, base_url: str, api_key: str, model: str = "paraformer-v2") -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.model = model

    async def transcribe(self, audio: str) -> str:
        # 生产接入通义/阿里云语音识别端点；此处为接口占位
        raise NotImplementedError("QwenASRClient 需接入语音识别端点")


def create_asr_client(provider: str | None = None) -> ASRClient:
    import os

    p = provider or os.getenv("ASR_PROVIDER", "mock")
    if p == "mock":
        return MockASRClient()
    if p == "qwen":
        return QwenASRClient(
            os.getenv("ASR_BASE_URL", ""), os.getenv("ASR_API_KEY", "")
        )
    raise NotImplementedError(f"ASR provider '{p}' 未实现")
