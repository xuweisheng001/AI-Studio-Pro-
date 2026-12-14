"""V2 评测：plan 合规率 + replan 收敛实验。"""
from __future__ import annotations

import asyncio
import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ["VLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["VECTOR_PROVIDER"] = "mock"

from app.core.llm import LLMClient
from app.core.toolkit import Tool, ToolRegistry
from app.modules.machine.tools import build_machine_tools
from app.modules.multimodal.tools import build_multimodal_tools
from app.modules.orchestration.agent import AgentOrchestrator, validate_plan
from app.modules.orchestration.state import ProjectState


def build_registry() -> ToolRegistry:
    r = ToolRegistry()
    for n, f in build_multimodal_tools().items():
        r.register(Tool(n, f, idempotent=True, timeout=30.0))
    for n, f in build_machine_tools().items():
        r.register(Tool(n, f, idempotent=n in {"create_bom", "send_job"}))
    return r


def eval_plan_compliance() -> float:
    samples = [
        [{"step": "d", "tool": "generate_svg", "args": {"spec": {}}, "goal": "x"}],
        [{"step": "p", "tool": "calc_params", "args": {"machine": "P2", "material_id": "maple_3mm", "thickness_mm": 3.0}, "goal": "x"}],
        [{"step": "bad", "tool": "not_a_tool", "args": {}, "goal": "x"}],          # 非法
        [{"step": "b", "tool": "create_bom", "args": {"project_id": "p", "material_id": "m", "material_name": "n", "qty": 1}, "goal": "x"}],
    ]
    r = build_registry()
    ok = sum(1 for p in samples if validate_plan(p, r)[0] == p and not validate_plan(p, r)[1])
    return ok / len(samples)


class ScriptedLLM(LLMClient):
    def __init__(self, plans: list[list[dict]]):
        self.plans = plans
        self.calls = 0

    async def complete(self, system, user):
        return "x"

    async def complete_json(self, system, user, schema):
        idx = min(self.calls, len(self.plans) - 1)
        self.calls += 1
        return {"steps": self.plans[idx]}


async def eval_replan_convergence() -> dict:
    r = ToolRegistry()

    async def boom(**kw):
        raise RuntimeError("always fail")

    async def ok(**kw):
        return {"ok": True}

    r.register(Tool("boom", boom, description="必定失败"))
    r.register(Tool("ok", ok, description="成功"))

    llm = ScriptedLLM([
        [{"step": "s1", "tool": "boom", "args": {}, "goal": "会失败"}],
        [{"step": "s2", "tool": "ok", "args": {}, "goal": "重规划换工具"}],
    ])
    agent = AgentOrchestrator(r, llm=llm)
    s = ProjectState(project_id="p", intent_text="测试")
    s = await agent.run(s)
    return {"replan_count": s.replan_count, "status": s.status}


async def main() -> None:
    compliance = eval_plan_compliance()
    replan = await eval_replan_convergence()
    print(f"plan 合规率: {compliance:.0%}")
    print(f"replan 收敛: replan_count={replan['replan_count']} status={replan['status']}")
    print("收敛判定:", "通过" if replan["status"] == "DONE" and replan["replan_count"] <= 3 else "未通过")


if __name__ == "__main__":
    asyncio.run(main())
