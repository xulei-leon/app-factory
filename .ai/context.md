# Project Context — AutoDev Framework

## 项目定位

面向小团队的轻量级软件产品自动开发框架。核心价值：将 idea → MVP 的路径标准化、结构化、可恢复化，关键决策保留给人工。不是全自动黑盒，是可审计、可暂停、可恢复、可人工干预的开发流水线。

## 技术栈

| 层 | 技术 | 职责 |
|---|---|---|
| CLI | Python CLI | 命令解析、状态展示、审批与人工干预 |
| 工作流编排 | LangGraph | 状态机管理、阶段切换、interrupt 与恢复 |
| Agent 执行 | OpenCode Runtime | 多模型路由、工具调度、任务执行 |
| 工具适配 | 自定义 adapters | file / shell / git / test 操作封装 |
| 持久化 | 文件系统 (JSON) | state.json + artifacts/ + logs/ |

- 不依赖数据库、不依赖 Web UI，文件系统即唯一存储。
- 状态文件采用原子写入，崩溃后可恢复。

## 架构设计

### 分层

```
CLI Layer
  → Workflow Orchestrator (LangGraph)
    → Agent Runtime (OpenCode)
      → Tool Adapters (file / shell / git / test)
        → Workspace + State Files
```

### 运行边界

- CLI 不负责业务决策，只做输入输出和命令分发。
- LangGraph 不直接操作底层工具，统一通过 runtime adapter 调用。
- Agent 不直接维护全局状态，只通过标准输入输出协议读写阶段结果。

### 模块结构

```
src/
  cli/commands.py
  workflow/graph.py
  workflow/phases/{market_analysis,product_spec,development,testing,release}.py
  runtime/opencode_adapter.py
  runtime/model_router.py
  storage/{state_store,artifact_store,log_store}.py
  domain/{schemas,enums}.py
  tools/{file_tools,shell_tools,git_tools}.py
```

### 执行序列

CLI 解析命令 → 加载 state → Workflow 按 current_phase 选择节点 → 节点构造 agent 输入 → Runtime 执行模型与工具调用 → 节点校验输出 → 写入 artifact 与 state → Workflow 决定下一跳 / interrupt / 结束。

## 业务逻辑 — 工作流状态机

### 六阶段流水线

1. `market_analysis` — 市场分析，输出竞品/机会/风险评分
2. `project_approval` — **interrupt**，人工决定是否立项
3. `product_spec` — 生成结构化产品规格
4. `development` — 代码生成与项目初始化
5. `testing` — 自动生成/补全测试并执行，失败回流到 development
6. `release_approval` — **interrupt**，人工决定是否发布

```
idea → market_analysis → project_approval (interrupt)
  → product_spec → development → testing
  → release_approval (interrupt) → done
```

### 回流规则

- 市场分析失败 → 重试当前阶段
- 开发失败 → 回退到 product_spec 或重跑 development
- 测试失败 → 回流到 development，达最大修复次数则人工介入
- 发布拒绝 → 终止或回退到 development/testing

### 暂停条件

- 命中人工审批节点
- Agent 输出低置信度或标记需确认
- 工具执行失败且不可自动恢复
- 用户主动暂停

## 状态管理

- **唯一真相源**: `state.json`
- **artifacts**: 每阶段输出独立 JSON 文件，保存在 `artifacts/` 目录
- **日志**: `logs/workflow.log`
- JSON 优先；Markdown 可作为人类可读副本，但不是唯一真相源

### State 核心字段

```json
{
  "project": { "id", "name", "idea", "created_at" },
  "workflow": { "current_phase", "status", "last_updated_at", "retry_counts" },
  "phases": { "<phase>": { "status", "artifact", "approved_by?", "approved_at?" } },
  "artifacts": [{ "name", "path", "version" }],
  "logs": [{ "timestamp", "level", "event" }]
}
```

### State 规则

- 阶段开始前必须更新 `current_phase`
- 阶段完成后必须写入 artifact 路径或失败原因
- 人工审批必须记录操作人、时间、结果
- 自动修复循环必须累加 `retry_count`，防止无限循环

## Agent 角色

| Agent | 职责 |
|---|---|
| planner | 拆解任务、选择阶段策略、生成执行计划 |
| analyst | 市场分析、竞品调研、需求初筛 |
| spec_writer | 生成产品规格、功能拆解、技术建议 |
| developer | 初始化项目、编写代码、修复实现缺陷 |
| tester | 生成测试、执行验证、输出质量报告 |
| reviewer | 高风险阶段质量审查意见 |

## 模型路由策略

- analysis 任务 → 长上下文、强推理模型
- coding 任务 → 代码生成和编辑能力强的模型
- verification 任务 → 成本可控、结构化输出稳定的模型
- 批量/低优先级 → 本地模型或低成本模型

## CLI 命令

```bash
opencode init "idea"          # 创建状态文件与基础目录
opencode run                  # 从当前阶段开始执行
opencode resume               # 从中断点恢复
opencode status               # 查看当前阶段、状态、日志、待审批项
opencode approve project      # 批准立项
opencode reject project       # 拒绝立项
opencode approve release      # 批准发布
opencode reject release       # 拒绝发布
opencode retry <phase>        # 重试指定阶段
opencode override <phase> <artifact_path>  # 人工覆盖阶段结果
```

## 安全约束

- Shell 与文件工具调用必须限定在项目工作区内
- 默认不执行高风险破坏性命令，需用户显式授权
- 人工审批节点不得被默认跳过
- 发布前必须输出风险摘要

## 里程碑

| Milestone | 内容 |
|---|---|
| M1 | 定义 state schema → CLI init/run/status → LangGraph 基础节点 |
| M2 | 接入 OpenCode runtime → market_analysis 与 product_spec → artifact 规范 |
| M3 | development 与 testing 节点 → 失败回流机制 → 基础日志与校验 |
| M4 | release_approval → 风险摘要与人工决策 → MVP 文档与示例验证 |