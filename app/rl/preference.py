"""偏好样本（preference）与 JSONL 导出，供 DPO/GRPO/PRM 消费。"""
from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass
class Trajectory:
    project_id: str
    state: dict
    steps: list[dict]
    reward: float


@dataclass
class PreferencePair:
    state: dict
    chosen: list[dict]
    rejected: list[dict]


def build_preference_pairs(trajectories: list[Trajectory]) -> list[PreferencePair]:
    groups: dict[str, list[Trajectory]] = {}
    for t in trajectories:
        groups.setdefault(t.project_id, []).append(t)
    pairs: list[PreferencePair] = []
    for group in groups.values():
        if len(group) < 2:
            continue
        best = max(group, key=lambda t: t.reward)
        worst = min(group, key=lambda t: t.reward)
        if best.reward > worst.reward:
            pairs.append(PreferencePair(best.state, best.steps, worst.steps))
    return pairs


def export_jsonl(pairs: list[PreferencePair], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for p in pairs:
            f.write(
                json.dumps(
                    {"state": p.state, "chosen": p.chosen, "rejected": p.rejected},
                    ensure_ascii=False,
                )
                + "\n"
            )
