"""鉴权（共享基建）：RBAC 最小实现（切片用 stub，生产接 JWT 中间件）。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    user_id: str
    roles: frozenset[str]


def require_role(principal: Principal, role: str) -> bool:
    return role in principal.roles
