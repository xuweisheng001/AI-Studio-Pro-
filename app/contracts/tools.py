"""P0 冻结契约：7 个工具签名（模块 A 消费，B/C 实现）。

每个工具：name + 输入/输出模型 + 是否幂等 + 是否确定性。
模块 A 只依赖本文件，B/C 实现必须满足此契约。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from .schemas import BOM, CutParams, DesignSpec, JobResult, NestResult, PreviewCheck


class IntentFromImageIn(BaseModel):
    image: str  # 图片 URL 或 base64


class GenerateSvgIn(BaseModel):
    spec: DesignSpec


class RetrieveAssetsIn(BaseModel):
    query: str


class PreviewCheckIn(BaseModel):
    svg: str
    intent: str


class CalcParamsIn(BaseModel):
    machine: str
    material_id: str
    thickness_mm: float


class NestItemIn(BaseModel):
    id: str
    w: float
    h: float


class NestLayoutIn(BaseModel):
    items: list[NestItemIn]
    sheet_w: float
    sheet_h: float


class CreateBomIn(BaseModel):
    project_id: str
    material_id: str
    material_name: str
    qty: int


class SendJobIn(BaseModel):
    machine: str
    project_id: str
    params: CutParams


@dataclass(frozen=True)
class ToolSpec:
    name: str
    owner: str          # B 或 C
    input: type[BaseModel]
    output: type[BaseModel] | None
    idempotent: bool
    deterministic: bool  # True = 模型不可生成，结果必须可复现


TOOLS: dict[str, ToolSpec] = {
    "intent_from_image": ToolSpec("intent_from_image", "B", IntentFromImageIn, DesignSpec, True, False),
    "generate_svg": ToolSpec("generate_svg", "B", GenerateSvgIn, None, True, False),
    "retrieve_assets": ToolSpec("retrieve_assets", "B", RetrieveAssetsIn, None, True, False),
    "preview_check": ToolSpec("preview_check", "B", PreviewCheckIn, PreviewCheck, True, False),
    "calc_params": ToolSpec("calc_params", "C", CalcParamsIn, CutParams, False, True),
    "nest_layout": ToolSpec("nest_layout", "C", NestLayoutIn, NestResult, False, True),
    "create_bom": ToolSpec("create_bom", "C", CreateBomIn, BOM, True, True),
    "send_job": ToolSpec("send_job", "C", SendJobIn, JobResult, True, False),
}
