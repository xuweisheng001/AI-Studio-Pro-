"""初始化数据库：应用 db/schema.sql。"""
from __future__ import annotations

import asyncio

from app.core.pg import apply_schema, create_pool


async def main() -> None:
    pool = await create_pool()
    await apply_schema(pool)
    print("schema applied")
    await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
