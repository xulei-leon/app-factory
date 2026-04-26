# AutoDev Framework

面向小团队的轻量级软件产品自动开发框架。通过 LangGraph 管理有状态工作流，以 CLI + JSON 为唯一交互面，将产品想法推进为可运行的 MVP。

## 快速开始

```bash
# 安装依赖
pip install -e ".[dev]"

# 初始化项目
python3 -m src.cli.commands init "build a todo app"

# 查看状态
python3 -m src.cli.commands status

# 运行工作流
python3 -m src.cli.commands run

# 恢复中断流程
python3 -m src.cli.commands resume

# 审批/拒绝
python3 -m src.cli.commands approve project
python3 -m src.cli.commands reject project

# 重试阶段
python3 -m src.cli.commands retry market_analysis

# 覆盖阶段结果
python3 -m src.cli.commands override product_spec artifacts/product_spec.json
```

## 运行测试

```bash
python3 -m pytest tests/ -v
```

## 项目结构

```
src/
  domain/          # 数据模型与枚举
    enums.py       # PhaseName, WorkflowStatus, PhaseStatus
    schemas.py     # State, ProjectInfo, WorkflowState, PhaseInfo
    errors.py      # 共享异常
  cli/
    commands.py    # CLI 命令入口 (init, run, status, resume, approve, reject, retry, override)
  workflow/
    graph.py       # LangGraph 六阶段状态机定义
    phases/        # 各阶段节点实现（M1 使用 mock）
  storage/
    state_store.py  # state.json 原子读写
    artifact_store.py  # artifacts/ 目录管理
    log_store.py   # logs/workflow.log 追加写入
  runtime/         # Agent 运行时适配器（M2+ 实现）
  tools/            # 工具适配器（M2+ 实现）

tests/
  domain/          # 领域模型测试
  cli/             # CLI 命令测试
  storage/         # 存储层测试
  workflow/         # 工作流图测试
  test_scaffold.py # 项目脚手架验证
```

## 六阶段流水线

```
idea → market_analysis → project_approval (interrupt)
  → product_spec → development → testing
  → release_approval (interrupt) → done
```

| 阶段 | 说明 | 状态 |
|------|------|------|
| market_analysis | 市场分析 | ✅ Agent |
| project_approval | 立项审批（人工中断点）| ✅ Interrupt |
| product_spec | 产品规格生成 | ✅ Agent |
| development | 代码开发 | ✅ Agent |
| testing | 自动测试 | ✅ Agent + Loopback |
| release_approval | 发布审批（人工中断点）| ✅ Interrupt |
| product_spec | 产品规格生成 | Mock |
| development | 代码开发 | Mock |
| testing | 自动测试 | Mock |
| release_approval | 发布审批（人工中断点）| Mock |

## 里程碑进度

| 里程碑 | 名称 | 状态 |
|--------|------|------|
| M1 | Workflow Skeleton | ✅ Done |
| M2 | Agent Integration | ✅ Done |
| M3 | Dev & Test Loop | ✅ Done |
| M4 | Release Gate | ✅ Done (206 tests) |

## 技术栈

- **语言**: Python 3.11+
- **工作流引擎**: LangGraph
- **存储**: 文件系统 (JSON)，原子写入
- **CLI**: argparse
- **测试**: pytest

## 详细文档

- [项目规格](docs/specs/spec.md)
- [开发计划](docs/plan/development-plan.md)
- [用户故事](docs/user-stories/)
- [AI 上下文](.ai/context.md)
- [开发规范](.ai/rules.md)
- [故事追踪](.ai/story-tracking.md)