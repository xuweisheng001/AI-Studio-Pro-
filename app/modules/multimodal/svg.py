"""SVG 生成与沙箱（模块 B）：确定性渲染 + 白名单校验。"""
from __future__ import annotations

import xml.etree.ElementTree as ET

from app.contracts.schemas import DesignSpec

ALLOWED_TAGS = {
    "svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "path", "text", "tspan", "defs", "lineargradient", "radialgradient", "stop",
}
ALLOWED_ATTRS = {
    "x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "x1", "y1", "x2", "y2",
    "points", "d", "fill", "stroke", "stroke-width", "opacity", "font-size",
    "font-family", "text-anchor", "dominant-baseline", "transform", "viewbox",
    "xmlns", "gradientunits", "offset", "stop-color", "stop-opacity", "style",
}
FORBIDDEN = [
    "<script", "javascript:", "onload", "onerror", "foreignobject",
    "<!doctype", "<!entity", "data:text/html",
]


def render_svg(spec: DesignSpec) -> str:
    """由 DesignSpec 确定性渲染一个合法 SVG。"""
    w, h = spec.size_mm
    font = max(8, int(min(w, h) * 0.2))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">'
        f'<rect x="0" y="0" width="{w}" height="{h}" fill="#f5e6c8" '
        f'stroke="#8b5a2b" stroke-width="2"/>'
        f'<text x="{w / 2}" y="{h / 2}" font-size="{font}" text-anchor="middle" '
        f'dominant-baseline="middle" fill="#5a3b1e">{spec.item}</text>'
        f'</svg>'
    )


def validate_svg(svg: str) -> list[str]:
    """白名单沙箱校验，返回问题列表（空 = 通过）。"""
    low = svg.lower()
    issues = [f"forbidden content: {bad}" for bad in FORBIDDEN if bad in low]
    if issues:
        return issues
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return [f"invalid xml: {e}"]
    if _tag(root) != "svg":
        issues.append("root must be <svg>")
    _walk(root, issues)
    return issues


def is_safe_svg(svg: str) -> bool:
    return not validate_svg(svg)


def _walk(el, issues: list[str]) -> None:
    tag = _tag(el)
    if tag not in ALLOWED_TAGS:
        issues.append(f"disallowed tag: {tag}")
    for key in el.attrib:
        if _key(key) not in ALLOWED_ATTRS:
            issues.append(f"disallowed attr: {key}")
    for child in el:
        _walk(child, issues)


def _tag(el) -> str:
    return el.tag.split("}")[-1].lower()


def _key(key: str) -> str:
    return key.split("}")[-1].lower()
