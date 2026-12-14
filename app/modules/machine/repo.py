"""材料规则仓库（模块 C）：版本化，active 返回最新版本。"""
from __future__ import annotations

from app.errors import UnsafeParams
from app.modules.machine.params import SEED_RULES, MaterialRule


class MaterialRulesRepo:
    def __init__(self, rules: list[MaterialRule] | None = None) -> None:
        self._rules: list[MaterialRule] = list(rules or SEED_RULES)

    def add(self, rule: MaterialRule) -> None:
        self._rules.append(rule)

    def active(self, machine: str, material_id: str, thickness_mm: float) -> MaterialRule:
        candidates = [
            r for r in self._rules
            if (r.machine, r.material_id, r.thickness_mm) == (machine, material_id, thickness_mm)
        ]
        if not candidates:
            raise UnsafeParams(f"no verified parameter for {machine}/{material_id}/{thickness_mm}")
        # 版本号字典序最大者为当前生效版本（生产用语义化版本 + 生效时间）
        return max(candidates, key=lambda r: r.version)
