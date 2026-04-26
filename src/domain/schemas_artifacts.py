"""Artifact schema definitions and validation for each workflow phase."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.domain.enums import PhaseName


MARKET_ANALYSIS_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["target_users", "competitors", "differentiation_opportunities", "risks", "opportunity_score"],
    "properties": {
        "target_users": {"type": "string"},
        "competitors": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string"},
                    "strength": {"type": "string"},
                    "weakness": {"type": "string"},
                },
            },
        },
        "differentiation_opportunities": {
            "type": "array",
            "items": {"type": "string"},
        },
        "risks": {
            "type": "array",
            "items": {"type": "string"},
        },
        "opportunity_score": {"type": "number", "minimum": 0, "maximum": 1},
        "score_rationale": {"type": "string"},
    },
}

PRODUCT_SPEC_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["product_goal", "user_scenarios", "mvp_features", "non_goals", "tech_stack_recommendation", "constraints_and_risks"],
    "properties": {
        "product_goal": {"type": "string"},
        "user_scenarios": {
            "type": "array",
            "items": {"type": "string"},
        },
        "mvp_features": {
            "type": "array",
            "items": {"type": "string"},
        },
        "non_goals": {
            "type": "array",
            "items": {"type": "string"},
        },
        "tech_stack_recommendation": {
            "type": "object",
            "properties": {
                "language": {"type": "string"},
                "workflow_engine": {"type": "string"},
                "agent_runtime": {"type": "string"},
                "persistence": {"type": "string"},
                "cli": {"type": "string"},
            },
        },
        "constraints_and_risks": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
}

DEVELOPMENT_REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["files_created", "key_decisions", "development_report"],
    "properties": {
        "files_created": {
            "type": "array",
            "items": {"type": "string"},
        },
        "key_decisions": {
            "type": "array",
            "items": {"type": "string"},
        },
        "development_report": {"type": "string"},
    },
}

TEST_REPORT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["total_tests", "tests_passed", "tests_failed"],
    "properties": {
        "total_tests": {"type": "integer"},
        "tests_passed": {"type": "integer"},
        "tests_failed": {"type": "integer"},
        "failure_details": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "test": {"type": "string"},
                    "error": {"type": "string"},
                },
            },
        },
    },
}

RELEASE_CHECKLIST_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["test_coverage_assessment", "known_tech_debt", "design_risks", "security_check"],
    "properties": {
        "test_coverage_assessment": {"type": "string"},
        "known_tech_debt": {
            "type": "array",
            "items": {"type": "string"},
        },
        "design_risks": {
            "type": "array",
            "items": {"type": "string"},
        },
        "security_check": {"type": "string"},
    },
}

PHASE_SCHEMAS: dict[str, dict[str, Any]] = {
    PhaseName.MARKET_ANALYSIS.value: MARKET_ANALYSIS_SCHEMA,
    PhaseName.PRODUCT_SPEC.value: PRODUCT_SPEC_SCHEMA,
    PhaseName.DEVELOPMENT.value: DEVELOPMENT_REPORT_SCHEMA,
    PhaseName.TESTING.value: TEST_REPORT_SCHEMA,
    PhaseName.RELEASE_APPROVAL.value: RELEASE_CHECKLIST_SCHEMA,
}


class ValidationError(Exception):
    """Raised when artifact data does not conform to the expected schema."""

    def __init__(self, phase: str, missing_fields: list[str], message: str = "") -> None:
        self.phase = phase
        self.missing_fields = missing_fields
        super().__init__(message or f"Validation failed for '{phase}': missing fields {missing_fields}")


def validate_artifact(phase: str, data: dict[str, Any]) -> list[str]:
    """Validate artifact data against the schema for the given phase.

    Args:
        phase: The workflow phase name.
        data: The artifact data dictionary to validate.

    Returns:
        A list of missing required field names. Empty list means valid.
    """
    schema = PHASE_SCHEMAS.get(phase)
    if schema is None:
        return []

    required_fields = schema.get("required", [])
    missing = [f for f in required_fields if f not in data]
    return missing


def validate_artifact_strict(phase: str, data: dict[str, Any]) -> None:
    """Validate artifact data and raise ValidationError if invalid.

    Args:
        phase: The workflow phase name.
        data: The artifact data dictionary to validate.

    Raises:
        ValidationError: If required fields are missing.
    """
    missing = validate_artifact(phase, data)
    if missing:
        raise ValidationError(phase=phase, missing_fields=missing)


def get_schema_for_phase(phase: str) -> dict[str, Any] | None:
    """Return the artifact schema for a phase, or None if not defined."""
    return PHASE_SCHEMAS.get(phase)


def validate_artifact_file(phase: str, file_path: str | Path) -> list[str]:
    """Validate an artifact JSON file against the phase schema.

    Args:
        phase: The workflow phase name.
        file_path: Path to the JSON artifact file.

    Returns:
        A list of missing required field names. Empty list means valid.
    """
    path = Path(file_path)
    if not path.is_file():
        return ["__file_not_found__"]

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ["__invalid_json__"]

    if not isinstance(data, dict):
        return ["__not_a_dict__"]

    return validate_artifact(phase, data)