# 一、总体设计

v3 在 v2 之上新增两个横向层，不改变 v2 的编排决策逻辑：

```
            ┌──────────────────────────────────────────┐
            │  v2 编排层：Planner / Executor / Observe   │
            └───────────────┬──────────────────────────┘
                ┌───────────┴───────────┐
                ▼                       ▼
        ┌───────────────┐       ┌──────────────────┐
        │  端侧推理层    │       │  反馈奖励层       │
        │ EdgeRouter    │       │ reward / prefer  │
        │ 端侧小模型     │       │ 轨迹收集          │
        └───────────────┘       └──────────────────┘
```

| 层 | 职责 |
| --- | --- |
| 端侧推理层 | 端云任务切分、端侧小模型调用、断网降级 |
| 反馈奖励层 | 对执行轨迹打分、沉淀 preference 样本 |

# 二、端云协同 / 端侧推理

## 2.1 端云切分策略

| 任务 | 位置 | 理由 |
| --- | --- | --- |
| 文本意图识别 | 端侧小模型 | 低延迟、隐私 |
| VLM 图片理解 | 端侧量化 VLM 优先，云端兜底 | 隐私 + 延迟 |
| 设计/SVG 生成 | 云端 | 算力大 |
| 复杂规划/推理 | 云端 | 需要强模型 |
| 参数/安全校验 | 端侧 | 确定性、零延迟 |
| 机器控制 | 端侧 | 毫秒级 |

## 2.2 端侧模型适配器

provider 注册表扩展 `edge`（本地推理服务，如 Ollama / vLLM / 量化 qwen）：

```
class EdgeLLMClient(LLMClient):
    def __init__(self, base_url: str, model: str, timeout: float = 1.0):
        # 本地 OpenAI 兼容端点，低延迟
        ...
```

模型量化：端侧用 int4/int8 量化小模型（如 qwen2.5-1.5b / 量化 VLM），单次意图 ≤ 300ms。

## 2.3 端云路由（EdgeRouter）

按「任务类型 + 隐私 + 网络 + 延迟预算」决定走端侧还是云端：

```
class EdgeRouter:
    def route(self, task: str, input_has_pii: bool, network_ok: bool) -> str:
        if task in {"intent_text", "intent_image"} and not network_ok:
            return "edge"                 # 断网兜底
        if input_has_pii:
            return "edge"                 # 隐私不上云
        if task in {"design", "plan"}:
            return "cloud"                # 重任务走云
        return "edge"
```

## 2.4 断网降级

云端不可达时：意图/参数/已确认任务走端侧；复用 v2 的 `EdgeQueue`，网络恢复后重投。

# 三、Agentic RL 骨架

## 3.1 Reward 函数（四维）

```
def reward(success: bool, steps: int, cost: float, safe: bool) -> float:
    return (
        (1.0 if success else -1.0) * 2.0
        - 0.1 * steps
        - min(cost, 1.0)
        + (1.0 if safe else -5.0)      # 安全权重最高，越界强负分
    )
```

## 3.2 Preference 样本

结构：`(state, chosen_trajectory, rejected_trajectory, reward_chosen)`。

```
@dataclass
class PreferencePair:
    state: dict
    chosen: list[dict]     # 高 reward 轨迹
    rejected: list[dict]   # 低 reward 轨迹
```

收集方式：每次执行落一条轨迹 + reward；同一意图历史中取 reward 最高/最低各一条成对。

## 3.3 离线训练接口

输出 JSONL 数据集（供 DPO / GRPO / PRM 消费），不做真实训练：

```
{"state": {...}, "chosen": [...], "rejected": [...]}
```

# 四、数据模型

| 表 | 字段 | 说明 |
| --- | --- | --- |
| `trajectories` | project_id, steps jsonb, results jsonb, reward numeric, feedback jsonb | 每次执行轨迹与打分 |
| `preference_pairs` | state jsonb, chosen jsonb, rejected jsonb | 偏好对，供训练 |

# 五、评测

| 项 | 指标 | 目标 |
| --- | --- | --- |
| 端云 | 端侧意图 P95 | ≤ 300ms |
| 端云 | 断网已确认任务可用 | 100% |
| 端云 | 隐私输入上云率 | 0 |
| RL | reward 分布可统计 | 可追踪 |
| RL | preference 样本可产出 | 结构合法、可被训练消费 |

# 六、关键设计决策（ADR）

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| 端云切分 | 意图/安全在端，生成/规划在云 | 延迟、隐私、算力 |
| 端侧模型 | 量化小模型 + 本地 OpenAI 兼容端点 | 复用现有适配器 |
| reward 维度 | 成功/步数/成本/安全 | 对齐业务与安全目标 |
| 安全权重 | 越界强负分 | 零容错优先 |
| 训练 | 只产数据不做训练 | 骨架可插拔，成本可控 |

# 七、里程碑（顺序，不含时长）

| 阶段 | 出口条件 |
| --- | --- |
| M-0 契约 | 端云切分表、reward 维度、preference 结构冻结 |
| M-1 端侧适配 | EdgeLLM/EdgeVLM + EdgeRouter + 断网降级 |
| M-2 reward | 四维 reward 函数 + 轨迹落库 |
| M-3 preference | 偏好对生成 + JSONL 导出 |
| M-4 评测 | 端侧延迟/断网/隐私 + reward 分布达标 |
