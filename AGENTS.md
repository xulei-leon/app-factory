# AGENTS.md

## Project

AutoDev Framework — 面向小团队的轻量级软件产品自动开发框架。当前已完成 M1 (Workflow Skeleton)。

## Commands

- `python3 -m pytest tests/ -v` — Run all tests
- `python3 -m pytest tests/<path>` — Run specific test file
- `python3 -m src.cli.commands init "idea"` — Initialize project
- `python3 -m src.cli.commands status` — View project status
- `python3 -m src.cli.commands run` — Run workflow
- `python3 -m src.cli.commands resume` — Resume interrupted workflow
- `python3 -m src.cli.commands approve project` — Approve project
- `python3 -m src.cli.commands reject project` — Reject project
- `pip install -e ".[dev]"` — Install project in editable mode

## Conventions

- Default branch: `main`
- 提交信息格式: `<type>: <short description>` (feat / fix / refactor / test / docs / chore)
- 每个 milestone 完成后打 tag: `m1`, `m2`, `m3`, `m4`

## Code Style

- 类型注解标注所有函数签名和公开属性
- 公开函数 docstring 遵循 Google Style，包含 `Args` 和 `Returns`
- 私有函数（`_` 前缀）简短一行 docstring
- 不写废话式 docstring

## Testing

- 测试框架: pytest
- 测试目录 `tests/` 镜像 `src/` 的包结构
- 测试命名: `test_<function>_<scenario>_<expected_result>`
- Mock 外部依赖而非调用真实实现
- 每个 phase 模块和 storage 模块必须有测试

## Architecture

```
CLI Layer
  → Workflow Orchestrator (LangGraph)
    → Agent Runtime (M2+: OpenCode)
      → Tool Adapters (M2+: file/shell/git/test)
        → Workspace + State Files
```

- CLI 不负责业务决策，只做输入输出和命令分发
- LangGraph 不直接操作底层工具，统一通过 runtime adapter 调用
- Agent 不直接维护全局状态，只通过标准输入输出协议读写阶段结果

## Key Files

| File | Purpose |
|------|---------|
| `src/domain/enums.py` | PhaseName, WorkflowStatus, PhaseStatus 枚举 |
| `src/domain/schemas.py` | State, ProjectInfo, WorkflowState 等数据类 |
| `src/domain/errors.py` | 共享异常 (PathTraversalError, StateNotFoundError) |
| `src/storage/state_store.py` | state.json 原子读写 |
| `src/storage/artifact_store.py` | artifacts/ 目录管理 |
| `src/storage/log_store.py` | logs/workflow.log 追加写入 |
| `src/cli/commands.py` | CLI 命令入口 |
| `src/workflow/graph.py` | LangGraph 六阶段状态机 |
| `src/workflow/phases/` | 各阶段节点（M1 使用 mock） |

## Current Status

- **M1 Workflow Skeleton**: ✅ Complete
- **M2 Agent Integration**: ✅ Complete
- **M3 Dev & Test Loop**: ✅ Complete
- **M4 Release Gate**: ✅ Complete (206 tests)
- Story tracking: `.ai/story-tracking.md`

## Safety

- Shell/文件操作限定在项目工作区内，禁止路径穿越
- 人工审批节点不得被默认跳过
- 状态文件更新使用原子写入（先写临时文件再 rename）
- 不在日志或 artifact 中记录敏感凭证