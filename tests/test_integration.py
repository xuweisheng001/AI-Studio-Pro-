"""P5 集成：preview 门禁 + RAG 素材接入主流程。"""
from __future__ import annotations

import pytest

from app.core.llm import LLMClient
from app.modules.orchestration.graph import build_orchestrator, run_project
from app.modules.orchestration.state import ProjectState


class PreviewFailLLM(LLMClient):
    async def complete(self, system, user):
        return "x"

    async def complete_json(self, system, user, schema):
        return {"ok": False, "issues": ["文字与意图不符"], "score": 0.4}


@pytest.mark.asyncio
async def test_preview_gate_blocks_on_failure():
    orch = build_orchestrator(llm=PreviewFailLLM())
    s = ProjectState(project_id="p", intent_text="做一块木质铭牌")
    s = await orch.run(s)
    assert s.human_required is True
    assert s.status == "AWAIT_USER_CONFIRM"


@pytest.mark.asyncio
async def test_full_flow_with_preview_and_rag():
    s = await run_project(intent_text="做一块木质铭牌")
    assert s.status == "DONE"
    assert s.design.get("assets"), "设计应带 RAG 素材引用"
