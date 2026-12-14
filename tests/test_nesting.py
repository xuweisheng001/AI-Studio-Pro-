"""二维装箱算法测试。"""
from __future__ import annotations

from app.modules.machine.nesting import pack


def test_two_items_fill_sheet():
    r = pack([{"id": "a", "w": 1, "h": 1}, {"id": "b", "w": 1, "h": 1}], 2, 1)
    assert r.utilization == 1.0
    assert len(r.placements) == 2


def test_item_too_large_skipped():
    r = pack([{"id": "big", "w": 100, "h": 100}], 10, 10)
    assert len(r.placements) == 0
    assert r.utilization == 0.0


def test_placements_within_sheet():
    r = pack([{"id": "a", "w": 3, "h": 2}, {"id": "b", "w": 2, "h": 2}], 5, 4)
    for p in r.placements:
        assert 0 <= p.x
        assert 0 <= p.y
    assert r.utilization > 0
