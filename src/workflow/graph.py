"""Workflow graph definition — six-phase state machine with interrupt edges."""

from __future__ import annotations

from typing import Any

from langgraph.graph import StateGraph, END

from src.domain.enums import PhaseName
from src.workflow.phases.market_analysis import run_market_analysis
from src.workflow.phases.project_approval import run_project_approval
from src.workflow.phases.product_spec import run_product_spec
from src.workflow.phases.development import run_development
from src.workflow.phases.testing import run_testing
from src.workflow.phases.release import run_release_approval


PHASE_ORDER = [
    PhaseName.MARKET_ANALYSIS.value,
    PhaseName.PRODUCT_SPEC.value,
    PhaseName.DEVELOPMENT.value,
    PhaseName.TESTING.value,
]

INTERRUPT_PHASES = {
    PhaseName.PROJECT_APPROVAL.value,
    PhaseName.RELEASE_APPROVAL.value,
}


def _route_after_market_analysis(state: dict[str, Any]) -> str:
    """Route from market_analysis to project_approval (interrupt)."""
    return PhaseName.PROJECT_APPROVAL.value


def _route_after_project_approval(state: dict[str, Any]) -> str:
    """Route from project_approval to product_spec."""
    return PhaseName.PRODUCT_SPEC.value


def _route_after_release_approval(state: dict[str, Any]) -> str:
    """Route from release_approval to done."""
    return "__end__"


def build_workflow() -> StateGraph:
    """Build and compile the six-phase workflow graph.

    The graph follows this flow:
        market_analysis → project_approval (interrupt) → product_spec
        → development → testing → release_approval (interrupt) → done

    In M1, all phase nodes use mock implementations.
    """
    graph = StateGraph(dict)

    graph.add_node(PhaseName.MARKET_ANALYSIS.value, run_market_analysis)
    graph.add_node(PhaseName.PROJECT_APPROVAL.value, run_project_approval)
    graph.add_node(PhaseName.PRODUCT_SPEC.value, run_product_spec)
    graph.add_node(PhaseName.DEVELOPMENT.value, run_development)
    graph.add_node(PhaseName.TESTING.value, run_testing)
    graph.add_node(PhaseName.RELEASE_APPROVAL.value, run_release_approval)

    graph.add_conditional_edges(
        PhaseName.MARKET_ANALYSIS.value,
        _route_after_market_analysis,
    )

    graph.add_conditional_edges(
        PhaseName.PROJECT_APPROVAL.value,
        _route_after_project_approval,
    )

    graph.add_edge(PhaseName.PRODUCT_SPEC.value, PhaseName.DEVELOPMENT.value)
    graph.add_edge(PhaseName.DEVELOPMENT.value, PhaseName.TESTING.value)
    graph.add_edge(PhaseName.TESTING.value, PhaseName.RELEASE_APPROVAL.value)

    graph.add_conditional_edges(
        PhaseName.RELEASE_APPROVAL.value,
        _route_after_release_approval,
    )

    graph.set_entry_point(PhaseName.MARKET_ANALYSIS.value)

    return graph.compile()