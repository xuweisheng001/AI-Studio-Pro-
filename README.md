# xTool AI Studio Pro

从创意到成品的商业 Agent 落地代码。按 3 人模块划分：

- **共享基建 `app/core`**：工具框架（重试/熔断/幂等）、幂等键、可观测、鉴权、DB
- **模块 A `app/modules/orchestration`**：Planner/Reasoner + Tool-Use + 状态机
- **模块 B `app/modules/multimodal`**：VLM 意图 / SVG 生成 / RAG / 预览校验（当前为 mock）
- **模块 C `app/modules/machine`**：参数引擎（确定性）/ nesting / BOM / send_job

## 垂直切片（当前可运行）

```
一句话/一张图 → intent → design → material → nest → param → confirm → cut → done
```

关键约束：**参数由 `material_rules` 规则库确定性产出，模型不可生成**。

## 运行

```bash
pip install -r requirements.txt
python -m scripts.demo          # 跑通垂直切片
pytest -q                       # 单元 + 契约 + 切片测试
```

## 说明

`app/modules/orchestration/graph.py` 是零重依赖的纯 Python 状态机（与 LangGraph 同构）；
`graph_langgraph.py` 是生产用 LangGraph 绑定（需安装 langgraph）。
