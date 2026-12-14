"""业务指标聚合（纯函数，可测试）。"""
from __future__ import annotations


def aggregate(results: list[dict], total_seconds: float) -> dict:
    n = len(results)
    if n == 0:
        return {}
    done = sum(1 for r in results if r.get("status") == "DONE")
    sub = sum(1 for r in results if r.get("subscribed"))
    attach = sum(1 for r in results if r.get("attach") and r.get("status") == "DONE")
    lats = sorted(r.get("latency", 0.0) for r in results)
    p95 = lats[int(n * 0.95) - 1] if n else 0.0
    return {
        "total": n,
        "done": done,
        "done_rate": round(done / n, 4),
        "human_handoff": sum(1 for r in results if r.get("status") == "HUMAN_HANDOFF"),
        "qps": round(n / total_seconds, 1) if total_seconds else 0.0,
        "avg_latency_ms": round(sum(lats) / n * 1000, 1),
        "p95_latency_ms": round(p95 * 1000, 1),
        "subscription_rate": round(sub / n, 4),
        "bom_attach_rate": round(attach / max(done, 1), 4),
        "avg_cost_cny": round(sum(r.get("cost", 0.0) for r in results) / n, 6),
        "arpu_cny": round(sum(r.get("revenue", 0.0) for r in results) / n, 2),
    }
