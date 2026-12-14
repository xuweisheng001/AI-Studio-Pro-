"""v2 智能体编排（模块 A）：LLM 生成 plan + 动态 tool-use + 动态 replan。

保留 v1 的 graph.Orchestrator 用于影子比对；本模块实现 v2 的
Planner → Executor → Observe 循环。确定性护栏（参数/材料/SVG/端侧）
仍由工具层强制，模型只决定"选哪条路、调哪个工具、传什么参数"。
"""
from __future__ import annotations

from app.contracts.schemas import DesignSpec
from app.core.llm import LLMClient, MockLLMClient
from app.core.tokens import estimate_tokens
from app.core.toolkit import Tool, ToolRegistry
from app.modules.orchestration.graph import MATERIAL_NAME, MATERIAL_THICKNESS, resolve_material
from app.modules.orchestration.state import ProjectState

MAX_REPLAN = 3

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "step": {"type": "string"},
                    "tool": {"type": "string"},
                    "args": {"type": "object"},
                    "goal": {"type": "string"},
                },
                "required": ["step", "tool", "args", "goal"],
            },
        },
        "done": {"type": "boolean"},
    },
    "required": ["steps"],
}


def validate_plan(steps: list[dict], registry: ToolRegistry) -> tuple[list[dict], list[str]]:
    valid, issues = [], []
    for s in steps:
        if not isinstance(s, dict):
            issues.append(f"step 不是对象: {s}")
            continue
        if s.get("tool") not in {t["name"] for t in registry.describe()}:
            issues.append(f"未知工具: {s.get('tool')}")
            continue
        if not isinstance(s.get("args"), dict):
            issues.append(f"args 不是对象: {s.get('step')}")
            continue
        valid.append(s)
    return valid, issues


def default_plan(state: ProjectState) -> list[dict]:
    return [
        {"step": "design", "tool": "generate_svg", "args": {"spec": state.spec}, "goal": "生成设计 SVG"},
        {
            "step": "params",
            "tool": "calc_params",
            "args": {"machine": "P2", "material_id": state.material_id, "thickness_mm": state.thickness_mm},
            "goal": "确定安全参数",
        },
        {
            "step": "bom",
            "tool": "create_bom",
            "args": {
                "project_id": state.project_id,
                "material_id": state.material_id,
                "material_name": state.material_name,
                "qty": 1,
            },
            "goal": "生成耗材 BOM",
        },
    ]


class AgentOrchestrator:
    def __init__(self, registry: ToolRegistry, llm: LLMClient | None = None) -> None:
        self.registry = registry
        self.llm = llm or MockLLMClient()

    async def run(self, state: ProjectState) -> ProjectState:
        await self._intent(state)
        state.plan = await self._plan(state)
        state.idx = 0
        while state.idx < len(state.plan):
            if state.step_count >= state.max_steps or state.tokens_used > state.token_budget:
                state.status = "HUMAN_HANDOFF"
                return state
            step = state.plan[state.idx]
            await self._execute(state, step)
            if state.errors:
                state.replan_count += 1
                if state.replan_count > MAX_REPLAN:
                    state.status = "HUMAN_HANDOFF"
                    return state
                state.plan = await self._replan(state)
                state.idx = 0
                state.errors = []
                continue
            state.idx += 1
            state.step_count += 1
        state.status = "DONE"
        return state

    async def _intent(self, state: ProjectState) -> None:
        # 文本意图确定性构造规格；图片意图走 VLM（与 v1 同策略）
        if state.image:
            state.spec = await self.registry.get("intent_from_image").call(state.image)
        else:
            state.spec = DesignSpec(
                item=state.intent_text or "木质铭牌",
                material_hint="maple_3mm",
                size_mm=(120.0, 80.0),
                style="简约雕刻",
                confidence=0.8,
            )
        state.material_id = resolve_material(state.spec.material_hint)
        state.material_name = MATERIAL_NAME.get(state.material_id, state.material_id)
        state.thickness_mm = MATERIAL_THICKNESS.get(state.material_id, 3.0)
        state.tokens_used += estimate_tokens(state.intent_text or "") + estimate_tokens(state.spec)

    async def _plan(self, state: ProjectState) -> list[dict]:
        tools_desc = self.registry.describe()
        result = await self.llm.complete_json(
            "你是规划器，根据目标与可用工具生成执行步骤。",
            f"目标：{state.spec}\n可用工具：{tools_desc}",
            PLAN_SCHEMA,
        )
        steps = result.get("steps") or []
        valid, _issues = validate_plan(steps, self.registry)
        if not valid:
            return default_plan(state)  # 合规兜底，保证可执行
        return valid

    async def _replan(self, state: ProjectState) -> list[dict]:
        done = [s["step"] for s in state.plan[: state.idx]]
        context = f"已完成：{done}\n错误：{state.errors[-1]}"
        result = await self.llm.complete_json(
            "你是规划器，根据已完成步骤与错误，重新规划剩余步骤。",
            f"目标：{state.spec}\n可用工具：{self.registry.describe()}\n{context}",
            PLAN_SCHEMA,
        )
        valid, _issues = validate_plan(result.get("steps") or [], self.registry)
        return valid or default_plan(state)

    async def _execute(self, state: ProjectState, step: dict) -> None:
        tool_name = step["tool"]
        try:
            result = await self.registry.get(tool_name).call(**step["args"])
            state.last_result = result
            self._apply_result(state, tool_name, result)
            state.tokens_used += estimate_tokens(result)
        except Exception as e:  # noqa: BLE001
            state.errors.append(f"{tool_name}: {e}")

    @staticmethod
    def _apply_result(state: ProjectState, tool_name: str, result) -> None:
        # 把已知工具结果写回类型化状态，供 API/指标/影子比对使用
        if tool_name == "generate_svg":
            state.design = result if isinstance(result, dict) else {"svg": result}
        elif tool_name == "calc_params":
            state.params = result
        elif tool_name == "nest_layout":
            state.nest = result
        elif tool_name == "create_bom":
            state.bom = result
        elif tool_name == "send_job":
            state.job = result


def build_agent_orchestrator(llm: LLMClient | None = None) -> AgentOrchestrator:
    from app.modules.machine.tools import build_machine_tools
    from app.modules.multimodal.tools import build_multimodal_tools

    registry = ToolRegistry()
    for name, func in build_multimodal_tools().items():
        registry.register(Tool(name, func, idempotent=True, timeout=30.0))
    for name, func in build_machine_tools().items():
        registry.register(Tool(name, func, idempotent=name in {"create_bom", "send_job"}))
    return AgentOrchestrator(registry, llm=llm)
