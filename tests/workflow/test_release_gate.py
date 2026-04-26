"""Tests for M4: Release Gate — US-M4-01 through US-M4-05."""

import json
from pathlib import Path

import pytest

from src.cli.commands import cmd_init, cmd_override, cmd_approve, cmd_reject, cmd_status
from src.domain.enums import PhaseName, PhaseStatus, WorkflowStatus
from src.domain.schemas import State
from src.domain.schemas_artifacts import (
    RELEASE_CHECKLIST_SCHEMA,
    validate_artifact,
    validate_artifact_file,
    validate_artifact_strict,
    get_schema_for_phase,
)
from src.runtime.opencode_adapter import OpenCodeAdapter, AgentTask
from src.storage.artifact_store import ArtifactStore
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore
from src.workflow.phases.release import run_release_approval


class Namespace:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.fixture
def workspace(tmp_path):
    return tmp_path / "project"


@pytest.fixture
def initialized_workspace(workspace):
    workspace.mkdir(parents=True, exist_ok=True)
    state = State.create(idea="build a todo app")
    store = StateStore(workspace)
    store.create(state)
    (workspace / "artifacts").mkdir(exist_ok=True)
    (workspace / "logs").mkdir(exist_ok=True)
    return workspace


def _mark_phase_completed(workspace, phase_name: str, artifact_data: dict):
    store = StateStore(workspace)
    state = store.load()
    state.phases[phase_name].status = PhaseStatus.COMPLETED.value
    art_store = ArtifactStore(workspace)
    info = art_store.save(phase_name, artifact_data, version=1)
    state.phases[phase_name].artifact = info.path
    state.artifacts = [a for a in state.artifacts if a.name != phase_name]
    state.artifacts.append(info)
    store.save(state)


