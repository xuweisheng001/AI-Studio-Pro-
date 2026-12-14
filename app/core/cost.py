"""成本模型（共享基建）：按 token 估算单票 LLM 成本。

单价为示意（元 / 百万 token），以官方计费为准。
"""
from __future__ import annotations

PRICING_CNY_PER_M = {
    "qwen-plus": {"input": 0.8, "output": 2.0},
    "qwen3-vl-plus": {"input": 1.5, "output": 5.0},
    "text-embedding-v3": {"input": 0.5, "output": 0.0},
    "mock": {"input": 0.0, "output": 0.0},
}
DEFAULT = {"input": 1.0, "output": 3.0}


def estimate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    p = PRICING_CNY_PER_M.get(model, DEFAULT)
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000


def estimate_project_cost(tokens_used: int, model: str, input_ratio: float = 0.7) -> float:
    inp = int(tokens_used * input_ratio)
    out = tokens_used - inp
    return estimate_cost(inp, out, model)
