"""成本模型：估算公式与毛利红线。"""
from __future__ import annotations

from app.core.cost import estimate_cost, estimate_project_cost


def test_estimate_cost_formula():
    # 100 万输入 + 0 输出，qwen-plus 输入单价 0.8 → ¥0.8
    assert estimate_cost(1_000_000, 0, "qwen-plus") == 0.8


def test_project_cost_within_cap():
    cost = estimate_project_cost(2000, "qwen-plus")
    assert 0 < cost < 0.01  # 几千 token 应远低于红线
