"""模拟器指标聚合。"""
from __future__ import annotations

import pytest

from app.simulation import aggregate


def test_aggregate_metrics():
    results = [
        {"status": "DONE", "subscribed": True, "attach": True, "latency": 0.01, "cost": 0.001, "revenue": 15.0},
        {"status": "DONE", "subscribed": False, "attach": False, "latency": 0.02, "cost": 0.001, "revenue": 0.0},
        {"status": "HUMAN_HANDOFF", "subscribed": False, "attach": False, "latency": 0.03, "cost": 0.001, "revenue": 0.0},
    ]
    m = aggregate(results, total_seconds=1.0)
    assert m["total"] == 3
    assert m["done"] == 2
    assert m["subscription_rate"] == pytest.approx(0.3333)
    assert m["bom_attach_rate"] == 0.5  # 1/2 done
    assert m["qps"] == 3.0
