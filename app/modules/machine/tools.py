"""模块 C 工具实现：calc_params / nest_layout / create_bom / send_job。

nest_layout 使用真实 skyline 二维装箱；send_job 通过 MachineClient
下发（端侧安全校验 + 幂等）。
"""
from __future__ import annotations

from app.contracts.schemas import BOM, BOMItem
from app.core.idempotency import IdempotencyStore
from app.modules.machine.client import MachineClient, MockMachineClient
from app.modules.machine.nesting import pack
from app.modules.machine.params import MaterialRules, calc_params


def create_bom(project_id: str, material_id: str, material_name: str, qty: int) -> BOM:
    unit_price = 12.5  # 演示单价，生产接 ERP/耗材服务
    return BOM(
        items=[BOMItem(material_id=material_id, name=material_name, qty=qty, unit="张")],
        total=round(unit_price * qty, 2),
        add_to_cart_url=f"https://shop.xtool.com/cart/add?project={project_id}&sku={material_id}",
    )


def build_machine_tools(
    rules: MaterialRules | None = None,
    idem: IdempotencyStore | None = None,
    machine_client: MachineClient | None = None,
) -> dict:
    rules = rules or MaterialRules()
    idem = idem or IdempotencyStore()
    machine_client = machine_client or MockMachineClient()

    async def _calc_params(machine: str, material_id: str, thickness_mm: float):
        return calc_params(machine, material_id, thickness_mm, rules)

    async def _nest(items: list[dict], sheet_w: float, sheet_h: float):
        return pack(items, sheet_w, sheet_h)

    async def _bom(project_id: str, material_id: str, material_name: str, qty: int):
        key = f"bom:{project_id}:{material_id}:{qty}"

        async def do():
            return create_bom(project_id, material_id, material_name, qty)

        return await idem.get_or_run(key, do)

    async def _send(machine: str, project_id: str, params):
        key = f"send:{machine}:{project_id}"

        async def do():
            return await machine_client.submit_job(machine, project_id, params)

        return await idem.get_or_run(key, do)

    return {
        "calc_params": _calc_params,
        "nest_layout": _nest,
        "create_bom": _bom,
        "send_job": _send,
    }
