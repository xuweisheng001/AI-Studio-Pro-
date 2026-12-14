"""压测骨架：并发跑 N 个项目（mock），输出 QPS / 平均 / P95 延迟。"""
from __future__ import annotations

import asyncio
import os
import time

os.environ["LLM_PROVIDER"] = "mock"
os.environ["VLM_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["VECTOR_PROVIDER"] = "mock"

from app.modules.orchestration.graph import run_project


async def main(n: int = 50, concurrency: int = 10) -> None:
    sem = asyncio.Semaphore(concurrency)

    async def one(i: int) -> float:
        async with sem:
            t0 = time.perf_counter()
            await run_project(intent_text=f"做一块木质铭牌 {i}")
            return time.perf_counter() - t0

    t0 = time.perf_counter()
    lats = await asyncio.gather(*[one(i) for i in range(n)])
    total = time.perf_counter() - t0
    lats = sorted(lats)
    p95 = lats[int(n * 0.95) - 1] if n else 0.0
    print(f"n={n} concurrency={concurrency}")
    print(f"QPS≈{n / total:.1f}  平均={sum(lats) / n:.3f}s  P95={p95:.3f}s")


if __name__ == "__main__":
    asyncio.run(main())
