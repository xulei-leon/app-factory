"""Tests for US-M2-03: Artifact schema definition and validation."""

import json
from pathlib import Path

import pytest

from src.domain.schemas_artifacts import (
    MARKET_ANALYSIS_SCHEMA,
    PRODUCT_SPEC_SCHEMA,
    DEVELOPMENT_REPORT_SCHEMA,
    TEST_REPORT_SCHEMA,
    RELEASE_CHECKLIST_SCHEMA,
    PHASE_SCHEMAS,
    validate_artifact,
    validate_artifact_strict,
    validate_artifact_file,
    ValidationError,
)


class TestMarketAnalysisSchema:
    def test_schema_has_required_fields(self):
        required = MARKET_ANALYSIS_SCHEMA["required"]
        assert "target_users" in required
        assert "competitors" in required
        assert "differentiation_opportunities" in required
        assert "risks" in required
        assert "opportunity_score" in required

    def test_valid_market_analysis_data(self):
        data = {
            "target_users": "developers",
            "competitors": [{"name": "Copilot", "strength": "code", "weakness": "no workflow"}],
            "differentiation_opportunities": ["human-in-loop"],
            "risks": ["LLM quality"],
            "opportunity_score": 0.75,
            "score_rationale": "promising niche",
        }
        missing = validate_artifact("market_analysis", data)
        assert missing == []

    def test_missing_required_fields(self):
        data = {"target_users": "developers"}
        missing = validate_artifact("market_analysis", data)
        assert "competitors" in missing
        assert "differentiation_opportunities" in missing
        assert "risks" in missing
        assert "opportunity_score" in missing


class TestProductSpecSchema:
    def test_schema_has_required_fields(self):
        required = PRODUCT_SPEC_SCHEMA["required"]
        assert "product_goal" in required
        assert "user_scenarios" in required
        assert "mvp_features" in required
        assert "non_goals" in required
        assert "tech_stack_recommendation" in required
        assert "constraints_and_risks" in required

    def test_valid_product_spec_data(self):
        data = {
            "product_goal": "Auto-testing framework",
            "user_scenarios": ["dev validates idea"],
            "mvp_features": ["CLI init", "workflow run"],
            "non_goals": ["web UI"],
            "tech_stack_recommendation": {"language": "Python"},
            "constraints_and_risks": ["LLM cost"],
        }
        missing = validate_artifact("product_spec", data)
        assert missing == []


class TestOtherSchemas:
    def test_development_report_schema_exists(self):
        assert "files_created" in DEVELOPMENT_REPORT_SCHEMA["properties"]
        assert DEVELOPMENT_REPORT_SCHEMA in PHASE_SCHEMAS.values()

    def test_test_report_schema_exists(self):
        assert "total_tests" in TEST_REPORT_SCHEMA["properties"]
        assert "tests_passed" in TEST_REPORT_SCHEMA["properties"]

    def test_release_checklist_schema_exists(self):
        assert "test_coverage_assessment" in RELEASE_CHECKLIST_SCHEMA["properties"]
        assert "security_check" in RELEASE_CHECKLIST_SCHEMA["properties"]

    def test_all_phases_have_schemas(self):
        for phase in ["market_analysis", "product_spec", "development", "testing", "release_approval"]:
            assert phase in PHASE_SCHEMAS


class TestValidateArtifactStrict:
    def test_valid_data_raises_no_error(self):
        data = {
            "target_users": "devs",
            "competitors": [{"name": "test"}],
            "differentiation_opportunities": ["test"],
            "risks": ["test"],
            "opportunity_score": 0.5,
        }
        validate_artifact_strict("market_analysis", data)

    def test_invalid_data_raises_validation_error(self):
        data = {"target_users": "devs"}
        with pytest.raises(ValidationError) as exc_info:
            validate_artifact_strict("market_analysis", data)
        assert exc_info.value.phase == "market_analysis"
        assert len(exc_info.value.missing_fields) > 0

    def test_unknown_phase_is_always_valid(self):
        data = {"anything": "goes"}
        validate_artifact_strict("some_unknown_phase", data)


class TestValidateArtifactFile:
    def test_valid_file(self, tmp_path):
        data = {
            "target_users": "devs",
            "competitors": [{"name": "test"}],
            "differentiation_opportunities": ["test"],
            "risks": ["test"],
            "opportunity_score": 0.5,
        }
        file_path = tmp_path / "ma.json"
        file_path.write_text(json.dumps(data))
        missing = validate_artifact_file("market_analysis", str(file_path))
        assert missing == []

    def test_missing_required_fields_in_file(self, tmp_path):
        data = {"target_users": "devs"}
        file_path = tmp_path / "ma.json"
        file_path.write_text(json.dumps(data))
        missing = validate_artifact_file("market_analysis", str(file_path))
        assert "competitors" in missing

    def test_nonexistent_file(self):
        missing = validate_artifact_file("market_analysis", "/nonexistent/file.json")
        assert "__file_not_found__" in missing

    def test_invalid_json_file(self, tmp_path):
        file_path = tmp_path / "bad.json"
        file_path.write_text("not json{")
        missing = validate_artifact_file("market_analysis", str(file_path))
        assert "__invalid_json__" in missing

    def test_non_dict_json_file(self, tmp_path):
        file_path = tmp_path / "list.json"
        file_path.write_text("[1, 2, 3]")
        missing = validate_artifact_file("market_analysis", str(file_path))
        assert "__not_a_dict__" in missing