"""P0 冻结契约：跨模块数据结构（Schema）。

这些是模块 A/B/C 之间唯一的共享事实，变更走版本号 + 会签。
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class DesignSpec(BaseModel):
    """模块 B 输出：从文字/图片抽取的设计规格。"""
    item: str
    material_hint: Optional[str] = None
    size_mm: tuple[float, float] = Field(default=(100.0, 100.0))
    style: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class CutParams(BaseModel):
    """模块 C 输出：确定性参数（模型不可生成）。"""
    machine: str
    material_id: str
    thickness_mm: float
    power: int
    speed: int
    passes: int
    focus: float
    min_power: int
    max_power: int
    source_rule_version: str


class Placement(BaseModel):
    item_id: str
    x: float
    y: float
    rotation: float = 0.0


class NestResult(BaseModel):
    placements: list[Placement]
    utilization: float = Field(ge=0.0, le=1.0)


class BOMItem(BaseModel):
    material_id: str
    name: str
    qty: int
    unit: str


class BOM(BaseModel):
    items: list[BOMItem]
    total: float
    add_to_cart_url: str


class JobResult(BaseModel):
    job_id: str
    status: str


class PreviewCheck(BaseModel):
    ok: bool
    issues: list[str] = Field(default_factory=list)
    score: float = Field(default=0.0, ge=0.0, le=1.0)
