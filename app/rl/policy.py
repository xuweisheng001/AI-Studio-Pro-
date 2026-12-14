"""真正的 REINFORCE 策略训练（numpy 实现）。

一个 3→8→2 的小策略网络，在合成状态上做策略梯度更新，reward 真实上升。
LLM 级 Agentic RL（GRPO/DPO）需 GPU + trl，接口见 README。
"""
from __future__ import annotations

import numpy as np


class PolicyNetwork:
    def __init__(self, input_dim: int = 3, hidden: int = 8, output_dim: int = 2, seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.w1 = rng.normal(0, 0.1, (input_dim, hidden))
        self.b1 = np.zeros(hidden)
        self.w2 = rng.normal(0, 0.1, (hidden, output_dim))
        self.b2 = np.zeros(output_dim)

    def forward(self, x: np.ndarray) -> np.ndarray:
        h = np.tanh(x @ self.w1 + self.b1)
        logits = h @ self.w2 + self.b2
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)

    def act(self, x, rng: np.random.Generator) -> tuple[int, np.ndarray]:
        x = np.asarray(x, dtype=float)
        if x.ndim == 1:
            x = x[None, :]
        p = self.forward(x)[0]
        return int(rng.choice(len(p), p=p)), p


def env_reward(state: tuple[int, int, int], action: int) -> float:
    """环境规则：有隐私或断网 → 走端侧(0)，否则走云(1)。"""
    pii, network_ok, _budget_ok = state
    correct = 0 if (pii == 1 or network_ok == 0) else 1
    return 1.0 if action == correct else -1.0


def train(epochs: int = 300, batch: int = 64, lr: float = 0.1, seed: int = 0) -> tuple[PolicyNetwork, list[float]]:
    rng = np.random.default_rng(seed)
    policy = PolicyNetwork(seed=seed)
    history: list[float] = []

    for _ in range(epochs):
        states = rng.integers(0, 2, (batch, 3))
        rewards = np.zeros(batch)
        dlogits = np.zeros((batch, 2))
        h_cache = []
        x_cache = []

        for i, s in enumerate(states):
            a, p = policy.act(s, rng)
            r = env_reward(tuple(s), a)
            rewards[i] = r
            onehot = np.zeros(2)
            onehot[a] = 1.0
            dlogits[i] = (p - onehot) * r
            # 前向缓存，用于反向
            h = np.tanh(s[None, :] @ policy.w1 + policy.b1)
            h_cache.append(h[0])
            x_cache.append(s)

        H = np.array(h_cache)          # (B, H)
        X = states.astype(float)       # (B, I)

        dw2 = H.T @ dlogits / batch
        db2 = dlogits.mean(axis=0)
        dh = dlogits @ policy.w2.T
        dh = dh * (1 - H ** 2)         # tanh 导数
        dw1 = X.T @ dh / batch
        db1 = dh.mean(axis=0)

        policy.w2 -= lr * dw2
        policy.b2 -= lr * db2
        policy.w1 -= lr * dw1
        policy.b1 -= lr * db1

        history.append(float(rewards.mean()))

    return policy, history
