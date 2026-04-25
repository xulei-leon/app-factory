# Project Specification

## 1. Document Information

### 1.1 Project Name

AutoDev Framework

### 1.2 Version

Draft v1.0

### 1.3 Document Purpose

本文档定义 AutoDev Framework 的产品目标、功能范围、系统架构、核心流程、状态模型、技术方案与验收标准，用于指导后续设计、开发与迭代。

### 1.4 Intended Audience

- 产品负责人
- 架构师与开发工程师
- AI Agent 流程设计者
- 后续维护者与贡献者

## 2. Product Vision

AutoDev Framework 是一个面向小团队的轻量级软件产品自动开发框架。它通过 LangGraph 管理有状态工作流，通过 OpenCode 执行多模型与工具调用，并以 CLI + JSON 作为唯一交互面，帮助团队把一个产品想法推进为可运行的 MVP。

系统不是一个“全自动黑盒代码生成器”，而是一个可审计、可暂停、可恢复、可人工干预的开发流水线。它的目标不是替代所有工程判断，而是把高重复、高流程化的工作自动化，把关键决策保留给人。

## 3. Background And Problem Statement

小团队在从 idea 到 MVP 的过程中，通常会经历以下问题：

- 信息分散在聊天记录、文档、脚本和代码库中，缺少统一状态。
- 市场分析、需求整理、脚手架搭建、测试补全等重复工作耗时高。
- 纯自动化方案难以在关键节点进行人工把关，容易产生错误累积。
- 重型平台往往依赖数据库、Web UI、权限体系与复杂部署，搭建成本过高。

因此，本项目需要一个默认极简、流程清晰、可裁剪且支持人工决策点的自动开发框架。

## 4. Product Goals

### 4.1 Primary Goals

- 将产品开发流程标准化为一条可恢复的状态机流水线。
- 从单条 idea 输入开始，自动推进至规格、开发、测试和发布准备。
- 在立项和发布等关键节点强制引入人工审批。
- 使用最少基础设施完成 MVP，不依赖数据库和 Web UI。

### 4.2 Success Definition

- 能在单机 CLI 环境中完成完整流程执行。
- 所有阶段输出都能落盘为可审计工件。
- 流程可在任意中断后恢复，不丢失上下文。
- 用户可以跳过阶段、重试阶段或人工覆盖结果。

## 5. Non-Goals

以下内容不在 MVP 范围内：

- 企业级多租户权限系统
- Web 控制台或复杂可视化界面
- 强一致性数据库与分布式任务调度
- 面向大型组织的审批流引擎
- 完整 CI/CD 平台替代方案

## 6. Target Users

### 6.1 Core Users

- 独立开发者：希望快速完成从需求到原型的交付。
- 1 到 5 人产品团队：需要标准化研发流程，但不想维护复杂平台。
- AI 工程实验团队：需要验证 agentic software development workflow。

### 6.2 User Expectations

- 快速初始化项目流程。
- 明确看到当前阶段、已生成工件和下一步动作。
- 在关键阶段可以人工确认、修改或阻止继续执行。
- 执行失败时能够恢复，而不是从头开始。

## 7. Product Scope

### 7.1 In Scope

- 基于 CLI 的任务初始化、执行、审批和状态查询。
- 基于 LangGraph 的阶段编排与状态推进。
- 基于 OpenCode 的 agent 执行、模型路由与工具调用。
- 基于 JSON 的状态持久化、工件记录和日志审计。
- 面向 MVP 的市场分析、规格生成、代码生成、测试与发布检查。

### 7.2 Out Of Scope For MVP

- 浏览器端仪表盘
- 云端共享状态中心
- 多项目并发调度中心
- 企业安全审计与合规报表

## 8. Design Principles

### 8.1 Lightweight First

- 默认单机运行。
- 默认文件系统持久化。
- 默认 CLI 交互。

### 8.2 State As Source Of Truth

- 统一使用 state.json 表达流程状态。
- 所有阶段输出必须有结构化落盘结果。

### 8.3 Human In The Loop

- 自动化只负责推进，不替代关键决策。
- 每个高风险阶段都应支持显式中断与人工确认。

### 8.4 Progressive Automation

- 默认完整流程自动执行。
- 允许用户按需跳过、重试、回滚或人工修正阶段结果。

