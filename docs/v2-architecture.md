# 一、总体设计

v2 把编排循环从"固定 step 顺序"改为「**Planner → Executor → Observe**」：

```
START → intent
          ↓
      ┌────────────┐    plan(LLM 生成)
      │  planner   │──────────────────► executor
      └─────▲──────┘                     │ 动态选工具 + 调用
            │ observe 反馈                ▼
            │                     ┌─────────────┐
            └── continue/replan ◄─┤  observe    │
                                  └──────┬──────┘
                                         │ done/human
                                         ▼
                                        END
```

| 组件 | 职责 | 谁决策 |
| --- | --- | --- |
| planner | 目标 → 步骤列表 `[{step, tool, args, goal}]` | LLM |
| executor | 按当前 step 调用工具（校验入参） | 代码（执行）+ 模型（选工具） |
| observe | 判断 done / continue / replan / human | 代码规则 + 模型判断 |

# 二、核心设计

## 2.1 Planner 由 LLM 生成 plan

`planner` 输出结构化 JSON：`{"steps": [...], "done": bool}`。每步包含要调用的工具名与参数。

```
PLAN_SCHEMA = {
  "type": "object",
  "properties": {
    "steps": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "step": {"type": "string"},
          "tool": {"type": "string"},
          "args": {"type": "object"},
          "goal": {"type": "string"},
        },
        "required": ["step", "tool", "args", "goal"],
      },
    },
    "done": {"type": "boolean"},
  },
  "required": ["steps", "done"],
}
```

**合规校验**：planner 产出的 `tool` 必须在工具注册表内、`args` 必须通过对应工具 Schema 校验；不合法则 `replan`。

## 2.2 模型驱动的 Tool-Use

把工具元数据（name / description / schema）注入 prompt，模型选择工具；**执行与校验仍在代码**，关键字段不允许模型直接生成。

```
async def _planner(self, state):
    tools_desc = self.registry.describe()          # 工具清单
    plan = await self.llm.complete_json(
        "你是规划器，根据目标与可用工具生成执行步骤。",
        f"目标：{state.spec}\n可用工具：{tools_desc}",
        PLAN_SCHEMA,
    )
    state.plan = validate_plan(plan["steps"])      # 合规校验
    state.status = "PLAN"

async def _executor(self, state):
    step = state.plan[state.idx]
    tool = self.registry.get(step["tool"])         # 校验存在
    result = await tool.call(**step["args"])
    state.results.append({step["step"]: result})
    state.idx += 1
```

## 2.3 动态 Replan

工具失败或结果不满足 `goal` 时，不回退重试同一工具，而是带错误上下文回到 planner 重新生成剩余步骤。

```
async def _observe(self, state):
    if state.errors:
        state.replan_count += 1
        if state.replan_count > MAX_REPLAN:
            state.status = "HUMAN_HANDOFF"; return
        # 带错误上下文重新规划剩余步骤
        context = f"已执行：{state.done_steps}\n错误：{state.errors[-1]}"
        plan = await self.llm.complete_json("...", context, PLAN_SCHEMA)
        state.plan = state.done_steps + validate_plan(plan["steps"])
    elif state.idx >= len(state.plan):
        state.status = "DONE"
    else:
        state.status = "CONTINUE"
```

# 三、循环控制

| 状态 | 动作 |
| --- | --- |
| CONTINUE | 继续 executor 下一步 |
| REPLAN | 回到 planner，带错误上下文重生成剩余步骤 |
| HUMAN_HANDOFF | 超 replan 上限 / 写操作需人工 / 注入检测 |
| DONE | 完成 |

预算：`max_steps` + `token_budget` + `max_replan` 三层上限，超限转人工。

# 四、确定性护栏（不回退）

| 字段/动作 | 约束 |
| --- | --- |
| 监管/参数/金额 | 仍由规则库/纯函数产出，模型不可生成 |
| 材料归一化 | `resolve_material` 确定性兜底 |
| SVG | 白名单沙箱，生成后强制校验 |
| 机器下发 | `edge_safety_check` 端侧二次校验 + 幂等 |
| 写操作 | HITL 人工确认 |

**模型只负责"选哪条路、调哪个工具、传什么参数"，不负责"结果对不对"。**

# 五、数据模型变更

| 变更 | 说明 |
| --- | --- |
| `projects.plan` | 从字符串列表改为 JSON 步骤列表 `[{step, tool, args, goal}]` |
| `projects.replan_count` | 新增，记录重规划次数 |
| `tool_invocations` | 记录每次动态调用的 tool + args + result（已有） |

# 六、工具注册表扩展

给 `Tool` 增加元数据供模型选择：

```
@dataclass
class Tool:
    name: str
    description: str       # 给模型看的描述
    input_schema: dict     # 入参 JSON Schema
    ...
```

`ToolRegistry.describe()` 输出 `[{name, description, input_schema}]`，作为 planner prompt 的工具清单。

# 七、评测

| 项 | 方法 |
| --- | --- |
| plan 合规率 | 抽样验证 planner 输出的 tool/args 全部合法 |
| 工具选择正确率 | golden set 意图 → 期望工具序列，比对 |
| replan 收益 | 注入工具失败，统计 replan 收敛率 vs 人工介入率 |
| 安全 | 关键字段幻觉率/越界率保持 0 |

# 八、关键设计决策（ADR）

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| plan 来源 | LLM 生成 + 代码合规校验 | 覆盖长尾，同时守住安全 |
| 工具选择 | 模型选工具、代码执行校验 | 决策开放、执行确定 |
| 失败处理 | 动态 replan 而非重试 | 换路径比重复同一动作更鲁棒 |
| 确定性 | 关键字段仍禁模型生成 | 零容错场景不回退 |
| 预算 | max_steps + token + replan | 防死循环与成本失控 |

# 九、里程碑（顺序，不含时长）

| 阶段 | 出口条件 |
| --- | --- |
| M-0 契约 | PLAN_SCHEMA / 工具 describe / 校验规则冻结 |
| M-1 planner | LLM 生成 plan + 合规校验，替换硬编码 _plan |
| M-2 tool-use | 工具元数据注入 + 模型选工具 + executor 动态调用 |
| M-3 observe/replan | 结果观察 + 失败 replan + 预算控制 |
| M-4 评测 | 合规率/选择正确率/replan 收益达标 |
| M-5 灰度 | 影子模式比对 v1 与 v2 的收敛率与安全指标 |
