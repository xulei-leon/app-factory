"""Testing phase — delegates to runtime in M3+, mock in M1."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_testing


def run_testing(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the testing phase."""
    return mock_testing(state)