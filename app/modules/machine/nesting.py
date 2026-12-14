"""二维排版（模块 C）：skyline bottom-left 装箱算法。

确定性、可复现；生产可替换为更优的混合整数规划或专业排料引擎。
"""
from __future__ import annotations

from app.contracts.schemas import NestResult, Placement


def pack(items: list[dict], sheet_w: float, sheet_h: float) -> NestResult:
    """items: [{"id": str, "w": float, "h": float}]"""
    # 高度优先排序，提升装箱率
    ordered = sorted(items, key=lambda r: (-r["h"], -r["w"]))
    skyline = [(0.0, sheet_w, 0.0)]  # (x, width, height)
    placements: list[Placement] = []
    placed_area = 0.0

    for it in ordered:
        pos = _find_position(it["w"], it["h"], skyline, sheet_w, sheet_h)
        if pos is None:
            continue
        x, y = pos
        placements.append(Placement(item_id=it["id"], x=round(x, 2), y=round(y, 2)))
        placed_area += it["w"] * it["h"]
        skyline = _update_skyline(skyline, x, it["w"], y + it["h"])

    utilization = placed_area / (sheet_w * sheet_h) if sheet_w * sheet_h else 0.0
    return NestResult(placements=placements, utilization=round(min(1.0, utilization), 4))


def _find_position(w: float, h: float, skyline, sheet_w: float, sheet_h: float):
    best = None
    for i, (sx, _sw, sh) in enumerate(skyline):
        if sx + w > sheet_w + 1e-9:
            break
        end = sx + w
        y = sh
        j = i
        while j < len(skyline) and skyline[j][0] + 1e-9 < end:
            y = max(y, skyline[j][2])
            j += 1
        if y + h > sheet_h + 1e-9:
            continue
        # bottom-left：优先最低 y，再最左 x
        if best is None or y < best[1] or (y == best[1] and sx < best[0]):
            best = (sx, y)
    return best


def _update_skyline(skyline, x: float, w: float, h: float):
    end = x + w
    new = []
    for sx, sw, sh in skyline:
        if sx + sw <= x + 1e-9 or sx >= end - 1e-9:
            new.append((sx, sw, sh))
            continue
        # 与 [x, end] 相交：保留左右两侧未被覆盖的部分
        if sx < x - 1e-9:
            new.append((sx, x - sx, sh))
        if sx + sw > end + 1e-9:
            new.append((end, sx + sw - end, sh))
    new.append((x, w, h))
    new.sort(key=lambda s: s[0])
    merged = []
    for seg in new:
        if seg[1] <= 1e-9:
            continue
        if merged and abs(merged[-1][2] - seg[2]) < 1e-9 and abs(merged[-1][0] + merged[-1][1] - seg[0]) < 1e-9:
            merged[-1] = (merged[-1][0], merged[-1][1] + seg[1], seg[2])
        else:
            merged.append(seg)
    return merged
