"""Tests for US-M2-01: OpenCode runtime adapter."""

import pytest

from src.runtime.opencode_adapter import OpenCodeAdapter, AgentTask, AgentResult


class TestAgentTask:
    def test_create_task_with_phase(self):
        task = AgentTask(phase="market_analysis")
        assert task.phase == "market_analysis"
        assert task.idea == ""
        assert task.output_format == "json"

    def test_create_task_with_all_fields(self):
        task = AgentTask(
            phase="product_spec",
            idea="build a todo app",
            context={"key": "value"},
            artifacts={"market_analysis": {"score": 0.8}},
            constraints={"max_retries": 3},
            output_format="json",
        )
        assert task.idea == "build a todo app"
        assert task.artifacts["market_analysis"]["score"] == 0.8

    def test_task_to_dict(self):
        task = AgentTask(phase="testing", idea="test idea")
        d = task.to_dict()
        assert d["phase"] == "testing"
        assert d["idea"] == "test idea"


class TestAgentResult:
    def test_success_result(self):
        result = AgentResult(result={"key": "value"}, risks=["risk1"])
        assert result.success is True
        assert result.error == ""

    def test_failed_result(self):
        result = AgentResult(error="something went wrong")
        assert result.success is False
        assert result.error == "something went wrong"

    def test_needs_human_confirmation(self):
        result = AgentResult(result={}, needs_human_confirmation=True)
        assert result.needs_human_confirmation is True

    def test_result_to_dict(self):
        result = AgentResult(
            result={"data": 1},
            risks=["risk1"],
            needs_human_confirmation=True,
            next_step_suggestion="proceed",
        )
        d = result.to_dict()
        assert d["result"]["data"] == 1
        assert d["risks"] == ["risk1"]
        assert d["needs_human_confirmation"] is True
        assert "error" not in d

    def test_failed_result_to_dict_includes_error(self):
        result = AgentResult(error="failed")
        d = result.to_dict()
        assert d["error"] == "failed"


class TestOpenCodeAdapter:
    def test_execute_market_analysis_returns_result(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis", idea="build a todo app")
        result = adapter.execute(task)
        assert result.success is True
        assert "target_users" in result.result
        assert "competitors" in result.result
        assert "opportunity_score" in result.result

    def test_execute_market_analysis_has_risks(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis", idea="test")
        result = adapter.execute(task)
        assert len(result.risks) > 0

    def test_execute_market_analysis_needs_confirmation(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis", idea="test")
        result = adapter.execute(task)
        assert result.needs_human_confirmation is True

    def test_execute_product_spec_returns_result(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="product_spec", idea="test idea")
        result = adapter.execute(task)
        assert result.success is True
        assert "product_goal" in result.result
        assert "mvp_features" in result.result
        assert "tech_stack_recommendation" in result.result

    def test_execute_unknown_phase_returns_error(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="unknown_phase")
        result = adapter.execute(task)
        assert result.success is False
        assert "unknown_phase" in result.error

    def test_execute_does_not_raise_exception(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis")
        result = adapter.execute(task)
        assert isinstance(result, AgentResult)

    def test_market_analysis_opportunity_score_in_range(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis", idea="test")
        result = adapter.execute(task)
        score = result.result.get("opportunity_score", -1)
        assert 0 <= score <= 1

    def test_product_spec_has_all_required_fields(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="product_spec", idea="test")
        result = adapter.execute(task)
        for field in ["product_goal", "user_scenarios", "mvp_features", "non_goals", "tech_stack_recommendation", "constraints_and_risks"]:
            assert field in result.result

    def test_adapter_does_not_modify_global_state(self):
        adapter = OpenCodeAdapter()
        task = AgentTask(phase="market_analysis", idea="original idea")
        result = adapter.execute(task)
        assert result.result is not None
        task2 = AgentTask(phase="product_spec", idea="different idea")
        result2 = adapter.execute(task2)
        assert result2.result is not result.result