"""真 LangGraph 全链路演示。"""
from __future__ import annotations

import asyncio

from app.modules.orchestration.graph_langgraph import run_langgraph


async def main() -> None:
    result = await run_langgraph("做一块木质铭牌")
    print("status:", result["status"])
    print("material:", result.get("material_id"))
    print("params:", result.get("params"))
    print("bom.total:", result.get("bom").total if result.get("bom") else None)


if __name__ == "__main__":
    asyncio.run(main())
