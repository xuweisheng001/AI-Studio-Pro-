"""基准与幻觉率评测。"""
from __future__ import annotations

from app.evaluation.bench import bench_hallucination, hallucination_rate


def test_hallucination_rate():
    assert hallucination_rate([]) == 0.0
    assert hallucination_rate([{"model_value": "a", "golden": "a"}]) == 0.0
    assert hallucination_rate([
        {"model_value": "a", "golden": "a"},
        {"model_value": "b", "golden": "a"},
    ]) == 0.5


def test_bench_hallucination():
    r = bench_hallucination()
    assert r["n"] == 4
    assert r["accuracy"] == 0.75
    assert r["hallucination_rate"] == 0.25
