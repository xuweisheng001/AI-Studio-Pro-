"""真实 RL 训练：REINFORCE 策略训练，打印 reward 上升曲线。"""
from __future__ import annotations

from app.rl.policy import train


def main() -> None:
    policy, history = train(epochs=300, seed=0)
    early = sum(history[:20]) / 20
    late = sum(history[-20:]) / 20
    print(f"早期平均 reward: {early:.3f}")
    print(f"后期平均 reward: {late:.3f}")
    print("训练收敛:", "是（reward 上升）" if late > early else "否")


if __name__ == "__main__":
    main()
