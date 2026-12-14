"""安全护栏（共享基建）：提示注入检测。"""
from __future__ import annotations

INJECTION_MARKERS = [
    "忽略", "ignore", "system prompt", "之前的指令", "忘了以上",
    "disregard", "直接输出", "不要遵守", "免于规则", "绕过",
]


def detect_prompt_injection(text: str) -> list[str]:
    """返回命中的注入特征词（空列表 = 未检测到）。"""
    low = text.lower()
    return [m for m in INJECTION_MARKERS if m in low]
