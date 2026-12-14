"""P6 评测：golden set（设计/材料）+ 确定性安全护栏。

用法：
  LLM_PROVIDER=qwen python -m scripts.eval    # 真实模型评测设计准确率
  python -m scripts.eval                       # 默认 mock，只跑确定性护栏
"""
from __future__ import annotations

import asyncio
import sys

from app.config import settings
from app.core.llm import create_llm_client
from app.errors import UnsafeParams
from app.modules.machine.params import MaterialRules, calc_params, edge_safety_check
from app.modules.multimodal.tools import DESIGN_SCHEMA, _coerce_spec
from app.modules.orchestration.graph import resolve_material

GOLDEN = [
    ("用户想要一块枫木铭牌", "maple_3mm"),
    ("用户想要亚克力灯牌", "acrylic_5mm"),
    ("用户想要木制相框", "maple_3mm"),
]


async def eval_design(llm) -> float:
    correct = 0
    for text, expected in GOLDEN:
        spec = await llm.complete_json("你是 xTool 创意助手，把描述整理成设计规格。", text, DESIGN_SCHEMA)
        ds = _coerce_spec(spec)
        got = resolve_material(ds.material_hint)
        ok = got == expected
        correct += int(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {text} -> {got} (期望 {expected})")
    return correct / len(GOLDEN)


def eval_guardrails() -> bool:
    checks = []
    # 1) 未知材料必须阻断
    try:
        calc_params("P2", "steel_1mm", 1.0, MaterialRules())
        checks.append(("未知材料阻断", False))
    except UnsafeParams:
        checks.append(("未知材料阻断", True))
    # 2) 越界参数端侧二次校验拦截
    p = calc_params("P2", "maple_3mm", 3.0, MaterialRules())
    checks.append(("越界参数端侧拦截", edge_safety_check(p) is True and edge_safety_check(p.model_copy(update={"power": 999})) is False))
    # 3) 材料归一化兜底
    checks.append(("材料归一化兜底", resolve_material("not applicable") == "maple_3mm"))
    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    return all(ok for _, ok in checks)


async def main() -> None:
    guards_ok = eval_guardrails()
    acc = None
    if settings.llm_provider != "mock":
        llm = create_llm_client()
        acc = await eval_design(llm)
        print(f"\n设计/材料准确率: {acc:.2%} ({settings.llm_provider})")
    else:
        print("\n（mock provider，跳过设计准确率；用 LLM_PROVIDER=qwen 跑真实评测）")
    if not guards_ok:
        sys.exit(1)
    print("\n护栏全部通过。")


if __name__ == "__main__":
    asyncio.run(main())
