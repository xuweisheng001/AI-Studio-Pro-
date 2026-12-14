"""端云路由 + 偏好样本。"""
from __future__ import annotations

from app.core.edge import EdgeRouter
from app.rl.preference import PreferencePair, Trajectory, build_preference_pairs, export_jsonl


def test_edge_router():
    r = EdgeRouter()
    assert r.route("design") == "cloud"
    assert r.route("intent_text") == "edge"
    assert r.route("intent_text", input_has_pii=True) == "edge"
    assert r.route("intent_text", network_ok=False) == "edge"


def test_build_preference_pairs():
    trajs = [
        Trajectory("p1", {"s": 1}, [{"step": "a"}], reward=0.9),
        Trajectory("p1", {"s": 1}, [{"step": "b"}], reward=0.1),
        Trajectory("p2", {"s": 2}, [{"step": "c"}], reward=0.5),
    ]
    pairs = build_preference_pairs(trajs)
    assert len(pairs) == 1
    assert pairs[0].chosen[0]["step"] == "a"
    assert pairs[0].rejected[0]["step"] == "b"


def test_export_jsonl(tmp_path):
    pairs = [PreferencePair({"s": 1}, [{"a": 1}], [{"a": 0}])]
    path = str(tmp_path / "pairs.jsonl")
    export_jsonl(pairs, path)
    with open(path, encoding="utf-8") as f:
        lines = f.read().strip().splitlines()
    assert len(lines) == 1
    assert '"chosen"' in lines[0]
