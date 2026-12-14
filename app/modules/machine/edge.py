"""端侧离线队列（模块 C）：断网时已确认任务先落本地，网络恢复后重投。"""
from __future__ import annotations


class EdgeQueue:
    def __init__(self) -> None:
        self._jobs: dict[str, dict] = {}

    def enqueue(self, job: dict) -> None:
        # 幂等：同 job_id 覆盖，不重复
        self._jobs[job["job_id"]] = job

    def pending(self) -> list[dict]:
        return list(self._jobs.values())

    def mark_sent(self, job_id: str) -> None:
        self._jobs.pop(job_id, None)
