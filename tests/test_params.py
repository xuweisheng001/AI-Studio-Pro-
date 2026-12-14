"""参数引擎：确定性 + 安全边界。"""
from __future__ import annotations

import pytest

from app.errors import UnsafeParams
from app.modules.machine.params import MaterialRule, MaterialRules, calc_params


def test_calc_params_returns_verified_rule():
    rules = MaterialRules()
    p = calc_params("P2", "maple_3mm", 3.0, rules)
    assert p.power == 60
    assert p.speed == 300
    assert p.source_rule_version == "v2024.12"


def test_calc_params_unknown_material_raises():
    rules = MaterialRules()
    with pytest.raises(UnsafeParams):
        calc_params("P2", "steel_1mm", 1.0, rules)


def test_calc_params_out_of_bounds_raises():
    bad = MaterialRule("P2", "maple_3mm", 3.0, 200, 300, 1, 6.0, 20, 90, "v1")
    rules = MaterialRules([bad])
    with pytest.raises(UnsafeParams):
        calc_params("P2", "maple_3mm", 3.0, rules)