### 8.5 Auditability

- 每一步输入、输出、工具调用摘要和决策都应记录。

## 9. Core User Journey

用户从 CLI 输入一个产品想法，系统自动进行市场分析，生成项目评估结果，并在立项前暂停等待人工决定。审批通过后，系统生成产品规格与技术方案，随后进入开发与测试阶段。若测试失败，系统根据失败信息返回开发阶段进行修复。所有质量门槛通过后，系统进入发布审批点，由用户确认是否发布或结束流程。

## 10. Functional Requirements

### 10.1 FR-01 Project Initialization

系统应支持通过 CLI 创建一个新项目执行上下文，至少包含项目名、原始想法、创建时间和当前阶段。

### 10.2 FR-02 Workflow Execution

系统应支持启动、暂停、恢复、重试和终止工作流执行。

### 10.3 FR-03 Market Analysis

系统应基于用户输入生成市场分析结果，至少包括：

- 目标用户画像
- 典型竞品列表
- 差异化机会
- 主要风险
- 一个可解释的机会评分

### 10.4 FR-04 Project Approval

系统应在立项节点中断执行，并要求用户通过 CLI 明确批准或拒绝。

### 10.5 FR-05 Product Specification

系统应生成结构化产品规格，至少包括：

- 产品目标
- 用户场景
- MVP 功能列表
- 非目标
- 技术栈建议
- 约束与风险

### 10.6 FR-06 Development

系统应能够将规格转化为开发任务，并调用 agent 完成：

- 项目结构初始化
- 代码与配置生成
- 文档与脚本补全
- Git 工作区内文件修改

### 10.7 FR-07 Testing

系统应自动生成或补全测试，并执行测试命令，记录失败原因、修复尝试与结果。

### 10.8 FR-08 Release Gate

系统应在发布前检查测试通过率、关键工件完整性和待处理风险，并在最终发布前进入人工审批。

### 10.9 FR-09 Artifact Persistence

系统应将每个阶段的输出保存为独立 artifact，并在 state.json 中建立索引。

### 10.10 FR-10 Manual Override

用户应能够手动编辑状态文件或通过 CLI 指令覆盖阶段结果，并重新驱动后续阶段执行。

## 11. Workflow Definition

### 11.1 Phase Model

MVP 定义六个标准阶段：

1. market_analysis
2. project_approval
3. product_spec
4. development
5. testing
6. release_approval

### 11.2 Default Workflow

```text
idea input
  -> market_analysis
  -> project_approval (interrupt)
  -> product_spec
  -> development
  -> testing
  -> release_approval (interrupt)
  -> done
```

### 11.3 Retry And Loop Rules

- 市场分析失败：允许重试当前阶段。
- 规格生成失败：允许重试或人工覆盖 artifact。
- 开发失败：允许回退到 product_spec 或重跑 development。
- 测试失败：默认回流到 development，直到达到最大修复次数或人工介入。
- 发布拒绝：流程终止或回退到 development/testing，取决于拒绝原因。

### 11.4 Pause Conditions

- 命中人工审批节点。
- Agent 输出低置信度或显式标记需要确认。
- 工具执行失败且不可自动恢复。
- 用户主动暂停。

## 12. System Architecture

### 12.1 Logical Architecture

```text
CLI Layer
  -> Workflow Orchestrator (LangGraph)
  -> Agent Runtime (OpenCode)
  -> Tool Adapters (file / shell / git / test)
  -> Workspace + State Files
```

### 12.2 Layer Responsibilities

| Layer | Responsibility |
| --- | --- |
| CLI | 接收命令、展示状态、执行审批与人工干预 |
| LangGraph | 管理状态机、阶段切换、interrupt 与恢复 |
| OpenCode Runtime | 负责任务执行、模型选择、工具调度 |
| Tool Adapters | 封装文件、Shell、Git、测试等具体能力 |
| Storage | 保存 state、artifacts、logs 和执行快照 |

### 12.3 Recommended Runtime Boundaries

- CLI 不负责业务决策，只负责输入输出和命令分发。
- LangGraph 不直接操作底层工具，统一通过 runtime adapter 调用。
- Agent 不直接维护全局状态，只通过标准输入输出协议读写阶段结果。

## 13. State Management

### 13.1 State Design Objectives

