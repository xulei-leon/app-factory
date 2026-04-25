# 开发计划 — AutoDev Framework

## 项目概述

AutoDev Framework 是一个面向小团队的轻量级软件产品自动开发框架，通过 LangGraph 管理有状态工作流、OpenCode 执行多模型与工具调用，以 CLI + JSON 为唯一交互面，将产品想法推进为可运行的 MVP。

## 里程碑总览

| 里程碑 | 名称 | 目标 | 核心交付物 |
|--------|------|------|-----------|
| M1 | Workflow Skeleton | 建立状态机骨架与 CLI 基础 | domain schemas、storage 层、CLI init/run/status/resume、LangGraph 图骨架 |
| M2 | Agent Integration | 接入 Agent 执行与首批业务阶段 | OpenCode adapter、model router、market_analysis、project_approval、product_spec 节点 |
| M3 | Dev & Test Loop | 完成开发测试闭环与失败回流 | development 节点、testing 节点、dev↔test 回流、retry 机制、日志与校验 |
| M4 | Release Gate | 完成发布审批与端到端验证 | release_approval 节点、风险摘要、approve/reject/override 命令、端到端演示验证 |

## 依赖关系

```
M1 (骨架)
  └→ M2 (Agent + 前三阶段)
       └→ M3 (开发测试闭环)
            └→ M4 (发布门控 + 验证)
```

里程碑严格按顺序推进，每个里程碑的交付物是下一个里程碑的前提。

## 用户故事索引

| 里程碑 | 用户故事文件 | 故事数 |
|--------|-------------|--------|
| M1 | [docs/user-stories/m1-workflow-skeleton.md](../user-stories/m1-workflow-skeleton.md) | 8 |
| M2 | [docs/user-stories/m2-agent-integration.md](../user-stories/m2-agent-integration.md) | 6 |
| M3 | [docs/user-stories/m3-dev-test-loop.md](../user-stories/m3-dev-test-loop.md) | 6 |
| M4 | [docs/user-stories/m4-release-gate.md](../user-stories/m4-release-gate.md) | 5 |

---

## M1: Workflow Skeleton — 详细交付物

**模块清单：**

- `src/domain/schemas.py` — State / Phase / Artifact 类型定义
- `src/domain/enums.py` — PhaseName / WorkflowStatus / PhaseStatus 枚举
- `src/storage/state_store.py` — state.json 原子读写
- `src/storage/artifact_store.py` — artifacts/ 目录管理
- `src/storage/log_store.py` — logs/workflow.log 追加写入
- `src/cli/commands.py` — init / run / status / resume 四条命令
- `src/workflow/graph.py` — LangGraph 图定义，六个节点 + 两条 interrupt 边
- `src/workflow/phases/` — 各 phase 模块接口（M1 只占位，不实现业务逻辑）

**验收标准：**

- 运行 `opencode init "idea"` 能创建 state.json 与目录结构
- 运行 `opencode status` 能读取并展示当前状态
- LangGraph 图能按阶段顺序推进节点（业务逻辑可暂用 pass mock）
- 所有 storage 操作使用原子写入
- 所有模块有对应单元测试

---

## M2: Agent Integration — 详细交付物

**模块清单：**

- `src/runtime/opencode_adapter.py` — OpenCode 调用封装
- `src/runtime/model_router.py` — 按任务类型路由模型的策略
- `src/workflow/phases/market_analysis.py` — analyst agent 调用与 artifact 生成
- `src/workflow/phases/product_spec.py` — spec_writer agent 调用与 artifact 生成
- project_approval 节点的 interrupt 与恢复逻辑
- 各阶段 artifact schema 定义与校验

**验收标准：**

- 从 CLI 执行 run，能自动走完 market_analysis → project_approval(interrupt) → product_spec
- project_approval 节点暂停执行，等待用户 approve/reject
- 每个 phase 输出符合 schema 的独立 artifact JSON 文件
- market_analysis 产出：目标用户画像、竞品列表、差异化机会、风险、机会评分
- product_spec 产出：产品目标、用户场景、MVP 功能列表、非目标、技术栈建议、约束与风险

---

## M3: Dev & Test Loop — 详细交付物

**模块清单：**

- `src/workflow/phases/development.py` — developer agent 调用与项目初始化
- `src/workflow/phases/testing.py` — tester agent 调用与测试执行
- testing → development 回流机制
- retry 机制与最大修复次数限制
- CLI `retry` 命令
- 基础日志与输出校验

**验收标准：**

- development 节点能根据 product_spec 生成项目代码与配置
- testing 节点能生成并执行测试、输出测试报告
- 测试失败时自动回流到 development，且累加 retry_count
- 达到最大修复次数（默认 3）后进入人工决策状态
- 用户可通过 `opencode retry <phase>` 手动重试
- 日志记录每次阶段开始、结束、失败、回流

---

## M4: Release Gate — 详细交付物

**模块清单：**

- `src/workflow/phases/release.py` — release_approval 节点与风险摘要生成
- CLI `approve` / `reject` / `override` 命令增强
- 端到端示例项目验证脚本
- MVP 文档（README 更新）

**验收标准：**

- 所有六个阶段能端到端顺序执行
- release_approval 节点暂停执行，提示风险摘要并等待审批
- 用户可通过 approve 继续或 reject 终止/回退
- 用户可通过 override 替换任意阶段 artifact
- 示例项目（如 todo app）能完整走通从 init 到 release_approval

---

## 技术约束

- **语言**: Python 3.11+
- **工作流引擎**: LangGraph
- **Agent 执行**: OpenCode Runtime
- **存储**: 文件系统（JSON），不依赖数据库
- **CLI**: 命令行界面，不依赖 Web UI
- **写入策略**: 原子写入（先写临时文件再 rename）
- **测试框架**: pytest