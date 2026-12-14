"""确定性参数引擎（模块 C，核心）。

关键约束：参数来自版本化规则库，**模型不可生成**。
越界即抛 UnsafeParams；端侧再用 edge_safety_check 二次校验。
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.contracts.schemas import CutParams
from app.errors import UnsafeParams


@dataclass(frozen=True)
class MaterialRule:
    machine: str
    material_id: str
    thickness_mm: float
    power: int
    speed: int
    passes: int
    focus: float
    min_power: int
    max_power: int
    version: str


SEED_RULES = [
    MaterialRule("P2", "maple_3mm", 3.0, 60, 300, 1, 6.0, 20, 90, "v2024.12"),
    MaterialRule("P2", "acrylic_5mm", 5.0, 75, 250, 2, 7.0, 30, 100, "v2024.12"),
    MaterialRule("S1", "maple_3mm", 3.0, 50, 400, 1, 6.0, 20, 80, "v2024.12"),
]


def load_rules_from_json(path: str | Path) -> list[MaterialRule]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [MaterialRule(**row) for row in data["rules"]]


class MaterialRules:
    def __init__(self, rules: list[MaterialRule] | None = None) -> None:
        self._index = {(r.machine, r.material_id, r.thickness_mm): r for r in (rules or SEED_RULES)}

    def lookup(self, machine: str, material_id: str, thickness_mm: float) -> MaterialRule:
        rule = self._index.get((machine, material_id, thickness_mm))
        if rule is None:
            raise UnsafeParams(f"no verified parameter for {machine}/{material_id}/{thickness_mm}")
        return rule


def calc_params(machine: str, material_id: str, thickness_mm: float, rules: MaterialRules) -> CutParams:
    rule = rules.lookup(machine, material_id, thickness_mm)
    if not (rule.min_power <= rule.power <= rule.max_power):
        raise UnsafeParams("parameter out of safety bounds")
    return CutParams(
        machine=rule.machine,
        material_id=rule.material_id,
        thickness_mm=rule.thickness_mm,
        power=rule.power,
        speed=rule.speed,
        passes=rule.passes,
        focus=rule.focus,
        min_power=rule.min_power,
        max_power=rule.max_power,
        source_rule_version=rule.version,
    )


def edge_safety_check(params: CutParams) -> bool:
    """端侧二次校验：即使云端被绕过，端侧仍拒绝越界参数。"""
    return params.min_power <= params.power <= params.max_power
