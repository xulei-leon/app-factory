# M4: Release Gate — 用户故事

## US-M4-01: 发布审批阶段

**As** 用户, **I want** 在发布前系统暂停并展示风险摘要让我审批, **so that** 我能在最终发布前做关键决策。

**Acceptance Criteria:**
- [ ] 测试阶段全部通过后，流程进入 `release_approval` 节点
- [ ] 流程在 `release_approval` 处中断（interrupt），`workflow.status` 变为 `paused`
- [ ] CLI 展示汇总信息：测试通过率、关键工件完整度、已识别风险
- [ ] 用户执行 `opencode approve release` 后，`workflow.status` 变为 `completed`
- [ ] 用户执行 `opencode reject release` 后，流程可终止或回退到 `development`/`testing`

---

## US-M4-02: 风险摘要生成

**As** 用户, **I want** 在发布审批前看到一份自动生成的风险摘要, **so that** 我能基于信息做出发布决策。

**Acceptance Criteria:**
- [ ] `release_approval` 节点调用 reviewer agent，聚合所有阶段 artifact 生成风险摘要
- [ ] 风险摘要至少包含：测试覆盖率评估、已知技术债务、未解决的设计风险、安全约束检查结果
- [ ] 风险摘要作为 `release_checklist` artifact 保存到 `artifacts/` 目录
- [ ] 风险摘要以人类可读格式展示在 CLI 中

---

## US-M4-03: 人工覆盖阶段结果

**As** 用户, **I want** 通过 `opencode override <phase> <path>` 替换特定阶段的输出, **so that** 我可以在自动结果不理想时进行人工修正。

**Acceptance Criteria:**
- [ ] 执行 `opencode override product_spec artifacts/product_spec.json` 将指定文件作为该阶段的 artifact
- [ ] override 前校验文件格式是否符合对应 schema，不合规时给出错误提示
- [ ] override 后，该 phase 的 artifact 路径更新，版本号自增
- [ ] override 后，后续阶段可以基于新 artifact 继续执行
- [ ] override 操作记录到日志（时间戳、操作人、目标阶段、文件路径）

---

## US-M4-04: 端到端流程验证

**As** 项目负责人, **I want** 用一个示例项目从头到尾验证完整流程, **so that** 我可以确认 MVP 达标。

**Acceptance Criteria:**
- [ ] 示例项目（如 todo app）能从 `opencode init "build a todo app"` 开始，完整执行六个阶段
- [ ] 在 `project_approval` 和 `release_approval` 两个审批点正确暂停并等待人工确认
- [ ] 测试失败时自动回流到 development 并重试
- [ ] 全部通过后 `state.json` 中 `workflow.status` 为 `completed`
- [ ] 每个 phase 都有对应 artifact 文件落盘
- [ ] 整个流程中断后可通过 `opencode resume` 恢复

---

## US-M4-05: MVP 文档与交付

**As** 新用户, **I want** 阅读 README 和示例来快速理解如何使用 AutoDev Framework, **so that** 我可以最快速度上手。

**Acceptance Criteria:**
- [ ] README.md 包含项目简介、安装步骤、快速开始示例
- [ ] CLI 帮助信息（`opencode --help`）清晰列出所有可用命令与简要说明
- [ ] 示例项目目录包含一个可运行的端到端演示脚本
- [ ] 所有公开 API 和 CLI 命令有文档说明