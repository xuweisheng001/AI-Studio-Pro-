"""模拟真实流量与业务数据：生成用户/意图，跑编排，聚合 P7/P8 指标。"""
from __future__ import annotations

import asyncio
import json
import os
import random
import time

os.environ["LLM_PROVIDER"] = "mock"
os.environ["VLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["VECTOR_PROVIDER"] = "mock"

from app.config import settings
from app.core.cost import estimate_project_cost
from app.modules.orchestration.graph import run_project
from app.simulation import aggregate

INTENTS = [
    "做一块木质铭牌",
    "亚克力灯牌",
    "木制相框",
    "亚克力展示架",
    "枫木书签",
    "激光雕刻一个木盒子",
]

SEGMENTS = {
    "creator": {"convert": 0.04, "fee": 15.0},
    "small_business": {"convert": 0.12, "fee": 49.0},
    "edu": {"convert": 0.02, "fee": 9.0},
}


async def run_one(i: int, rng: random.Random) -> dict:
    segment = rng.choice(list(SEGMENTS))
    intent = rng.choice(INTENTS)
    t0 = time.perf_counter()
    state = await run_project(intent_text=intent)
    lat = time.perf_counter() - t0

    cfg = SEGMENTS[segment]
    subscribed = rng.random() < cfg["convert"]
    attach = bool(state.bom and state.bom.items) and rng.random() < 0.5
    revenue = (cfg["fee"] if subscribed else 0.0) + (state.bom.total if attach else 0.0)
    return {
        "project": i,
        "segment": segment,
        "intent": intent,
        "status": state.status,
        "material": state.material_id,
        "latency": lat,
        "tokens": state.tokens_used,
        "subscribed": subscribed,
        "attach": attach,
        "revenue": round(revenue, 2),
        "cost": estimate_project_cost(state.tokens_used, settings.llm_model),
    }


async def main(n: int = 200, concurrency: int = 20, seed: int = 42) -> None:
    rng = random.Random(seed)
    sem = asyncio.Semaphore(concurrency)

    async def one(i: int) -> dict:
        async with sem:
            return await run_one(i, rng)

    t0 = time.perf_counter()
    results = await asyncio.gather(*[one(i) for i in range(n)])
    total = time.perf_counter() - t0

    report = aggregate(results, total)
    report["seed"] = seed
    report["concurrency"] = concurrency
    report["model"] = settings.llm_model

    print(json.dumps(report, ensure_ascii=False, indent=2))
    with open("sim_report.json", "w", encoding="utf-8") as f:
        json.dump({"summary": report, "samples": results[:20]}, f, ensure_ascii=False, indent=2)
    print("written: sim_report.json")


if __name__ == "__main__":
    asyncio.run(main())