- 简单可读
- 崩溃后可恢复
- 支持人工编辑
- 支持向后兼容扩展

### 13.2 Suggested State Schema

```json
{
  "project": {
    "id": "proj_001",
    "name": "AutoDev Demo",
    "idea": "Build an AI-first todo app",
    "created_at": "2026-04-26T10:00:00Z"
  },
  "workflow": {
    "current_phase": "testing",
    "status": "running",
    "last_updated_at": "2026-04-26T11:15:00Z",
    "retry_counts": {
      "development": 1,
      "testing": 2
    }
  },
  "phases": {
    "market_analysis": {
      "status": "completed",
      "artifact": "artifacts/market_analysis.json"
    },
    "project_approval": {
      "status": "approved",
      "approved_by": "user",
      "approved_at": "2026-04-26T10:15:00Z"
    },
    "product_spec": {
      "status": "completed",
      "artifact": "artifacts/product_spec.json"
    },
    "development": {
      "status": "completed",
      "artifact": "artifacts/development_report.json"
    },
    "testing": {
      "status": "running",
      "artifact": "artifacts/test_report.json"
    },
    "release_approval": {
      "status": "pending"
    }
  },
  "artifacts": [
    {
      "name": "market_analysis",
      "path": "artifacts/market_analysis.json",
      "version": 1
    }
  ],
  "logs": [
    {
      "timestamp": "2026-04-26T10:01:00Z",
      "level": "info",
      "event": "workflow_started"
    }
  ]
}
```

### 13.3 State Rules

- 任何阶段开始前必须先更新 current_phase。
- 任何阶段完成后必须写入 artifact 路径或失败原因。
- 任何人工审批行为必须记录操作人、时间和结果。
- 任何自动修复循环必须累加 retry_count，避免无限循环。

## 14. Artifact Design

建议所有阶段工件采用独立文件保存，避免将全部内容塞入单个状态文件。

推荐目录结构：

```text
project-root/
  state.json
  artifacts/
    market_analysis.json
    product_spec.json
    development_report.json
    test_report.json
    release_checklist.json
  logs/
    workflow.log
```

工件设计原则：

- JSON 优先，便于 agent 和程序读取。
- Markdown 可作为人类可读副本，但不是唯一真相源。
- 每个 artifact 应可单独重建或覆盖。

## 15. Agent Design

### 15.1 Agent Roles

| Agent | Responsibility |
| --- | --- |
| planner | 拆解任务、选择阶段策略、生成执行计划 |
| analyst | 市场分析、竞品调研、需求初筛 |
| spec_writer | 生成产品规格、功能拆解和技术建议 |
| developer | 初始化项目、编写代码、修复实现缺陷 |
| tester | 生成测试、执行验证、输出质量报告 |
| reviewer | 在高风险阶段输出质量审查意见 |

### 15.2 Model Routing Strategy

建议按任务类型进行模型路由，而不是固定绑定单一模型：

- analysis 类任务优先使用长上下文、强推理模型。
- coding 类任务优先使用代码生成和编辑能力强的模型。
- verification 类任务优先使用成本可控、结构化输出稳定的模型。
- 低优先级或批量任务可降级到本地模型或低成本模型。

### 15.3 Agent Execution Contract

每个 agent 应遵守统一输入输出契约：

- 输入：当前阶段上下文、相关 artifacts、执行约束、目标输出格式。
- 输出：结构化结果、风险说明、是否需要人工确认、下一步建议。

## 16. CLI Specification

### 16.1 Primary Commands

```bash
opencode init "build a todo app"
opencode run
opencode resume
opencode status
opencode approve project
opencode reject project
opencode approve release
opencode reject release
opencode retry testing
opencode override product_spec artifacts/product_spec.json
```

### 16.2 Expected CLI Behavior

- `init`：创建状态文件与基础目录。
- `run`：从当前阶段开始执行，若无状态则从头启动。
- `resume`：从最近一次中断点恢复。
- `status`：展示当前阶段、阶段状态、最近日志与待审批项。
- `approve/reject`：更新审批结果并推动状态流转。
- `retry`：重试指定阶段。
- `override`：使用用户提供的 artifact 覆盖当前阶段结果。

## 17. Technical Implementation Plan

### 17.1 Recommended Module Breakdown

