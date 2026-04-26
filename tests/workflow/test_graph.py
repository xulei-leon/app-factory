"""Tests for US-M1-06: LangGraph workflow graph skeleton."""

import pytest

from src.domain.enums import PhaseName
from src.workflow.graph import build_workflow


class TestWorkflowGraph:
    def test_build_workflow_returns_compiled_graph(self):
        graph = build_workflow()
        assert graph is not None

    def test_graph_has_six_nodes(self):
        graph = build_workflow()
        node_names = set(graph.nodes.keys())
        expected = {
            PhaseName.MARKET_ANALYSIS.value,
            PhaseName.PROJECT_APPROVAL.value,
            PhaseName.PRODUCT_SPEC.value,
            PhaseName.DEVELOPMENT.value,
            PhaseName.TESTING.value,
            PhaseName.RELEASE_APPROVAL.value,
        }
        assert expected.issubset(node_names), f"Missing nodes: {expected - node_names}"

    def test_graph_entry_point_is_market_analysis(self):
        graph = build_workflow()
        result = graph.invoke({"current_phase": PhaseName.MARKET_ANALYSIS.value, "project_idea": "test"})
        assert result["current_phase"] == "done"

    def test_graph_full_sequential_execution(self):
        graph = build_workflow()
        result = graph.invoke({"current_phase": PhaseName.MARKET_ANALYSIS.value, "project_idea": "test"})
        assert result["current_phase"] == "done"

    def test_graph_execution_from_market_analysis(self):
        graph = build_workflow()
        result = graph.invoke({"current_phase": PhaseName.MARKET_ANALYSIS.value, "project_idea": "test idea"})
        assert result["current_phase"] == "done"

    def test_mock_market_analysis_returns_next_phase(self):
        from src.workflow.phases.market_analysis import run_market_analysis
        result = run_market_analysis({"current_phase": "market_analysis"}, workspace=None)
        assert result["current_phase"] == PhaseName.PROJECT_APPROVAL.value

    def test_mock_project_approval_returns_next_phase(self):
        from src.workflow.phases.project_approval import run_project_approval
        result = run_project_approval({"current_phase": "project_approval"})
        assert result["current_phase"] == PhaseName.PRODUCT_SPEC.value

    def test_mock_product_spec_returns_next_phase(self):
        from src.workflow.phases.product_spec import run_product_spec
        result = run_product_spec({"current_phase": "product_spec"}, workspace=None)
        assert result["current_phase"] == PhaseName.DEVELOPMENT.value

    def test_mock_development_returns_next_phase(self):
        from src.workflow.phases.development import run_development
        result = run_development({"current_phase": "development"})
        assert result["current_phase"] == PhaseName.TESTING.value

    def test_mock_testing_returns_next_phase(self):
        from src.workflow.phases.testing import run_testing
        result = run_testing({"current_phase": "testing"})
        assert result["current_phase"] == PhaseName.RELEASE_APPROVAL.value

    def test_mock_release_approval_returns_done(self):
        from src.workflow.phases.release import run_release_approval
        result = run_release_approval({"current_phase": "release_approval"})
        assert result["current_phase"] == "done"

    def test_interrupt_phases_are_recognized(self):
        from src.workflow.graph import INTERRUPT_PHASES
        assert PhaseName.PROJECT_APPROVAL.value in INTERRUPT_PHASES
        assert PhaseName.RELEASE_APPROVAL.value in INTERRUPT_PHASES