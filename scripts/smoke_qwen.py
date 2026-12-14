"""通义千问连通性冒烟：验证 DASHSCOPE_API_KEY / 模型可用。"""
from __future__ import annotations

import asyncio

from app.core.llm import create_llm_client, create_vlm_client


async def main() -> None:
    llm = create_llm_client()
    print("LLM 文本：", await llm.complete("你是 xTool 创意助手", "用一句话介绍激光雕刻能做什么"))
    print("LLM JSON：", await llm.complete_json(
        "你是 xTool 创意助手",
        "用户想做一个木质铭牌，输出设计规格",
        {"type": "object"},
    ))
    vlm = create_vlm_client()
    print("VLM 已就绪：", type(vlm).__name__)


if __name__ == "__main__":
    asyncio.run(main())
