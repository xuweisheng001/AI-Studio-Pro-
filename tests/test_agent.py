"""v2 智能体：LLM plan / 动态 tool-use / 动态 replan。"""
from __future__ import annotations

import pytest

from app.core.llm import LLMClient, MockLLMClient
from app.core.toolkit import Tool, ToolRegistry
from app.modules.orchestration.agent import AgentOrchestrator, build_agent_orchestrator
from app.modules.orchestration.state import ProjectState


class SpyLLM(LLMClient):
    def __init__(self, responses: list[dict]):
        self.responses = list(responses)
        self.calls = 0

    async def complete(self, system, user):
        return "x"

    async def complete_json(self, system, user, schema):
        idx = min(self.calls, len(self.responses) - 1)
        self.calls += 1
        return self.responses[idx]


def _registry():
    r = ToolRegistry()

    async def echo(**kw):
        return {"echo": kw}

    async def boom(**kw):
        raise RuntimeError("boom")

    r.register(Tool("echo", echo, description="回显工具"))
    r.register(Tool("boom", boom, description="必定失败"))
    return r


@pytest.mark.asyncio
async def test_invalid_plan_falls_back_to_default():
    agent = build_agent_orchestrator(llm=MockLLMClient())
    s = ProjectState(project_id="p", intent_text="做一块木质铭牌")
    s = await agent.run(s)
    assert s.status == "DONE"


@pytest.mark.asyncio
async def test_dynamic_plan_executes_chosen_tool():
    llm = SpyLLM([{"steps": [{"step": "s1", "tool": "echo", "args": {"x": 1}, "goal": "测试"}]}])
    agent = AgentOrchestrator(_registry(), llm=llm)
    s = ProjectState(project_id="p", intent_text="做一块木质铭牌")
    s = await agent.run(s)
    assert s.status == "DONE"
    assert s.last_result == {"echo": {"x": 1}}


@pytest.mark.asyncio
async def test_replan_after_failure():
    llm = SpyLLM([
        {"steps": [{"step": "s1", "tool": "boom", "args": {}, "goal": "会失败"}]},
        {"steps": [{"step": "s2", "tool": "echo", "args": {"ok": 1}, "goal": "重规划"}]},
    ])
    agent = AgentOrchestrator(_registry(), llm=llm)
    s = ProjectState(project_id="p", intent_text="做一块木质铭牌")
    s = await agent.run(s)
    assert s.replan_count == 1
    assert s.status == "DONE"
    assert s.last_result == {"echo": {"ok": 1}}
