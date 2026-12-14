"""成本估算：跑一个样本项目，输出 token 用量与单票成本，判断毛利红线。

离线用 mock 跑样本（不消耗真实 token），但仍按配置的 qwen 单价估算成本。
"""
from __future__ import annotations

import asyncio
import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ["VLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["VECTOR_PROVIDER"] = "mock"

from app.config import settings
from app.core.cost import estimate_project_cost
from app.modules.orchestration.graph import run_project


async def main() -> None:
    s = await run_project(intent_text="做一块木质铭牌")
    cost = estimate_project_cost(s.tokens_used, settings.llm_model)
    print(f"tokens_used={s.tokens_used}  budget={s.token_budget}  model={settings.llm_model}")
    print(f"单票 LLM 成本 ≈ ¥{cost:.4f}  红线 ¥{settings.cost_cap}")
    print("毛利红线:", "达标" if cost <= settings.cost_cap else "超限")


if __name__ == "__main__":
    asyncio.run(main())
