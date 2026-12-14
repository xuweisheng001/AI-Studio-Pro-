"""真实全链路演示：图片 → VLM → LLM → 设计 → 参数 → BOM → job。

生成一张本地 PNG（data URL）验证 VLM 真实调用，不依赖外部图片 URL。
"""
from __future__ import annotations

import asyncio
import base64
import struct
import zlib

from app.modules.orchestration.graph import run_project


def make_png(width: int, height: int, rgb=(255, 255, 255)) -> bytes:
    def chunk(typ: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    row = b"\x00" + bytes(rgb) * width
    raw = row * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


async def main() -> None:
    png = make_png(200, 120, (120, 80, 40))  # 木质色块
    data_url = "data:image/png;base64," + base64.b64encode(png).decode()
    state = await run_project(image=data_url)
    print("status:", state.status)
    print("spec.item:", state.spec.item if state.spec else None)
    print("spec.material_hint:", state.spec.material_hint if state.spec else None)
    print("params:", state.params)
    print("nest.utilization:", state.nest.utilization if state.nest else None)
    print("bom.total:", state.bom.total if state.bom else None)
    print("job:", state.job)


if __name__ == "__main__":
    asyncio.run(main())
