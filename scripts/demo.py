"""垂直切片演示：一句话/一张图 → 方案 → 参数 → BOM → 任务。"""
from __future__ import annotations

import asyncio

from app.modules.orchestration.graph import run_project


async def main() -> None:
    print("== 文本意图 ==")
    s = await run_project(intent_text="给我做一个枫木铭牌")
    print(f"status={s.status}")
    print(f"spec.item={s.spec.item}  material={s.material_name}")
    print(f"params={s.params}")
    print(f"nest.utilization={s.nest.utilization}")
    print(f"bom={s.bom.items}  total={s.bom.total}")
    print(f"job={s.job}")

    print("\n== 图片意图 ==")
    s2 = await run_project(image="https://mock/photo.jpg")
    print(f"status={s2.status}  spec.item={s2.spec.item}  params={s2.params}")


if __name__ == "__main__":
    asyncio.run(main())
