"""v4 基准与幻觉率评测。"""
from __future__ import annotations

from app.evaluation.bench import bench_hallucination


def main() -> None:
    r = bench_hallucination()
    print(f"样本: {r['n']}  准确率: {r['accuracy']:.0%}  幻觉率: {r['hallucination_rate']:.0%}")


if __name__ == "__main__":
    main()