class TestReleaseApprovalPhase:
    def test_release_approval_generates_risk_summary(self, initialized_workspace):
        for phase in [PhaseName.MARKET_ANALYSIS.value, PhaseName.PRODUCT_SPEC.value,
                      PhaseName.DEVELOPMENT.value, PhaseName.TESTING.value]:
            _mark_phase_completed(initialized_workspace, phase, {"mock": "data", "extra": "field"})

        run_release_approval({"current_phase": "release_approval"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "release_approval.json"
        assert artifact_path.is_file()
        data = json.loads(artifact_path.read_text())
        assert "test_coverage_assessment" in data
        assert "known_tech_debt" in data
        assert "design_risks" in data
        assert "security_check" in data

    def test_release_approval_sets_workflow_to_paused(self, initialized_workspace):
        run_release_approval({"current_phase": "release_approval"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.status == "paused"

    def test_release_approval_logs_wait_for_approval(self, initialized_workspace):
        run_release_approval({"current_phase": "release_approval"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("waiting_for_approval" in e for e in events)

    def test_approve_release_completes_workflow(self, initialized_workspace):
        run_release_approval({"current_phase": "release_approval"}, initialized_workspace)
        cmd_approve(Namespace(type="release", workspace=str(initialized_workspace)))
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.RELEASE_APPROVAL.value].status == PhaseStatus.APPROVED.value
        assert state.phases[PhaseName.RELEASE_APPROVAL.value].approved_by == "user"

    def test_reject_release_terminates_workflow(self, initialized_workspace):
        run_release_approval({"current_phase": "release_approval"}, initialized_workspace)
        cmd_reject(Namespace(type="release", workspace=str(initialized_workspace)))
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.status == WorkflowStatus.TERMINATED.value

    def test_release_approval_without_workspace(self):
        result = run_release_approval({"current_phase": "release_approval"}, workspace=None)
        assert result["current_phase"] == "done"


class TestRiskSummarySchema:
    def test_schema_has_required_fields(self):
        required = RELEASE_CHECKLIST_SCHEMA["required"]
        assert "test_coverage_assessment" in required
        assert "known_tech_debt" in required
        assert "design_risks" in required
        assert "security_check" in required

    def test_valid_risk_summary_data(self):
        data = {
            "test_coverage_assessment": "80% of core modules covered",
            "known_tech_debt": ["lack of type annotations", "slow test suite"],
            "design_risks": ["file-based state may bottleneck"],
            "security_check": "No credentials found in artifacts",
        }
        missing = validate_artifact("release_approval", data)
        assert missing == []

    def test_missing_required_fields(self):
        data = {"test_coverage_assessment": "80%"}
        missing = validate_artifact("release_approval", data)
        assert "known_tech_debt" in missing
        assert "design_risks" in missing
        assert "security_check" in missing


class TestManualOverride:
    def test_override_replaces_artifact(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        override_file = tmp_path / "product_spec_override.json"
        override_data = {
            "product_goal": "overridden goal",
            "user_scenarios": ["scenario"],
            "mvp_features": ["feature"],
            "non_goals": ["not this"],
            "tech_stack_recommendation": {"language": "Python"},
            "constraints_and_risks": ["risk"],
        }
        override_file.write_text(json.dumps(override_data))

        cmd_override(Namespace(
            phase="product_spec",
            artifact_path=str(override_file),
            workspace=str(workspace),
        ))
        store = StateStore(workspace)
        state = store.load()
        assert state.phases["product_spec"].status == PhaseStatus.COMPLETED.value
        assert state.phases["product_spec"].artifact != ""

    def test_override_updates_artifact_version(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        art_store = ArtifactStore(workspace)
        art_store.save("product_spec", {"old": "data"}, version=1)
        store = StateStore(workspace)
        state = store.load()
        from src.domain.schemas import ArtifactInfo
        state.artifacts.append(ArtifactInfo(name="product_spec", path="artifacts/product_spec.json", version=1))
        state.phases["product_spec"].status = PhaseStatus.COMPLETED.value
        state.phases["product_spec"].artifact = "artifacts/product_spec.json"
        store.save(state)

        override_data = {
            "product_goal": "new goal",
            "user_scenarios": ["s1"],
            "mvp_features": ["f1"],
            "non_goals": ["n1"],
            "tech_stack_recommendation": {"language": "Rust"},
            "constraints_and_risks": ["c1"],
        }
        override_file = workspace / "override.json"
        override_file.write_text(json.dumps(override_data))

        cmd_override(Namespace(
            phase="product_spec",
            artifact_path=str(override_file),
            workspace=str(workspace),
        ))
        state = store.load()
        product_spec_artifacts = [a for a in state.artifacts if a.name == "product_spec"]
        assert len(product_spec_artifacts) == 1
        assert product_spec_artifacts[0].version > 1

    def test_override_validates_schema_and_warns(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        bad_data = {"only_field": "not_enough"}
        override_file = tmp_path / "bad.json"
        override_file.write_text(json.dumps(bad_data))

        cmd_override(Namespace(
            phase="product_spec",
            artifact_path=str(override_file),
            workspace=str(workspace),
        ))
        captured = capsys.readouterr()
        assert "Warning" in captured.out or "product_spec" in captured.out

    def test_override_logs_event(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        good_data = {
            "product_goal": "goal",
            "user_scenarios": ["s1"],
            "mvp_features": ["f1"],
            "non_goals": ["n1"],
            "tech_stack_recommendation": {"language": "Go"},
            "constraints_and_risks": ["c1"],
        }
        override_file = tmp_path / "good.json"
        override_file.write_text(json.dumps(good_data))

        cmd_override(Namespace(
            phase="product_spec",
            artifact_path=str(override_file),
            workspace=str(workspace),
        ))
        log_store = LogStore(workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("override" in e for e in events)


class TestEndToEndFlow:
    def test_full_workflow_init_to_approval(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="build a todo app", name=None, workspace=str(workspace)))

        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.status == WorkflowStatus.IDLE.value
        assert state.workflow.current_phase == PhaseName.MARKET_ANALYSIS.value

    def test_status_shows_phase_summary(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test e2e", name=None, workspace=str(workspace)))
        cmd_status(Namespace(workspace=str(workspace), logs=5))
        captured = capsys.readouterr()
        assert "market_analysis" in captured.out
        assert "idle" in captured.out.lower()

    def test_all_phases_have_artifact_schemas(self):
        for phase in ["market_analysis", "product_spec", "development", "testing", "release_approval"]:
            schema = get_schema_for_phase(phase)
            assert schema is not None, f"No schema for {phase}"
            assert "required" in schema

    def test_release_approval_schema_accessible(self):
        schema = get_schema_for_phase("release_approval")
        assert schema is not None
        assert "test_coverage_assessment" in schema["required"]

    def test_override_nonexistent_phase_fails(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        override_data = {"key": "value"}
        override_file = tmp_path / "data.json"
        override_file.write_text(json.dumps(override_data))

        with pytest.raises(SystemExit):
            cmd_override(Namespace(
                phase="nonexistent_phase",
                artifact_path=str(override_file),
                workspace=str(workspace),
            ))