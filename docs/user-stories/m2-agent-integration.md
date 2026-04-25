# M2: Agent Integration — 用户故事

## US-M2-01: OpenCode 运行时适配器

**As** 系统, **I want** 通过 OpenCode adapter 封装对 AI 模型和工具的调用, **so that** 各 phase 节点可以用统一接口执行 agent 任务。

**Acceptance Criteria:**
- [ ] `OpenCodeAdapter` 提供统一的 `execute(task, context, output_format)` 接口
- [ ] adapter 接收结构化输入（阶段上下文、相关 artifacts、执行约束、目标输出格式）
- [ ] adapter 返回结构化输出（结果、风险说明、是否需要人工确认、下一步建议）
- [ ] 调用失败时，adapter 返回明确的错误信息而非抛出未捕获异常
- [ ] adapter 不直接修改全局状态，只通过返回值传递结果

---

## US-M2-02: 模型路由策略

**As** 系统, **I want** 根据任务类型自动选择合适的 AI 模型, **so that** 不同类型的工作使用最合适的模型配置。

**Acceptance Criteria:**
- [ ] `ModelRouter` 支持按任务类别（analysis, coding, verification, batch）路由到不同模型配置
- [ ] 每个类别可配置模型名称、温度参数和最大 token 数
- [ ] 默认配置可通过环境变量或配置文件覆盖
- [ ] 路由决策记录到日志，便于追踪和调试

---

## US-M2-03: Artifact Schema 定义与校验

**As** 系统, **I want** 每个阶段有明确的 artifact 输出格式定义, **so that** 下游阶段可以可靠地读取上游结果。

**Acceptance Criteria:**
- [ ] `market_analysis` artifact schema 包含：目标用户画像、竞品列表、差异化机会、风险列表、机会评分
- [ ] `product_spec` artifact schema 包含：产品目标、用户场景、MVP 功能列表、非目标、技术栈建议、约束与风险
- [ ] 每个 phase 节点在写入 artifact 前校验格式，不符合时标记为 validation failure
- [ ] artifact 版本号在每次覆盖时自增

---

## US-M2-04: 市场分析阶段

**As** 用户, **I want** 系统基于我的产品想法自动生成市场分析报告, **so that** 我可以评估产品可行性。

**Acceptance Criteria:**
- [ ] 输入一条 idea 后，`market_analysis` 节点调用 analyst agent 生成分析结果
- [ ] 产出 artifact 包含目标用户画像、竞品列表、差异化机会、主要风险和机会评分
- [ ] 机会评分为 0-1 之间的可解释数值，附带评分依据
- [ ] 分析完成后，`phases.market_analysis.status` 更新为 `completed`，artifact 路径写入 state
- [ ] 分析失败时，`status` 更新为 `failed`，失败原因记录到 state 和日志

---

## US-M2-05: 立项审批阶段

**As** 用户, **I want** 在市场分析后系统暂停并要求我确认是否继续立项, **so that** 我可以在投入更多资源前做关键决策。

**Acceptance Criteria:**
- [ ] `market_analysis` 完成后，流程自动进入 `project_approval` 节点
- [ ] 流程在 `project_approval` 处中断（interrupt），`workflow.status` 变为 `paused`
- [ ] CLI 展示市场分析摘要和机会评分，提示用户 approve 或 reject
- [ ] 用户执行 `opencode approve project` 后，状态记录 `approved_by`, `approved_at`，流程继续
- [ ] 用户执行 `opencode reject project` 后，`workflow.status` 变为 `terminated`，流程终止
- [ ] 审批结果写入 `state.json` 的 `phases.project_approval`

---

## US-M2-06: 产品规格生成阶段

**As** 用户, **I want** 系统基于通过审批的想法和市场分析自动生成结构化产品规格, **so that** 我有明确的功能列表和技术方案指导开发。

**Acceptance Criteria:**
- [ ] `project_approval` 通过后，流程进入 `product_spec` 节点
- [ ] `product_spec` 节点调用 spec_writer agent，输入为 idea + market_analysis artifact
- [ ] 产出 artifact 包含产品目标、用户场景、MVP 功能列表、非目标、技术栈建议和约束与风险
- [ ] 规格未能通过 schema 校验时，自动重试（不超过最大重试次数），重试失败则暂停等待人工
- [ ] 用户可通过 `opencode override product_spec <path>` 提供人工规格替代自动生成