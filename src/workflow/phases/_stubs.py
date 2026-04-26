"""Phase node stubs for M1 — mock implementations that simulate phase execution."""

from __future__ import annotations

from typing import Any

from src.domain.enums import PhaseName


def mock_market_analysis(state: dict[str, Any]) -> dict[str, Any]:
    """Mock market_analysis phase — marks phase as completed."""
    return {"current_phase": PhaseName.PROJECT_APPROVAL.value}


def mock_project_approval(state: dict[str, Any]) -> dict[str, Any]:
    """Mock project_approval phase — this is an interrupt point."""
    return {"current_phase": PhaseName.PRODUCT_SPEC.value}


def mock_product_spec(state: dict[str, Any]) -> dict[str, Any]:
    """Mock product_spec phase — marks phase as completed."""
    return {"current_phase": PhaseName.DEVELOPMENT.value}


def mock_development(state: dict[str, Any]) -> dict[str, Any]:
    """Mock development phase — marks phase as completed."""
    return {"current_phase": PhaseName.TESTING.value}


def mock_testing(state: dict[str, Any]) -> dict[str, Any]:
    """Mock testing phase — marks phase as completed."""
    return {"current_phase": PhaseName.RELEASE_APPROVAL.value}


def mock_release_approval(state: dict[str, Any]) -> dict[str, Any]:
    """Mock release_approval phase — this is an interrupt point."""
    return {"current_phase": "done"}