```text
src/
  cli/
    commands.py
  workflow/
    graph.py
    phases/
      market_analysis.py
      product_spec.py
      development.py
      testing.py
      release.py
  runtime/
    opencode_adapter.py
    model_router.py
  storage/
    state_store.py
    artifact_store.py
    log_store.py
  domain/
    schemas.py
    enums.py
  tools/
    file_tools.py
    shell_tools.py
    git_tools.py
```

### 17.2 Suggested Execution Sequence

1. CLI 解析命令并加载 state。
2. Workflow 根据 current_phase 选择节点。
3. 节点构造 agent 输入并交给 OpenCode runtime。
4. Runtime 执行模型与工具调用。
5. 节点校验输出，写入 artifact 与 state。
6. Workflow 决定下一跳、interrupt 或结束。

### 17.3 Error Handling Strategy

- 可恢复错误：写入日志并允许 retry。
- 输出不符合 schema：进入 validation failure，要求重试或人工覆盖。
- 工具执行失败：记录命令、退出码和摘要，避免吞错。
- 达到最大重试次数：强制进入人工决策状态。

## 18. Non-Functional Requirements

### 18.1 Reliability

- 任意阶段失败后不得破坏已落盘状态。
- 状态文件更新应采用原子写入策略。

### 18.2 Observability

- 应记录阶段开始、结束、失败、重试和人工审批日志。
- 应能快速定位最近一次失败发生在哪个阶段、哪个工具调用。

### 18.3 Maintainability

- 阶段逻辑应模块化，避免一个超大脚本控制所有流程。
- 每个阶段应有稳定的 schema 和单元测试。

### 18.4 Extensibility

- 应支持新增阶段、替换 agent、替换模型路由策略。
- Tool adapter 应具备插件化扩展能力。

### 18.5 Performance

- CLI 初始化响应应在秒级完成。
- 单阶段执行时间可较长，但必须有进度输出或日志落盘。

## 19. Security And Safety Constraints

- Shell 与文件工具调用必须限定在项目工作区范围内。
- 默认不执行高风险破坏性命令，除非用户显式授权。
- 人工审批节点不得被默认跳过。
- 发布前必须输出清晰的风险摘要。

## 20. Risks And Trade-Offs

### 20.1 LLM Uncertainty

模型输出具有波动性，因此关键决策点不能完全自动化。

### 20.2 Error Propagation

早期分析和规格错误会传导到开发与测试阶段，因此需要结构化 artifact 和阶段校验。

### 20.3 Simplicity Vs Capability

不引入数据库和 Web UI 可以显著降低复杂度，但会限制并发、多用户和远程协作能力。

## 21. MVP Acceptance Criteria

满足以下条件时，可视为 MVP 达标：

- 用户可通过一条 CLI 命令初始化项目。
- 系统能完整执行市场分析、规格生成、开发、测试与发布前检查。
- 立项与发布两个节点必须支持 interrupt + 人工审批。
- 所有阶段均有结构化 artifact 输出。
- 测试失败时可自动回流到 development 至少一次。
- 用户可查看当前状态并恢复中断执行。

## 22. Milestones

### M1 Workflow Skeleton

- 定义 state schema
- 打通 CLI init/run/status
- 建立 LangGraph 基础节点

### M2 Agent Integration

- 接入 OpenCode runtime
- 完成 market_analysis 与 product_spec 节点
- 建立 artifact 输出规范

### M3 Dev And Test Loop

- 完成 development 与 testing 节点
- 建立失败回流机制
- 增加基础日志与校验

### M4 Release Gate

- 完成 release_approval 节点
- 增加风险摘要与人工决策流程
- 完成 MVP 文档与示例项目验证

## 23. Future Extensions

MVP 稳定后，可按以下方向扩展：

- RAG 支持，沉淀历史项目知识
- 多 agent 并行协作
- 成本与模型预算控制
- GitHub / CI 平台集成
- Web 控制台与可视化流程跟踪

## 24. Summary

AutoDev Framework 的本质，是一个以状态机为核心、以 CLI 为交互面、以 AI agent 为执行单元的轻量级自动开发系统。其核心价值不在于“全自动生成代码”，而在于把软件产品从想法到 MVP 的关键路径标准化、结构化和可恢复化，并在人需要负责的节点上保留明确控制权。

