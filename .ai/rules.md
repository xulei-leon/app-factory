# Development Rules — AutoDev Framework

## 核心原则

修改核心逻辑前，**必须先阅读并分析 `.ai/context.md`**，确保理解当前阶段、状态机流转和模块边界。不要凭直觉修改涉及工作流、状态管理或 Agent 契约的代码。

## 代码风格

- 保持简洁，删除冗余抽象和未使用的导入。
- 函数和类遵循单一职责原则，一个函数只做一件事。
- 优先使用 Python 标准库和项目已引入的依赖，不随意添加新依赖。
- 使用类型注解（type hints）标注所有函数签名和公开属性。

## JSDoc / Docstring 规范

所有函数必须包含 docstring，格式遵循 Google Style：

```python
def calculate_risk_score(analysis: dict, weights: dict) -> float:
    """Calculate a weighted risk score from market analysis results.

    Args:
        analysis: Market analysis artifact containing risk factors.
        weights: Risk category weights mapping factor names to floats.

    Returns:
        Weighted risk score between 0.0 and 1.0.
    """
```

- 公开函数（模块级、类方法、CLI 命令处理）：docstring 必须包含 `Args` 和 `Returns`。
- 私有/内部函数（`_` 前缀）：简短一行 docstring 即可。
- 不写废话式 docstring（如 `"""Does the thing."""`），要么有意义要么省略。

## 测试规范

- **必须编写单元测试**，覆盖每个公开函数的主要路径和边界条件。
- 测试文件放在 `tests/` 目录，镜像 `src/` 的包结构。
- 每个 phase 模块至少有对应的测试文件：`tests/workflow/phases/test_<phase>.py`。
- 每个 storage 模块必须有测试，重点验证原子写入和状态恢复逻辑。
- 使用 `pytest` 作为测试框架，`pytest` marker 标记慢测试和集成测试。
- Mock 外部依赖（OpenCode runtime、文件系统）而非调用真实实现。
- 测试命名：`test_<function>_<scenario>_<expected_result>`。

## 工作流与状态修改规则

- 修改状态 schema 前，确认向后兼容性（新增字段给默认值，不删除字段）。
- 新增 phase 节点时，必须同步更新：workflow graph、state schema、artifact schema、CLI command。
- Agent 输入输出契约变更时，必须更新 `domain/schemas.py` 中对应的 TypedDict / dataclass。

## 错误处理

- 可恢复错误：记录日志并允许 retry，不静默吞错。
- 工具执行失败：必须记录命令、退出码和错误摘要。
- 达到最大重试次数：强制进入人工决策状态，不允许无限循环。
- 不使用裸 `except`，明确捕获具体异常类型。

## 安全底线

- Shell / 文件操作必须限制在项目工作区范围内，禁止路径穿越。
- 人工审批节点（project_approval, release_approval）不得被自动化跳过。
- 发布前必须生成并展示风险摘要。
- 不在日志或 artifact 中记录敏感凭证信息。

## Git 与提交

- 提交信息使用英文，格式：`<type>: <short description>`。
- type 包括：feat / fix / refactor / test / docs / chore。
- 每个 milestone 完成后打 tag：`m1`, `m2`, `m3`, `m4`。