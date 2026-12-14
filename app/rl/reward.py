"""四维 reward 函数（成功 / 步数 / 成本 / 安全）。"""
from __future__ import annotations


def reward(success: bool, steps: int, cost: float, safe: bool) -> float:
    """安全权重最高：越界强负分。"""
    return (
        2.0 * (1.0 if success else -1.0)
        - 0.1 * steps
        - min(cost, 1.0)
        + (1.0 if safe else -5.0)
    )
