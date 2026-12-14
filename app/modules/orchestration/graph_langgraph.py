"""生产用 LangGraph 绑定（需安装 langgraph）。

拓扑与 graph.py 的 Orchestrator 一致，替换为真实 StateGraph + Checkpointer。
切片阶段不 import 本模块；接入生产时安装 `langgraph` 后启用。
"""
from __future__ import annotations


def build_langgraph_graph(orchestrator):
    """返回编译后的 StateGraph（示意，接入生产时启用）。"""
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("langgraph 未安装，请先 pip install langgraph") from e

    g = StateGraph(dict)

    async def _intent(state: dict) -> dict:
        return state

    async def _planner(state: dict) -> dict:
        return state

    async def _executor(state: dict) -> dict:
        return state

    g.add_node("intent", _intent)
    g.add_node("planner", _planner)
    g.add_node("executor", _executor)
    g.add_edge(START, "intent")
    g.add_edge("intent", "planner")
    g.add_edge("planner", "executor")
    g.add_edge("executor", END)
    return g.compile()
