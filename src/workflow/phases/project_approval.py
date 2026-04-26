"""Project approval phase — interrupt point for human decision."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_project_approval


def run_project_approval(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the project_approval phase (interrupt point).

    This phase should pause the workflow and wait for human approval
    before continuing to product_spec.
    """
    return mock_project_approval(state)