"""真实 LangGraph 编排（生产绑定）。

用 StateGraph + 节点 + 边跑通「意图 → 设计 → 材料 → 参数 → BOM → DONE」。
工具复用模块 B/C 的 mock/真实实现；关键字段仍由确定性工具产出。
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.contracts.schemas import DesignSpec
from app.modules.machine.tools import build_machine_tools
from app.modules.multimodal.tools import build_multimodal_tools
from app.modules.orchestration.graph import MATERIAL_NAME, MATERIAL_THICKNESS, resolve_material

_mm = build_multimodal_tools()
_mc = build_machine_tools()


async def _intent(state: dict) -> dict:
    spec = DesignSpec(
        item=state.get("intent_text") or "木质铭牌",
        material_hint="maple_3mm",
        size_mm=(120.0, 80.0),
        style="简约雕刻",
        confidence=0.8,
    )
    return {**state, "spec": spec, "status": "INTENT"}


async def _design(state: dict) -> dict:
    svg = await _mm["generate_svg"](state["spec"])
    return {**state, "design": svg, "status": "DESIGN"}


async def _material(state: dict) -> dict:
    hint = state["spec"].material_hint
    mid = resolve_material(hint)
    return {
        **state,
        "material_id": mid,
        "material_name": MATERIAL_NAME.get(mid, mid),
        "thickness_mm": MATERIAL_THICKNESS.get(mid, 3.0),
        "status": "MATERIAL",
    }


async def _param(state: dict) -> dict:
    p = await _mc["calc_params"]("P2", state["material_id"], state["thickness_mm"])
    return {**state, "params": p, "status": "PARAM"}


async def _bom(state: dict) -> dict:
    b = await _mc["create_bom"](
        state.get("project_id", "p"), state["material_id"], state["material_name"], 1
    )
    return {**state, "bom": b, "status": "CUT"}


async def _done(state: dict) -> dict:
    return {**state, "status": "DONE"}


def build_langgraph_graph():
    g = StateGraph(dict)
    g.add_node("intent", _intent)
    g.add_node("design", _design)
    g.add_node("material", _material)
    g.add_node("param", _param)
    g.add_node("bom", _bom)
    g.add_node("done", _done)
    g.add_edge(START, "intent")
    g.add_edge("intent", "design")
    g.add_edge("design", "material")
    g.add_edge("material", "param")
    g.add_edge("param", "bom")
    g.add_edge("bom", "done")
    g.add_edge("done", END)
    return g.compile()


async def run_langgraph(intent_text: str = "做一块木质铭牌") -> dict:
    graph = build_langgraph_graph()
    return await graph.ainvoke({"intent_text": intent_text, "project_id": "lg"})
