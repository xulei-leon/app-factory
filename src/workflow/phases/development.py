"""Development phase — delegates to runtime in M3+, mock in M1."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_development


def run_development(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the development phase."""
    return mock_development(state)