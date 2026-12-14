"""指标（共享基建）：Prometheus 指标注册与工具/API 埋点。"""
from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

TOOL_CALLS = Counter(
    "aisp_tool_calls_total",
    "Tool invocation count by status",
    ["tool", "status"],
)
TOOL_DURATION = Histogram(
    "aisp_tool_duration_seconds",
    "Tool latency",
    ["tool"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0),
)
API_REQUESTS = Counter(
    "aisp_api_requests_total",
    "API requests",
    ["method", "path"],
)


def metrics_bytes() -> bytes:
    return generate_latest()


__all__ = [
    "CONTENT_TYPE_LATEST",
    "API_REQUESTS",
    "TOOL_CALLS",
    "TOOL_DURATION",
    "metrics_bytes",
]
