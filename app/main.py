"""FastAPI 应用入口：lifespan 注入 PG/内存存储。"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response

from app.api.routes import configure_stores, router
from app.core.factory import create_stores
from app.core.metrics import API_REQUESTS, CONTENT_TYPE_LATEST, metrics_bytes


@asynccontextmanager
async def lifespan(app: FastAPI):
    stores = await create_stores()
    configure_stores(stores.checkpoint, stores.outbox)
    app.state.stores = stores
    yield
    await stores.close()


app = FastAPI(title="xTool AI Studio Pro", version="0.1.0", lifespan=lifespan)
app.include_router(router)


@app.middleware("http")
async def count_requests(request: Request, call_next):
    response = await call_next(request)
    API_REQUESTS.labels(request.method, request.url.path).inc()
    return response


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/metrics")
async def metrics() -> Response:
    return Response(content=metrics_bytes(), media_type=CONTENT_TYPE_LATEST)
