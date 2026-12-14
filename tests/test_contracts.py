"""契约测试：7 个工具签名冻结，防接口漂移。"""
from __future__ import annotations

from app.contracts.tools import TOOLS


def test_all_seven_tools_frozen():
    expected = {
        "intent_from_image", "generate_svg", "retrieve_assets", "preview_check",
        "calc_params", "nest_layout", "create_bom", "send_job",
    }
    assert set(TOOLS) == expected


def test_deterministic_tools_flagged():
    # 关键字段（参数/排版/BOM）必须确定性，模型不可生成
    assert TOOLS["calc_params"].deterministic is True
    assert TOOLS["nest_layout"].deterministic is True
    assert TOOLS["create_bom"].deterministic is True


def test_write_tools_idempotent():
    assert TOOLS["create_bom"].idempotent is True
    assert TOOLS["send_job"].idempotent is True
