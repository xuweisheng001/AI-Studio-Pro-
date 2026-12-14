"""V3 评测：端云路由命中率 + 断网/隐私覆盖 + reward 分布。"""
from __future__ import annotations

from app.core.edge import EdgeRouter
from app.rl.policy import train

ROUTING_CASES = [
    (("design", False, True), "cloud"),
    (("plan", False, True), "cloud"),
    (("intent_text", False, True), "edge"),
    (("intent_image", False, True), "edge"),
    (("intent_text", True, True), "edge"),   # 隐私 → 端侧
    (("intent_text", False, False), "edge"),  # 断网 → 端侧
]


def eval_routing() -> float:
    r = EdgeRouter()
    ok = sum(1 for args, exp in ROUTING_CASES if r.route(*args) == exp)
    return ok / len(ROUTING_CASES)


def eval_reward() -> dict:
    _, hist = train(epochs=300, seed=0)
    early = sum(hist[:20]) / 20
    late = sum(hist[-20:]) / 20
    return {
        "early": round(early, 3),
        "late": round(late, 3),
        "improved": late > early + 0.2,
        "min": round(min(hist), 3),
        "max": round(max(hist), 3),
    }


def main() -> None:
    acc = eval_routing()
    r = eval_reward()
    print(f"端云路由命中率: {acc:.0%}")
    print(f"断网/隐私覆盖: {'通过' if acc == 1.0 else '未通过'}")
    print(f"reward 分布: early={r['early']} late={r['late']} min={r['min']} max={r['max']}")
    print("训练收敛:", "通过" if r["improved"] else "未通过")
    ok = acc == 1.0 and r["improved"]
    print("综合判定:", "通过" if ok else "未通过")


if __name__ == "__main__":
    main()
