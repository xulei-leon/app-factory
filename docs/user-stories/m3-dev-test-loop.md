# M3: Dev & Test Loop — 用户故事

## US-M3-01: 开发阶段

**As** 用户, **I want** 系统根据产品规格自动初始化项目并生成代码, **so that** 我不需要手动搭建项目脚手架。

**Acceptance Criteria:**
- [ ] `development` 节点调用 developer agent，输入为 product_spec artifact
- [ ] agent 在工作区内创建项目目录结构、代码文件和配置
- [ ] 开发完成后，产出 development_report artifact，记录已创建的文件列表与关键决策
- [ ] 开发失败时，`phases.development.status` 更新为 `failed`，失败原因记录到日志
- [ ] `retry_counts.development` 在重试时正确累加

---

## US-M3-02: 测试阶段

**As** 用户, **I want** 系统自动生成和执行测试，并输出质量报告, **so that** 我可以确认代码质量是否达到发布标准。

**Acceptance Criteria:**
- [ ] `testing` 节点调用 tester agent，输入为 product_spec + development 产物
- [ ] agent 生成测试用例并执行，记录通过率和失败详情
- [ ] 产出 test_report artifact，包含总测试数、通过数、失败数和失败详情
- [ ] 所有测试通过时，`phases.testing.status` 更新为 `completed`，流程进入 `release_approval`
- [ ] 存在测试失败时，`phases.testing.status` 更新为 `failed`，触发回流到 `development`

---

## US-M3-03: 开发-测试回流机制

**As** 用户, **I want** 测试失败时系统自动回到开发阶段修复问题, **so that** 缺陷能被迭代修复而非直接终止流程。

**Acceptance Criteria:**
- [ ] 测试失败后，`current_phase` 回退到 `development`，`workflow.status` 保持 `running`
- [ ] 回流时，development agent 收到前次 development_report + test_report 作为上下文
- [ ] 每次回流时 `retry_counts.testing` 自增
- [ ] `retry_counts.testing` 达到最大值（默认 3）后，流程暂停并提示人工介入
- [ ] 回流次数上限可通过配置调整

---

## US-M3-04: 手动重试阶段

**As** 用户, **I want** 通过 `opencode retry <phase>` 手动重试任意失败阶段, **so that** 我可以在修复问题后主动推进流程。

**Acceptance Criteria:**
- [ ] `opencode retry market_analysis` 将 `phases.market_analysis.status` 重置为 `pending`，并从该阶段重新执行
- [ ] `opencode retry development` 将 `phases.development.status` 重置为 `pending`，从 development 重新执行
- [ ] 对处于 `completed` 状态的阶段执行 `retry`，给出警告但仍允许执行
- [ ] retry 操作记录到日志（时间戳、操作人、目标阶段）
- [ ] retry 不清空已有 artifact，但版本号自增

---

## US-M3-05: 日志记录与可观测性

**As** 用户, **I want** 查看每个阶段执行的详细日志, **so that** 我能了解系统在做什么以及为什么失败。

**Acceptance Criteria:**
- [ ] 每个阶段开始时，日志记录 `{phase}_started` 事件
- [ ] 每个阶段成功完成时，日志记录 `{phase}_completed` 事件
- [ ] 每个阶段失败时，日志记录 `{phase}_failed` 事件，包含失败原因
- [ ] 每次回流时，日志记录 `loop_back` 事件，包含来源阶段与目标阶段
- [ ] 每次人工审批时，日志记录 `approval` 或 `rejection` 事件
- [ ] `opencode status` 命令输出最近 10 条日志

---

## US-M3-06: 输出校验与错误处理

**As** 系统, **I want** 在每个阶段完成后校验输出格式, **so that** 不合规的输出不会破坏下游阶段。

**Acceptance Criteria:**
- [ ] 每个 phase 节点在写入 artifact 前校验格式是否符合对应 schema
- [ ] 校验失败时，phase status 标记为 `failed`，原因为 `validation_failure`
- [ ] 自动重试校验失败的阶段（不超过配置的最大重试次数）
- [ ] 超过最大重试次数后，流程暂停，提示用户使用 `override` 提供合规输出
- [ ] 工具执行失败时，日志记录命令、退出码和错误摘要，不静默吞错