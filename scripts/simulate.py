"""模拟真实流量与业务数据。

用法：
  python -m scripts.simulate                        # mock，快，测指标口径
  python -m scripts.simulate --provider qwen --n 10 # 真实模型，测成本/延迟
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import random
import struct
import time
import zlib

AP = argparse.ArgumentParser()
AP.add_argument("--n", type=int, default=200)
AP.add_argument("--concurrency", type=int, default=20)
AP.add_argument("--seed", type=int, default=42)
AP.add_argument("--provider", choices=["mock", "qwen"], default="mock")
ARGS = AP.parse_args()

if ARGS.provider == "mock":
    os.environ["LLM_PROVIDER"] = "mock"
    os.environ["VLM_PROVIDER"] = "mock"
    os.environ["EMBEDDING_PROVIDER"] = "mock"
    os.environ["VECTOR_PROVIDER"] = "mock"

# 延迟导入，确保 provider env 生效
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


def _png_data_url(w: int = 200, h: int = 120, rgb=(120, 80, 40)) -> str:
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = (b"\x00" + bytes(rgb) * w) * h
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


DATA_URL = _png_data_url()


async def run_one(i: int, rng: random.Random, provider: str) -> dict:
    segment = rng.choice(list(SEGMENTS))
    use_image = provider == "qwen" and rng.random() < 0.3
    intent = rng.choice(INTENTS)
    t0 = time.perf_counter()
    if use_image:
        state = await run_project(image=DATA_URL)
    else:
        state = await run_project(intent_text=intent)
    lat = time.perf_counter() - t0

    cfg = SEGMENTS[segment]
    subscribed = rng.random() < cfg["convert"]
    attach = bool(state.bom and state.bom.items) and rng.random() < 0.5
    revenue = (cfg["fee"] if subscribed else 0.0) + (state.bom.total if attach else 0.0)
    return {
        "project": i,
        "segment": segment,
        "input": "image" if use_image else "text",
        "status": state.status,
        "material": state.material_id,
        "latency": lat,
        "tokens": state.tokens_used,
        "subscribed": subscribed,
        "attach": attach,
        "revenue": round(revenue, 2),
        "cost": estimate_project_cost(state.tokens_used, settings.llm_model),
    }


async def main() -> None:
    if ARGS.provider == "qwen":
        print("⚠️  使用真实模型（qwen），将产生真实 API 调用与成本。")
    rng = random.Random(ARGS.seed)
    sem = asyncio.Semaphore(ARGS.concurrency)

    async def one(i: int) -> dict:
        async with sem:
            return await run_one(i, rng, ARGS.provider)

    t0 = time.perf_counter()
    results = await asyncio.gather(*[one(i) for i in range(ARGS.n)])
    total = time.perf_counter() - t0

    report = aggregate(results, total)
    report["seed"] = ARGS.seed
    report["concurrency"] = ARGS.concurrency
    report["provider"] = ARGS.provider
    report["model"] = settings.llm_model

    print(json.dumps(report, ensure_ascii=False, indent=2))
    with open("sim_report.json", "w", encoding="utf-8") as f:
        json.dump({"summary": report, "samples": results[:20]}, f, ensure_ascii=False, indent=2)
    print("written: sim_report.json")


if __name__ == "__main__":
    asyncio.run(main())
