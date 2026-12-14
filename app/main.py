"""FastAPI 应用入口：lifespan 注入 PG/内存存储。"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import configure_stores, router
from app.core.factory import create_stores


@asynccontextmanager
async def lifespan(app: FastAPI):
    stores = await create_stores()
    configure_stores(stores.checkpoint, stores.outbox)
    app.state.stores = stores
    yield
    await stores.close()


app = FastAPI(title="xTool AI Studio Pro", version="0.1.0", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
