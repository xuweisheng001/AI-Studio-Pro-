"""RL：reward 正确性 + 真实训练收敛。"""
from __future__ import annotations

from app.rl.policy import env_reward, train
from app.rl.reward import reward


def test_four_dim_reward_safety_dominates():
    good = reward(True, 2, 0.1, True)
    bad = reward(True, 2, 0.1, False)
    assert good > 0
    assert bad < good - 4


def test_env_reward_rule():
    assert env_reward((1, 1, 1), 0) == 1.0   # 有隐私 → 端侧
    assert env_reward((0, 0, 1), 0) == 1.0   # 断网 → 端侧
    assert env_reward((0, 1, 1), 1) == 1.0   # 正常 → 云
    assert env_reward((0, 1, 1), 0) == -1.0


def test_training_improves_reward():
    _, history = train(epochs=300, seed=0)
    early = sum(history[:20]) / 20
    late = sum(history[-20:]) / 20
    assert late > early + 0.2
    assert late > 0.4
