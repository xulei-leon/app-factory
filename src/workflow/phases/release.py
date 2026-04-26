"""Release approval phase — interrupt point for human decision."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_release_approval


def run_release_approval(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the release_approval phase (interrupt point).

    This phase should pause the workflow and wait for human approval
    before completing.
    """
    return mock_release_approval(state)