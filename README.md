# xTool AI Studio Pro

xTool 激光业务的商业 Agent：把用户的**一句话 / 一张图**转化为**可执行的设计方案**，并驱动材料选择、二维排版、确定性参数、耗材 BOM 与机器任务下发，形成「创意 → 成品」的端到端闭环。

## 架构

系统分五层，遵循「确定性交给程序、不确定性交给模型、流程交给状态机」的原则：

| 层 | 模块 | 职责 |
| --- | --- | --- |
| 编排层 | `app/modules/orchestration` | LangGraph 同构状态机、Planner/Reasoner、Tool-Use、人工介入、断点续跑 |
| 能力层 | `app/modules/multimodal` | VLM 意图理解、SVG 生成、RAG、预览校验（经模型适配器接入） |
| 能力层 | `app/modules/machine` | 确定性参数引擎、skyline 二维装箱、BOM、幂等 send_job |
| 基建层 | `app/core` | 工具框架（重试/熔断/幂等）、幂等键、outbox、观测、鉴权、PG 持久化、LLM/VLM 适配器、存储工厂 |
| 契约层 | `app/contracts` | 冻结的 7 工具契约与跨模块 Schema |

## 技术栈

| 领域 | 选型 |
| --- | --- |
| 语言/运行时 | Python 3.11（兼容 3.9） |
| 编排 | LangGraph 同构状态机 + `graph_langgraph.py` 生产绑定 |
| 模型 | LLM/VLM 适配层：mock（离线/测试）+ 通义千问（DashScope） |
| 存储 | PostgreSQL（幂等键/outbox/checkpoint），不可用时自动回退内存 |
| API | FastAPI |
| 可观测 | trace_id 上下文 + 结构化日志（生产接 OpenTelemetry） |

## 目录结构

```
aistudio-pro/
├── app/
│   ├── contracts/        # P0 冻结契约
│   ├── core/             # 共享基建
│   ├── modules/          # 编排 / 多模态 / 机器 三模块
│   ├── api/ + main.py    # FastAPI 路由与应用入口
│   └── data/             # 材料参数规则表
├── db/schema.sql         # 7 表幂等 DDL
├── scripts/              # demo / 真实全链路 / 连通性 / 评测 / 模拟 / 建表
├── tests/                # 62 用例
├── .github/workflows/    # CI
├── docker-compose.yml
└── requirements.txt
```

## 快速开始

```bash
pip install -r requirements.txt
cp .env.example .env        # 填入 DASHSCOPE_API_KEY 等配置
docker compose up -d postgres
python -m scripts.init_pg    # 应用 db/schema.sql
python -m pytest -q          # 62 用例
```

## 运行

```bash
# 端到端（离线，mock 模型）
python -m scripts.demo

# 真实全链路（图片 → VLM → LLM → 参数 → BOM，需 qwen key）
python -m scripts.demo_real

# 通义千问连通性
python -m scripts.smoke_qwen

# 评测（护栏 + golden set）
python -m scripts.eval

# 流量与业务数据模拟（mock，快速验证指标口径）
python -m scripts.simulate --n 200

# 真实模型成本/延迟（qwen，产生真实 API 调用）
python -m scripts.simulate --provider qwen --n 10
```

## 配置

| 变量 | 说明 | 默认 |
| --- | --- | --- |
| `LLM_PROVIDER` / `VLM_PROVIDER` | 模型实现：`mock` / `qwen` | `mock` |
| `DASHSCOPE_API_KEY` | 通义千问密钥 | — |
| `DASHSCOPE_BASE_URL` | DashScope OpenAI 兼容端点 | `https://dashscope.aliyuncs.com/compatible-mode/v1` |
| `LLM_MODEL` / `VLM_MODEL` | 模型名 | `qwen-plus` / `qwen3-vl-plus` |
| `PG_DSN` | PostgreSQL 连接串 | `postgresql://aisp:aisp@localhost:5433/aisp` |
| `VECTOR_PROVIDER` | 向量库实现：`mock` / `milvus` | `mock` |
| `MILVUS_URI` | Milvus 地址 | `http://localhost:19530` |
| `EMBEDDING_PROVIDER` | embedding 实现：`mock` / `qwen` | `mock` |

模型接入方式：实现 `LLMClient` / `VLMClient` 接口，并在 `create_llm_client` / `create_vlm_client` 注册对应 provider，编排与工具层零改动。

## 核心设计

- **确定性优先**：监管/参数类字段由规则库与纯函数产出，模型不可生成；`calc_params` 越界即 `UnsafeParams`，端侧二次校验。
- **显式状态机**：流程走向由 plan + 条件边控制，模型不得改状态。
- **长时序可恢复**：`checkpoint` 按 `project_id` 持久化，服务重启后断点续跑。
- **写操作幂等**：`create_bom` / `send_job` 走幂等键，`ON CONFLICT` 兜底。
- **事件不丢不重**：`outbox` 出站箱 + 投递器。
- **模型可插拔**：mock / qwen 双实现，环境变量切换。

## 团队分工（3 人）

| 角色 | 模块 |
| --- | --- |
| Dev A（牵头） | 编排与长时序 + 共享基建 |
| Dev B | 多模态与生成 |
| Dev C | 机器与参数 |

## 测试

`python -m pytest -q`：单元（参数安全/装箱/规则版本化）、契约（7 工具签名）、垂直切片、人工介入、断点续跑（内存 + PG）、幂等、模型适配器、API→PG 全链路。

## 评测

`python -m scripts.eval` 运行确定性护栏（未知材料阻断、越界拦截、材料归一化）与 golden set 设计/材料准确率；`LLM_PROVIDER=qwen` 时走真实模型。

## 模拟与压测

`scripts/simulate.py` 生成用户分群（creator / small_business / edu）与意图，并发跑编排，产出付费转化率、耗材 attach、ARPU、延迟、单票成本等指标到 `sim_report.json`；`scripts/load_test.py` 输出 QPS / 平均 / P95 延迟。

## CI

GitHub Actions：push / PR 触发，起 Postgres 服务容器，执行 `pytest` 与护栏评测。

## 安全

- 密钥只存放在 `.env`（已 `.gitignore`），不进入版本库；生产建议迁移至 Vault/KMS。
- 关键写操作需人工确认，越权/注入由 Schema 校验与工具级权限拦截。

## 路线图

| 项 | 状态 |
| --- | --- |
| 真实模型 client（mock / qwen / openai / vllm，provider 注册表） | ✅ 已完成 |
| 真实机器 API 与端侧控制闭环（MachineClient） | ✅ 已完成 |
| 可观测（Prometheus 指标 + `/metrics`） | ✅ 已完成 |
| 评测集扩充与回归门禁 | 进行中 |
