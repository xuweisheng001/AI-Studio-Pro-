# 一、总体设计

v4 在 v3 之上新增三个横向能力，不改编排与安全：

```
┌──────────────────────────────────────────────┐
│  v3 编排 + 端云 + RL                          │
└───────────────┬──────────────────────────────┘
     ┌──────────┼──────────────┐
     ▼          ▼              ▼
┌─────────┐ ┌─────────┐ ┌──────────────┐
│Langfuse │ │ASR/i18n │ │Bench/幻觉率  │
│可观测   │ │语音多语言│ │基准与度量    │
└─────────┘ └─────────┘ └──────────────┘
```

# 二、Langfuse 接入

## 2.1 埋点层

在 `OpenAICompatLLMClient` / `OpenAICompatVLMClient` 的调用点加 `LangfuseAdapter`（未配置时 no-op，保证离线/mock 不受影响）：

```
async def complete(self, system, user):
    trace = self.langfuse.start_span(name="llm.complete", version=self.prompt_version)
    resp = await self._client.post(...)
    trace.log(tokens=resp.usage, cost=..., latency=...)
    trace.end()
```

| 埋点 | 内容 |
| --- | --- |
| prompt 版本 | 每个 prompt 模板带 version，写入 trace |
| token | 从响应 `usage` 取真实值 |
| 成本 | 按模型单价 × token 计算 |
| 质量 | 评测脚本把 golden score 写回 Langfuse score |
| trace_id | 与现有 `trace_id` 打通 |

## 2.2 适配器

`LangfuseAdapter` 抽象：`start_span / log / score / end`；`LangfuseLive` 用 SDK，`LangfuseNoop` 用于未配置。

# 三、语音输入 + 多语言 i18n

## 3.1 ASR 适配器

```
class ASRClient(ABC):
    async def transcribe(self, audio: str) -> str: ...

class MockASRClient(ASRClient):   # 文本直通（测试/离线）
class QwenASRClient(ASRClient):   # 通义语音识别
```

流程：语音 → `transcribe` → 文本 → 复用 v2 意图（零改动编排）。

## 3.2 i18n

| 项 | 方案 |
| --- | --- |
| prompt 模板 | 按 locale 分文件/字典，`state.locale` 传递 |
| 话术 | 关键节点消息按语种返回 |
| 语种 | en / de / fr / es / ja |

# 四、AgentBench 类基准 + 幻觉率量化

## 4.1 基准任务

| 任务 | 度量 |
| --- | --- |
| 意图识别 | 正确率 |
| 工具选择 | 选择正确率 |
| 规划 | plan 合规率 + 步数 |
| 端到端 | 成功率 / 平均步数 / 成本 |

## 4.2 幻觉率

关键字段（材料/参数）对比 golden 值；确定性兜底保证 0，同时量化"模型建议值 vs 确定性值"的偏离。

```
def hallucination_rate(results) -> float:
    errors = [r for r in results if r["model_value"] != r["golden"]]
    return len(errors) / len(results)
```

# 五、数据模型

| 表 | 字段 | 说明 |
| --- | --- | --- |
| `llm_traces` | trace_id, prompt_version, model, tokens, cost, latency, score | LLM 调用记录（Langfuse 侧为主，本地冗余） |
| `i18n_messages` | locale, key, text | 多语言话术 |

# 六、关键设计决策（ADR）

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| Langfuse | 适配器 + no-op 默认 | 不破坏离线/mock，配置即用 |
| ASR | 抽象 + mock/qwen | 复用意图链路，零侵入 |
| i18n | 字典 + locale 传递 | 轻量，够用 |
| 幻觉率 | 确定性兜底 + 偏离度量 | 安全不回退，同时可量化 |

# 七、里程碑（顺序，不含时长）

| 阶段 | 出口条件 |
| --- | --- |
| M-0 契约 | Langfuse 埋点字段、ASR 接口、i18n 结构、基准任务冻结 |
| M-1 Langfuse | 埋点 + no-op 适配器 + 真实接入 |
| M-2 ASR/i18n | ASR 适配器 + 5 语种模板 |
| M-3 基准 | 基准脚本 + 幻觉率度量 |
| M-4 评测 | Langfuse 可追溯、ASR 准确率、幻觉率 0 |
