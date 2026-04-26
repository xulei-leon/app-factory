"""Market analysis phase — delegates to runtime in M2+, mock in M1."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_market_analysis


def run_market_analysis(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the market_analysis phase.

    In M1 this is a mock. In M2+ it will call the analyst agent
    via the OpenCode runtime adapter.
    """
    return mock_market_analysis(state)