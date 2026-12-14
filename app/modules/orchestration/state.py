"""项目状态（模块 A）。

与 LangGraph 的 TypedDict/State 同构；纯 Python 用 dataclass 承载。
关键约束：状态跃迁由编排器控制，模型不得直接改状态。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.contracts.schemas import BOM, CutParams, DesignSpec, JobResult, NestResult


@dataclass
class ProjectState:
    project_id: str
    user_id: str = "u1"
    intent_text: str = ""
    image: str | None = None
    status: str = "IDEA"
    spec: DesignSpec | None = None
    plan: list[str] = field(default_factory=list)
    idx: int = 0
    design: dict = field(default_factory=dict)
    material_id: str = ""
    material_name: str = ""
    thickness_mm: float = 0.0
    nest: NestResult | None = None
    params: CutParams | None = None
    bom: BOM | None = None
    job: JobResult | None = None
    errors: list[str] = field(default_factory=list)
    step_count: int = 0
    max_steps: int = 10
    token_budget: int = 3000
    tokens_used: int = 0
    replan_count: int = 0
    last_result: object = None
    # 人机协作
    human_required: bool = False
    human_reason: str = ""
    approved: bool = False
