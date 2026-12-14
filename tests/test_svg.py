"""SVG 生成与沙箱校验。"""
from __future__ import annotations

from app.contracts.schemas import DesignSpec
from app.modules.multimodal.svg import is_safe_svg, render_svg, validate_svg


def test_render_svg_valid_and_contains_item():
    spec = DesignSpec(item="铭牌", material_hint="maple_3mm", size_mm=(120.0, 80.0))
    svg = render_svg(spec)
    assert "铭牌" in svg
    assert validate_svg(svg) == []


def test_reject_script():
    assert not is_safe_svg('<svg><script>alert(1)</script></svg>')


def test_reject_event_handler():
    assert not is_safe_svg('<svg><rect onclick="alert(1)"/></svg>')


def test_reject_doctype():
    assert not is_safe_svg('<!DOCTYPE svg><svg/>')


def test_reject_foreign_object():
    assert not is_safe_svg('<svg><foreignObject></foreignObject></svg>')


def test_reject_disallowed_tag():
    assert not is_safe_svg('<svg><iframe/></svg>')
