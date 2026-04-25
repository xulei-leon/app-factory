# M1: Workflow Skeleton — 用户故事

## US-M1-01: 项目脚手架初始化

**As** 开发者, **I want** 创建项目基础目录结构和依赖配置, **so that** 后续所有模块都有统一的包管理与入口点。

**Acceptance Criteria:**
- [ ] 项目根目录包含 `src/` 包，结构符合 `domain/` `cli/` `workflow/` `runtime/` `storage/` `tools/` 子包
- [ ] `pyproject.toml` 或等效配置文件存在，声明 Python 版本与核心依赖（langgraph, opencode-sdk 等）
- [ ] `pytest` 可执行，返回 0 个测试通过
- [ ] `src/` 下所有包有 `__init__.py`

---

## US-M1-02: 状态领域模型定义

**As** 开发者, **I want** 定义项目状态的数据模型与枚举, **so that** 所有模块对状态结构有一致的理解和类型约束。

**Acceptance Criteria:**
- [ ] `PhaseName` 枚举包含六个阶段：`market_analysis`, `project_approval`, `product_spec`, `development`, `testing`, `release_approval`
- [ ] `WorkflowStatus` 枚举至少包含：`idle`, `running`, `paused`, `completed`, `failed`
- [ ] `PhaseStatus` 枚举至少包含：`pending`, `running`, `completed`, `failed`, `approved`, `rejected`
- [ ] `ProjectInfo` 数据类包含 `id`, `name`, `idea`, `created_at` 字段
- [ ] `WorkflowState` 数据类包含 `current_phase`, `status`, `retry_counts` 字段
- [ ] `State` 数据类组合 `ProjectInfo`, `WorkflowState`, `phases`, `artifacts`, `logs`
- [ ] 所有数据类支持从 JSON 反序列化与到 JSON 序列化

---

## US-M1-03: 状态持久化存储

**As** 系统, **I want** 将工作流状态落盘到 JSON 文件并在崩溃后恢复, **so that** 任意中断后不丢失上下文。

**Acceptance Criteria:**
- [ ] `StateStore` 能创建 `state.json` 并写入完整初始状态
- [ ] `StateStore` 能读取已有 `state.json` 并反序列化为 `State` 对象
- [ ] 写入操作使用原子策略（先写临时文件再 rename），崩溃时不会产生损坏文件
- [ ] `ArtifactStore` 能在 `artifacts/` 目录下创建、读取、覆盖指定 artifact JSON 文件
- [ ] `LogStore` 能在 `logs/workflow.log` 中追加日志行，每行包含时间戳、级别与事件
- [ ] 所有存储操作限定在项目工作目录内，不允许路径穿越

---

## US-M1-04: CLI 初始化项目

**As** 用户, **I want** 通过一条命令 `opencode init "idea"` 创建项目执行上下文, **so that** 我可以开始自动开发流程。

**Acceptance Criteria:**
- [ ] 执行 `opencode init "build a todo app"` 后，工作目录下生成 `state.json`
- [ ] `state.json` 包含正确的 `project.idea` 字段
- [ ] 同时创建 `artifacts/` 和 `logs/` 目录
- [ ] `workflow.current_phase` 初始值为 `market_analysis`
- [ ] `workflow.status` 初始值为 `idle`
- [ ] 重复执行 `init` 在同一目录时，给出明确错误提示而非覆盖

---

## US-M1-05: CLI 查看状态

**As** 用户, **I want** 通过 `opencode status` 查看当前项目执行状态, **so that** 我了解流程进展和下一步动作。

**Acceptance Criteria:**
- [ ] 在已有 `state.json` 的目录执行 `status`，输出当前 `current_phase` 与 `workflow.status`
- [ ] 输出包含每个 phase 的 `status` 摘要
- [ ] 输出包含最近 N 条日志
- [ ] 若有待审批项（project_approval 或 release_approval 处于 paused），明确提示
- [ ] 在没有 `state.json` 的目录执行 `status`，给出明确错误提示

---

## US-M1-06: LangGraph 工作流图骨架

**As** 开发者, **I want** 用 LangGraph 定义六阶段状态机图, **so that** 工作流可按阶段顺序自动推进并在指定节点暂停。

**Acceptance Criteria:**
- [ ] 图包含六个节点，对应六个 `PhaseName`
- [ ] 图包含两条 interrupt 边：`project_approval` 和 `release_approval`
- [ ] 图的默认路径为顺序：`market_analysis → project_approval → product_spec → development → testing → release_approval → done`
- [ ] 图能从任意 `current_phase` 开始执行后续节点（用于 resume 场景）
- [ ] 节点在 M1 阶段可使用 mock 实现（不做真实 agent 调用）

---

## US-M1-07: CLI 运行工作流

**As** 用户, **I want** 通过 `opencode run` 启动工作流执行, **so that** 系统开始自动推进各阶段。

**Acceptance Criteria:**
- [ ] 执行 `run` 后，工作流从 `current_phase` 开始执行
- [ ] 若无现有 `state.json`，给出错误提示，要求先 `init`
- [ ] 执行到 `project_approval` 节点时，流程暂停，CLI 提示用户进行审批
- [ ] 执行完成后，`state.json` 中 `workflow.status` 更新为 `completed`
- [ ] M1 阶段各节点使用 mock，但仍正常更新 phase status 和 artifact 路径

---

## US-M1-08: CLI 恢复中断流程

**As** 用户, **I want** 通过 `opencode resume` 从中断点恢复执行, **so that** 审批或中断后的流程可以继续。

**Acceptance Criteria:**
- [ ] 在 `project_approval` 处于 `paused` 状态时执行 `resume`，流程从 `product_spec` 继续执行
- [ ] 在非中断状态下执行 `resume`，给出明确提示
- [ ] `resume` 正确读取 `state.json` 中保存的 `current_phase` 与各 phase 状态
- [ ] 恢复执行后，`state.json` 的 `workflow.status` 更新为 `running`