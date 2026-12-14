"""端云路由（共享基建）：按任务类型/隐私/网络/延迟预算决定端侧或云端。"""
from __future__ import annotations

CLOUD_TASKS = {"design", "plan"}


class EdgeRouter:
    def route(
        self,
        task: str,
        input_has_pii: bool = False,
        network_ok: bool = True,
        latency_budget_ms: int = 3000,
    ) -> str:
        if task in CLOUD_TASKS:
            return "cloud"
        if not network_ok or input_has_pii:
            return "edge"
        return "edge"  # 意图/安全/控制默认端侧，低延迟
