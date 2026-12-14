"""应用配置（环境变量驱动，自动加载项目根目录 .env）。"""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "dev")
        self.pg_dsn = os.getenv("PG_DSN", "postgresql://aisp:aisp@localhost:5433/aisp")
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

        # 模型与 provider
        self.llm_model = os.getenv("LLM_MODEL", "qwen-plus")
        self.vlm_model = os.getenv("VLM_MODEL", "qwen-vl-plus")
        self.llm_provider = os.getenv("LLM_PROVIDER", "mock")
        self.vlm_provider = os.getenv("VLM_PROVIDER", "mock")

        # DashScope（通义千问）OpenAI 兼容接口
        self.dashscope_api_key = os.getenv("DASHSCOPE_API_KEY", "")
        self.dashscope_base_url = os.getenv(
            "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
        )

        # 机器下发
        self.machine_provider = os.getenv("MACHINE_PROVIDER", "mock")
        self.machine_api_url = os.getenv("MACHINE_API_URL", "")
        self.machine_api_key = os.getenv("MACHINE_API_KEY", "")

        # 向量库与 embedding
        self.vector_provider = os.getenv("VECTOR_PROVIDER", "mock")
        self.milvus_uri = os.getenv("MILVUS_URI", "http://localhost:19530")
        self.milvus_collection = os.getenv("MILVUS_COLLECTION", "assets")
        self.embedding_provider = os.getenv("EMBEDDING_PROVIDER", "mock")
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")

        self.edge_enabled = os.getenv("EDGE_ENABLED", "1") == "1"
        self.edge_base_url = os.getenv("EDGE_BASE_URL", "http://localhost:11434/v1")
        self.edge_llm_model = os.getenv("EDGE_LLM_MODEL", "qwen2.5:1.5b")
        self.edge_vlm_model = os.getenv("EDGE_VLM_MODEL", "qwen2.5-vl:7b")
        self.cost_cap = float(os.getenv("COST_CAP", "3.0"))


settings = Settings()
