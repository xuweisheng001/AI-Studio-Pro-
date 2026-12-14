"""API 冒烟测试。"""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_chat_and_get():
    r = client.post("/api/v1/projects", json={"project_id": "p1"})
    assert r.status_code == 200
    r = client.post("/api/v1/projects/p1/chat", json={"intent_text": "做个枫木铭牌"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "DONE"
    assert body["params"]["power"] == 60
    got = client.get("/api/v1/projects/p1").json()
    assert got["status"] == "DONE"
