"""Tests for M3: Dev & Test Loop — US-M3-01 through US-M3-06."""

import json
from pathlib import Path

import pytest

from src.cli.commands import cmd_init, cmd_retry, cmd_override
from src.domain.enums import PhaseName, PhaseStatus, WorkflowStatus
from src.domain.schemas import State, ArtifactInfo
from src.domain.schemas_artifacts import validate_artifact, ValidationError, validate_artifact_strict
from src.storage.artifact_store import ArtifactStore
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore
from src.runtime.opencode_adapter import OpenCodeAdapter, AgentResult, AgentTask
from src.workflow.phases.development import run_development
from src.workflow.phases.testing import run_testing


class FailingAdapter(OpenCodeAdapter):
    """Adapter that always returns failure for testing phase."""
    def execute(self, task: AgentTask) -> AgentResult:
        if task.phase == "testing":
            return AgentResult(error="Simulated test failure")
        return super().execute(task)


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
    return state


class TestDevelopmentPhase:
    def test_development_completes_and_creates_artifact(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.DEVELOPMENT.value].status == PhaseStatus.COMPLETED.value
        assert state.phases[PhaseName.DEVELOPMENT.value].artifact != ""

    def test_development_artifact_has_required_fields(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "development.json"
        data = json.loads(artifact_path.read_text())
        assert "files_created" in data
        assert "key_decisions" in data
        assert "development_report" in data

    def test_development_advances_to_testing(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.TESTING.value

    def test_development_reads_product_spec(self, initialized_workspace):
        _mark_phase_completed(initialized_workspace, PhaseName.PRODUCT_SPEC.value, {
            "product_goal": "test goal",
            "user_scenarios": ["scenario 1"],
            "mvp_features": ["feature 1"],
            "non_goals": ["not this"],
            "tech_stack_recommendation": {"language": "Python"},
            "constraints_and_risks": ["risk 1"],
        })
        run_development({"current_phase": "development"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.DEVELOPMENT.value].status == PhaseStatus.COMPLETED.value

    def test_development_logs_events(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("development_started" in e for e in events)

    def test_development_without_workspace_returns_next_phase(self):
        result = run_development({"current_phase": "development"}, workspace=None)
        assert result["current_phase"] == PhaseName.TESTING.value


class TestTestingPhase:
    def test_testing_completes_and_creates_artifact(self, initialized_workspace):
        _mark_phase_completed(initialized_workspace, PhaseName.DEVELOPMENT.value, {
            "files_created": ["main.py"],
            "key_decisions": ["used Python"],
            "development_report": "created project",
        })
        run_testing({"current_phase": "testing"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.TESTING.value].status == PhaseStatus.COMPLETED.value

    def test_testing_artifact_has_required_fields(self, initialized_workspace):
        _mark_phase_completed(initialized_workspace, PhaseName.DEVELOPMENT.value, {
            "files_created": ["main.py"],
            "key_decisions": ["used Python"],
            "development_report": "created project",
        })
        run_testing({"current_phase": "testing"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "testing.json"
        data = json.loads(artifact_path.read_text())
        assert "total_tests" in data
        assert "tests_passed" in data
        assert "tests_failed" in data

    def test_testing_advances_to_release_approval_on_pass(self, initialized_workspace):
        _mark_phase_completed(initialized_workspace, PhaseName.DEVELOPMENT.value, {
            "files_created": ["main.py"], "key_decisions": [], "development_report": "done",
        })
        run_testing({"current_phase": "testing"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.RELEASE_APPROVAL.value

    def test_testing_defaults_to_development_on_mock_failure(self, initialized_workspace):
        failing = FailingAdapter()
        run_testing({"current_phase": "testing"}, initialized_workspace, adapter=failing, max_retries=3)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.DEVELOPMENT.value

    def test_testing_loopback_increments_retry_count(self, initialized_workspace):
        failing = FailingAdapter()
        run_testing({"current_phase": "testing"}, initialized_workspace, adapter=failing, max_retries=10)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.retry_counts.get(PhaseName.TESTING.value, 0) >= 1

    def test_testing_max_retries_pauses_workflow(self, initialized_workspace):
        failing = FailingAdapter()
        store = StateStore(initialized_workspace)
        state = store.load()
        state.workflow.retry_counts[PhaseName.TESTING.value] = 2
        store.save(state)
        run_testing({"current_phase": "testing"}, initialized_workspace, adapter=failing, max_retries=3)
        state = store.load()
        assert state.workflow.status == "paused"


class TestDevTestLoopback:
    def test_testing_failure_loops_back_to_development(self, initialized_workspace):
        failing = FailingAdapter()
        store = StateStore(initialized_workspace)
        state = store.load()
        state.workflow.retry_counts[PhaseName.TESTING.value] = 0
        store.save(state)
        run_testing({"current_phase": "testing"}, initialized_workspace, adapter=failing, max_retries=3)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.DEVELOPMENT.value

    def test_retry_count_increments_each_loopback(self, initialized_workspace):
        failing = FailingAdapter()
        store = StateStore(initialized_workspace)
        state = store.load()
        initial = state.workflow.retry_counts.get(PhaseName.TESTING.value, 0)
        run_testing({"current_phase": "testing"}, initialized_workspace, adapter=failing, max_retries=10)
        state = store.load()
        assert state.workflow.retry_counts[PhaseName.TESTING.value] > initial


class TestManualRetry:
    def test_retry_resets_phase_to_pending(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.phases[PhaseName.MARKET_ANALYSIS.value].status = PhaseStatus.FAILED.value
        store.save(state)

        cmd_retry(Namespace(phase=PhaseName.MARKET_ANALYSIS.value, workspace=str(workspace)))
        state = store.load()
        assert state.phases[PhaseName.MARKET_ANALYSIS.value].status == PhaseStatus.PENDING.value

    def test_retry_increments_retry_count(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        cmd_retry(Namespace(phase=PhaseName.DEVELOPMENT.value, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.retry_counts.get(PhaseName.DEVELOPMENT.value, 0) >= 1

    def test_retry_warns_on_completed_phase(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        cmd_retry(Namespace(phase=PhaseName.MARKET_ANALYSIS.value, workspace=str(workspace)))
        captured = capsys.readouterr()
        assert "Warning" in captured.out or "pending" in captured.out.lower()

    def test_retry_does_not_clear_artifacts(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        art_store = ArtifactStore(workspace)
        info = art_store.save("market_analysis", {"data": "test"}, version=1)
        state.artifacts.append(info)
        state.phases[PhaseName.MARKET_ANALYSIS.value].status = PhaseStatus.COMPLETED.value
        state.phases[PhaseName.MARKET_ANALYSIS.value].artifact = info.path
        store.save(state)

        cmd_retry(Namespace(phase=PhaseName.MARKET_ANALYSIS.value, workspace=str(workspace)))
        state = store.load()
        assert any(a.name == "market_analysis" for a in state.artifacts)


class TestLoggingObservability:
    def test_phase_started_logged(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("development_started" in e for e in events)

    def test_phase_completed_logged(self, initialized_workspace):
        run_development({"current_phase": "development"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("development_completed" in e for e in events)


class TestOutputValidation:
    def test_valid_artifact_passes_validation(self):
        data = {
            "files_created": ["main.py"],
            "key_decisions": ["choice A"],
            "development_report": "report text",
        }
        missing = validate_artifact("development", data)
        assert missing == []

    def test_invalid_artifact_fails_validation(self):
        data = {"files_created": ["main.py"]}
        missing = validate_artifact("development", data)
        assert "key_decisions" in missing
        assert "development_report" in missing

    def test_strict_validation_raises_on_missing(self):
        data = {"files_created": ["main.py"]}
        with pytest.raises(ValidationError):
            validate_artifact_strict("development", data)

    def test_testing_artifact_validation(self):
        data = {"total_tests": 10, "tests_passed": 8, "tests_failed": 2}
        missing = validate_artifact("testing", data)
        assert missing == []

    def test_testing_missing_fields(self):
        data = {"total_tests": 10}
        missing = validate_artifact("testing", data)
        assert "tests_passed" in missing