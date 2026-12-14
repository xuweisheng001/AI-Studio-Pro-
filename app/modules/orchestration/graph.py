"""编排器（模块 A）：Planner/Reasoner + Tool-Use + 状态机。

零重依赖纯 Python 实现，拓扑与 LangGraph 同构：
  START → intent → planner → (design → material → nest → param → confirm → cut) → DONE
关键约束：
  - 流程走向由 plan + idx 控制，不由模型决定
  - 参数/安全由工具确定性返回，模型只做"选择与解释"
  - 高风险 confirm 支持人工介入：挂起 → resume 继续
"""
from __future__ import annotations

from app.contracts.schemas import DesignSpec
from app.core.llm import create_llm_client, create_vlm_client
from app.core.observability import log_event, new_trace_id
from app.core.security import detect_prompt_injection
from app.core.tokens import estimate_tokens
from app.core.toolkit import Tool, ToolRegistry
from app.modules.machine.client import create_machine_client
from app.modules.machine.params import MaterialRules
from app.modules.machine.tools import build_machine_tools
from app.modules.multimodal.tools import build_multimodal_tools
from app.modules.orchestration.state import ProjectState

DEFAULT_MACHINE = "P2"
MATERIAL_THICKNESS = {"maple_3mm": 3.0, "acrylic_5mm": 5.0}
MATERIAL_NAME = {"maple_3mm": "枫木板 3mm", "acrylic_5mm": "亚克力 5mm"}
MATERIAL_ALIASES = {
    "maple_3mm": ["maple", "枫", "wood", "木"],
    "acrylic_5mm": ["acrylic", "亚克力", "plastic", "pmma", "塑料"],
}


def resolve_material(hint: str) -> str:
    """把模型输出的自由文本归一化到材料目录（确定性，兜底默认枫木）。"""
    h = (hint or "").lower()
    for material_id, aliases in MATERIAL_ALIASES.items():
        if any(a in h for a in aliases):
            return material_id
    return "maple_3mm"


class Orchestrator:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    async def run(self, state: ProjectState) -> ProjectState:
        await self._intent(state)
        self._plan(state)
        return await self._execute(state)

    async def resume(self, state: ProjectState, approved: bool) -> ProjectState:
        if not approved:
            state.status = "HUMAN_HANDOFF"
            return state
        state.approved = True
        state.idx += 1          # 通过 confirm 节点
        state.step_count += 1
        return await self._execute(state)

    async def _execute(self, state: ProjectState) -> ProjectState:
        while state.idx < len(state.plan) and state.step_count < state.max_steps:
            if state.tokens_used > state.token_budget:
                state.errors.append("token budget exceeded")
                state.status = "HUMAN_HANDOFF"
                return state
            step = state.plan[state.idx]
            handler = getattr(self, f"_step_{step}", None)
            if handler is None:
                state.errors.append(f"unknown step: {step}")
                state.status = "FAILED"
                return state
            await handler(state)
            if state.status == "AWAIT_USER_CONFIRM":
                return state   # 挂起，等待 resume
            state.idx += 1
            state.step_count += 1
        if state.step_count >= state.max_steps and state.idx < len(state.plan):
            state.status = "HUMAN_HANDOFF"
        elif not state.errors:
            state.status = "DONE"
        else:
            state.status = "FAILED"
        return state

    async def _intent(self, state: ProjectState) -> None:
        state.status = "INTENT"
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
        if state.intent_text and detect_prompt_injection(state.intent_text):
            state.human_required = True
            state.human_reason = "检测到疑似提示注入"
        # token 预算累计（图片按固定 token 占位 + 规格序列化估算）
        state.tokens_used += estimate_tokens(state.intent_text or "")
        if state.image:
            state.tokens_used += 1024
        state.tokens_used += estimate_tokens(state.spec)
        log_event("intent", project=state.project_id, item=state.spec.item)

    def _plan(self, state: ProjectState) -> None:
        state.status = "PLAN"
        state.plan = ["design", "preview", "material", "nest", "param", "confirm", "cut"]
        log_event("plan", project=state.project_id, steps=state.plan)

    async def _step_design(self, state: ProjectState) -> None:
        state.design = await self.registry.get("generate_svg").call(state.spec)
        assets = await self.registry.get("retrieve_assets").call(state.spec.item)
        state.design["assets"] = assets
        state.status = "DESIGN"

    async def _step_preview(self, state: ProjectState) -> None:
        intent = state.intent_text or (state.spec.item if state.spec else "")
        result = await self.registry.get("preview_check").call(state.design.get("svg", ""), intent)
        if not result.ok:
            state.human_required = True
            state.human_reason = "设计校验未通过：" + "; ".join(result.issues or ["疑似偏差"])
        state.status = "PREVIEW"

    async def _step_material(self, state: ProjectState) -> None:
        state.material_id = resolve_material(state.spec.material_hint)
        state.thickness_mm = MATERIAL_THICKNESS.get(state.material_id, 3.0)
        state.material_name = MATERIAL_NAME.get(state.material_id, state.material_id)
        state.status = "MATERIAL"

    async def _step_nest(self, state: ProjectState) -> None:
        items = [{"id": "item-1", "w": state.spec.size_mm[0], "h": state.spec.size_mm[1]}]
        state.nest = await self.registry.get("nest_layout").call(items, 300.0, 200.0)
        state.status = "NEST"

    async def _step_param(self, state: ProjectState) -> None:
        state.params = await self.registry.get("calc_params").call(
            DEFAULT_MACHINE, state.material_id, state.thickness_mm
        )
        state.status = "PARAM"

    async def _step_confirm(self, state: ProjectState) -> None:
        if state.human_required and not state.approved:
            state.status = "AWAIT_USER_CONFIRM"
            return
        state.status = "CONFIRM"

    async def _step_cut(self, state: ProjectState) -> None:
        state.bom = await self.registry.get("create_bom").call(
            state.project_id, state.material_id, state.material_name, 1
        )
        state.job = await self.registry.get("send_job").call(
            DEFAULT_MACHINE, state.project_id, state.params
        )
        state.status = "CUT"


def build_orchestrator(llm=None, vlm=None, machine_client=None) -> Orchestrator:
    registry = ToolRegistry()
    llm = llm or create_llm_client()
    vlm = vlm or create_vlm_client()
    for name, func in build_multimodal_tools(llm=llm, vlm=vlm).items():
        # 模型调用较慢，单独放宽超时
        registry.register(Tool(name, func, idempotent=True, timeout=30.0))
    machine_client = machine_client or create_machine_client()
    for name, func in build_machine_tools(machine_client=machine_client).items():
        deterministic = name in {"calc_params", "nest_layout"}
        registry.register(Tool(name, func, idempotent=deterministic))
    return Orchestrator(registry)


async def run_project(intent_text: str = "", image: str | None = None) -> ProjectState:
    new_trace_id()
    state = ProjectState(project_id="demo", intent_text=intent_text, image=image)
    return await build_orchestrator().run(state)
