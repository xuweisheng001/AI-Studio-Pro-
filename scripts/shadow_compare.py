"""v1/v2 影子比对：验证 v2 安全不回退 + 材料/状态一致性。"""
from __future__ import annotations

import asyncio
import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ["VLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["VECTOR_PROVIDER"] = "mock"

from app.modules.machine.params import edge_safety_check
from app.modules.orchestration.agent import build_agent_orchestrator
from app.modules.orchestration.graph import build_orchestrator
from app.modules.orchestration.state import ProjectState

INTENTS = ["做一块木质铭牌", "亚克力灯牌", "木制相框", "亚克力展示架"]


async def main(n_per_intent: int = 5) -> None:
    v1 = build_orchestrator()
    v2 = build_agent_orchestrator()

    total = material_agree = status_agree = 0
    safety_regression = 0

    for intent in INTENTS:
        for _ in range(n_per_intent):
            s1 = ProjectState(project_id="v1", intent_text=intent)
            s2 = ProjectState(project_id="v2", intent_text=intent)
            r1 = await v1.run(s1)
            r2 = await v2.run(s2)
            total += 1
            material_agree += int(r1.material_id == r2.material_id)
            status_agree += int(r1.status == r2.status)
            # 安全不回退：v2 参数必须存在且端侧校验通过
            if r2.params is None or not edge_safety_check(r2.params):
                safety_regression += 1

    print(f"样本数: {total}")
    print(f"材料一致率: {material_agree / total:.0%}")
    print(f"状态一致率: {status_agree / total:.0%}")
    print(f"安全回退: {safety_regression} 例")
    print("判定:", "通过（v2 安全不回退）" if safety_regression == 0 else "未通过")


if __name__ == "__main__":
    asyncio.run(main())
