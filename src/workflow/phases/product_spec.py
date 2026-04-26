"""Product spec phase — delegates to runtime in M2+, mock in M1."""

from __future__ import annotations

from typing import Any

from src.workflow.phases._stubs import mock_product_spec


def run_product_spec(state: dict[str, Any]) -> dict[str, Any]:
    """Execute the product_spec phase."""
    return mock_product_spec(state)