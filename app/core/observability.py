"""可观测性（共享基建）：trace_id 上下文 + 结构化日志。"""
from __future__ import annotations

import contextvars
import logging
import uuid

trace_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def current_trace_id() -> str:
    return trace_id_var.get() or ""


def new_trace_id() -> str:
    tid = uuid.uuid4().hex[:16]
    trace_id_var.set(tid)
    return tid


def log_event(action: str, **fields: object) -> None:
    logging.getLogger("aisp").info(
        "trace_id=%s action=%s %s", current_trace_id(), action, fields
    )
