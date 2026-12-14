"""Token 估算（共享基建）：为预算控制提供粗粒度计数。"""
from __future__ import annotations

import json


def estimate_tokens(obj) -> int:
    if obj is None:
        return 0
    if isinstance(obj, str):
        return max(1, len(obj) // 4)
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump()
    if isinstance(obj, (dict, list)):
        return max(1, len(json.dumps(obj, ensure_ascii=False)) // 4)
    return 1
