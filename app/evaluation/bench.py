"""基准与幻觉率量化（评估层）。"""
from __future__ import annotations


def hallucination_rate(results: list[dict]) -> float:
    """results: [{model_value, golden}]，返回模型值偏离 golden 的比例。"""
    if not results:
        return 0.0
    errors = [r for r in results if r.get("model_value") != r.get("golden")]
    return len(errors) / len(results)


def bench_hallucination() -> dict:
    # 模拟：模型原始建议值 vs golden（确定性层会兜底，这里度量偏离）
    results = [
        {"model_value": "maple_3mm", "golden": "maple_3mm"},
        {"model_value": "acrylic_5mm", "golden": "acrylic_5mm"},
        {"model_value": "steel", "golden": "maple_3mm"},
        {"model_value": "maple_3mm", "golden": "maple_3mm"},
    ]
    return {
        "n": len(results),
        "accuracy": sum(1 for r in results if r["model_value"] == r["golden"]) / len(results),
        "hallucination_rate": hallucination_rate(results),
    }
