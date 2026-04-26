"""OpenCode runtime adapter — unified interface for agent task execution."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class AgentTask:
    """Structured input for an agent execution."""
    phase: str
    idea: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, Any] = field(default_factory=dict)
    constraints: dict[str, Any] = field(default_factory=dict)
    output_format: str = "json"

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase,
            "idea": self.idea,
            "context": self.context,
            "artifacts": self.artifacts,
            "constraints": self.constraints,
            "output_format": self.output_format,
        }


@dataclass
class AgentResult:
    """Structured output from an agent execution."""
    result: dict[str, Any] = field(default_factory=dict)
    risks: list[str] = field(default_factory=list)
    needs_human_confirmation: bool = False
    next_step_suggestion: str = ""
    error: str = ""

    @property
    def success(self) -> bool:
        return self.error == ""

    def to_dict(self) -> dict[str, Any]:
        d = {
            "result": self.result,
            "risks": self.risks,
            "needs_human_confirmation": self.needs_human_confirmation,
            "next_step_suggestion": self.next_step_suggestion,
        }
        if self.error:
            d["error"] = self.error
        return d


class OpenCodeAdapter:
    """Unified interface for executing agent tasks via the OpenCode runtime.

    In M2, this uses a mock implementation. In later milestones it will
    integrate with the actual OpenCode SDK for multi-model agent execution.
    """

    _MOCK_RESPONSES: dict[str, dict[str, Any]] = {
        "market_analysis": {
            "target_users": "Small team developers and indie makers",
            "competitors": [
                {"name": "GitHub Copilot", "strength": "Code completion", "weakness": "No workflow orchestration"},
                {"name": "Cursor", "strength": "AI editor integration", "weakness": "No state management"},
                {"name": "Devin", "strength": "End-to-end automation", "weakness": "No human-in-the-loop"},
            ],
            "differentiation_opportunities": [
                "Human-in-the-loop workflow with explicit approval gates",
                "File-based state persistence for crash recovery",
                "Structured artifacts for every phase output",
            ],
            "risks": [
                "LLM output quality varies across runs",
                "Market research depth depends on model capability",
                "Small teams may not have dedicated reviewers",
            ],
            "opportunity_score": 0.72,
            "score_rationale": "Strong niche in small teams needing structured development processes with human oversight",
        },
        "product_spec": {
            "product_goal": "A lightweight, file-based development workflow that guides small teams from idea to MVP with structured phases and human approval gates",
            "user_scenarios": [
                "Indie developer wants to validate a product idea before investing in code",
                "Small team needs a repeatable process for going from concept to release",
                "Team lead wants auditability and control over automated development steps",
            ],
            "mvp_features": [
                "CLI-driven workflow initialization and execution",
                "Six-phase pipeline with two human approval points",
                "Structured artifact output for each phase",
                "State persistence for crash recovery",
                "Resume from any interrupted point",
            ],
            "non_goals": [
                "Web-based dashboard",
                "Multi-user collaboration",
                "Cloud-hosted state management",
            ],
            "tech_stack_recommendation": {
                "language": "Python 3.11+",
                "workflow_engine": "LangGraph",
                "agent_runtime": "OpenCode",
                "persistence": "JSON files on local filesystem",
                "cli": "argparse-based CLI",
            },
            "constraints_and_risks": [
                "Single-machine execution (no distributed support)",
                "Dependent on LLM model availability and cost",
                "File-based state may limit concurrent operations",
            ],
        },
        "development": {
            "files_created": [
                "src/main.py",
                "src/config.py",
                "src/utils.py",
                "tests/test_main.py",
            ],
            "key_decisions": [
                "Used Python as primary language per product spec",
                "Organized code into modular packages",
                "Included basic test structure",
            ],
            "development_report": "Initial project scaffold and core modules created per product specification",
        },
        "testing": {
            "total_tests": 10,
            "tests_passed": 8,
            "tests_failed": 2,
            "failure_details": [
                {"test": "test_edge_case_1", "error": "AssertionError: expected 200, got 404"},
                {"test": "test_edge_case_2", "error": "TimeoutError: operation exceeded 5s"},
            ],
        },
        "release_approval": {
            "test_coverage_assessment": "80% of core modules have test coverage",
            "known_tech_debt": [
                "Some functions lack type annotations",
                "Error messages could be more user-friendly",
            ],
            "design_risks": [
                "File-based state may become a bottleneck for large projects",
            ],
            "security_check": "No credentials found in artifacts or logs",
        },
    }

    def __init__(self, model_router=None) -> None:
        """Initialize the adapter with an optional model router."""
        self._model_router = model_router

    def execute(self, task: AgentTask) -> AgentResult:
        """Execute an agent task and return structured results.

        Args:
            task: Structured input describing what the agent should do.

        Returns:
            AgentResult with output data, risks, and suggestions.
        """
        logger.info(f"Executing agent task for phase: {task.phase}")

        try:
            mock_data = self._MOCK_RESPONSES.get(task.phase)

            if mock_data is None:
                return AgentResult(
                    error=f"No mock response configured for phase: {task.phase}",
                )

            result = self._customize_mock_response(task, mock_data)

            needs_confirmation = task.phase in (
                "market_analysis",
                "release_approval",
            )

            return AgentResult(
                result=result,
                risks=result.get("risks", []),
                needs_human_confirmation=needs_confirmation,
                next_step_suggestion=f"Proceed to next phase after {task.phase}",
            )

        except Exception as e:
            logger.error(f"Agent execution failed for phase {task.phase}: {e}")
            return AgentResult(
                error=f"Agent execution failed: {e}",
            )

    def _customize_mock_response(self, task: AgentTask, mock_data: dict[str, Any]) -> dict[str, Any]:
        """Inject task context into mock response where applicable."""
        result = dict(mock_data)
        if task.idea and "target_users" in result:
            result["idea_context"] = task.idea
        return result