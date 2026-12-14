"""Langfuse 可观测适配器（未配置用内存实现，配置后接 SDK）。"""
from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class Span:
    name: str
    version: str
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    cost: float = 0.0
    latency_ms: float = 0.0
    _started: float = field(default_factory=time.monotonic)

    def log(self, **kw) -> None:
        for k, v in kw.items():
            setattr(self, k, v)

    def end(self) -> None:
        self.latency_ms = (time.monotonic() - self._started) * 1000


class Langfuse:
    """内存实现：记录 spans 与 scores，供测试与质量对比；生产接 Langfuse SDK。"""

    def __init__(self) -> None:
        self.spans: list[Span] = []
        self.scores: list[dict] = []

    def start_span(self, name: str, version: str = "v1") -> Span:
        span = Span(name=name, version=version)
        self.spans.append(span)
        return span

    def score(self, trace_id: str, name: str, value: float) -> None:
        self.scores.append({"trace_id": trace_id, "name": name, "value": value})


def create_langfuse() -> Langfuse:
    # 未配置 LANGFUSE_* 时用内存；配置后替换为 SDK 实现
    return Langfuse()


LANGFUSE = create_langfuse()
