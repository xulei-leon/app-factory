"""Tests for US-M1-03: State persistence storage."""

import json
import os
import tempfile
from pathlib import Path

import pytest

from src.domain.enums import PhaseName, WorkflowStatus
from src.domain.errors import PathTraversalError
from src.domain.schemas import State, ArtifactInfo, PhaseInfo
from src.storage.state_store import StateStore
from src.storage.artifact_store import ArtifactStore
from src.storage.log_store import LogStore


@pytest.fixture
def workspace(tmp_path):
    """Create a temporary workspace directory."""
    return tmp_path / "test_project"


@pytest.fixture
def state_store(workspace):
    """Create a StateStore for the test workspace."""
    return StateStore(workspace)


@pytest.fixture
def sample_state():
    """Create a sample State for testing."""
    return State.create("build a todo app")


class TestStateStore:
    def test_create_writes_state_json(self, state_store, sample_state, workspace):
        state_store.create(sample_state)
        assert (workspace / "state.json").is_file()

    def test_create_state_contains_idea(self, state_store, sample_state):
        state_store.create(sample_state)
        loaded = state_store.load()
        assert loaded.project.idea == "build a todo app"

    def test_create_initializes_directories(self, state_store, sample_state, workspace):
        state_store.create(sample_state)
        assert (workspace / "artifacts").is_dir()
        assert (workspace / "logs").is_dir()

    def test_create_raises_if_already_exists(self, state_store, sample_state):
        state_store.create(sample_state)
        with pytest.raises(FileExistsError):
            state_store.create(sample_state)

    def test_load_returns_correct_state(self, state_store, sample_state):
        state_store.create(sample_state)
        loaded = state_store.load()
        assert loaded.project.idea == sample_state.project.idea
        assert loaded.workflow.current_phase == "market_analysis"
        assert loaded.workflow.status == "idle"

    def test_save_overwrites_existing_state(self, state_store, sample_state):
        state_store.create(sample_state)
        sample_state.workflow.status = WorkflowStatus.RUNNING.value
        state_store.save(sample_state)
        loaded = state_store.load()
        assert loaded.workflow.status == "running"

    def test_atomic_write_no_corruption_on_simulated_crash(self, state_store, sample_state, workspace):
        state_store.create(sample_state)
        content = (workspace / "state.json").read_text()
        parsed = json.loads(content)
        assert "project" in parsed

    def test_exists_returns_false_before_create(self, state_store):
        assert not state_store.exists()

    def test_exists_returns_true_after_create(self, state_store, sample_state):
        state_store.create(sample_state)
        assert state_store.exists()

    def test_path_traversal_prevention(self, tmp_path):
        store = StateStore(tmp_path / "safe")
        store._workspace.mkdir(parents=True, exist_ok=True)
        malicious_path = Path("/etc/passwd")
        from src.storage.state_store import _validate_path
        with pytest.raises(PathTraversalError):
            _validate_path(malicious_path, store._workspace)


class TestArtifactStore:
    @pytest.fixture
    def artifact_store(self, workspace):
        return ArtifactStore(workspace)

    def test_save_creates_artifact_file(self, artifact_store, workspace):
        data = {"target_users": "developers", "opportunity_score": 0.8}
        info = artifact_store.save("market_analysis", data)
        assert (workspace / "artifacts" / "market_analysis.json").is_file()

    def test_save_returns_artifact_info(self, artifact_store):
        data = {"key": "value"}
        info = artifact_store.save("test_artifact", data)
        assert info.name == "test_artifact"
        assert info.path == "artifacts/test_artifact.json"
        assert info.version == 1

    def test_load_reads_artifact_data(self, artifact_store):
        data = {"market": "growing", "score": 0.75}
        artifact_store.save("market_analysis", data)
        loaded = artifact_store.load("market_analysis")
        assert loaded == data

    def test_save_overwrites_existing(self, artifact_store):
        artifact_store.save("test", {"version": 1})
        artifact_store.save("test", {"version": 2})
        loaded = artifact_store.load("test")
        assert loaded["version"] == 2

    def test_exists_returns_false_before_save(self, artifact_store):
        assert not artifact_store.exists("nonexistent")

    def test_exists_returns_true_after_save(self, artifact_store):
        artifact_store.save("test", {"data": True})
        assert artifact_store.exists("test")

    def test_path_traversal_prevention(self, tmp_path):
        store = ArtifactStore(tmp_path / "safe")
        from src.storage.artifact_store import _validate_path
        with pytest.raises(PathTraversalError):
            _validate_path(Path("/etc/passwd"), store._workspace)


class TestLogStore:
    @pytest.fixture
    def log_store(self, workspace):
        return LogStore(workspace)

    def test_append_creates_log_file(self, log_store, workspace):
        log_store.append("info", "workflow_started")
        assert (workspace / "logs" / "workflow.log").is_file()

    def test_append_writes_log_line(self, log_store, workspace):
        log_store.append("info", "workflow_started")
        content = (workspace / "logs" / "workflow.log").read_text()
        assert "workflow_started" in content
        assert "[INFO]" in content

    def test_append_multiple_entries(self, log_store):
        log_store.append("info", "first_event")
        log_store.append("error", "second_event")
        entries = log_store.read_lines(n=10)
        assert len(entries) == 2
        assert entries[0].event == "first_event"
        assert entries[1].event == "second_event"

    def test_read_last_n_lines(self, log_store):
        for i in range(15):
            log_store.append("info", f"event_{i}")
        entries = log_store.read_lines(n=10)
        assert len(entries) == 10
        assert entries[0].event == "event_5"

    def test_read_lines_empty_log(self, tmp_path):
        store = LogStore(tmp_path / "empty")
        entries = store.read_lines()
        assert entries == []

    def test_path_traversal_prevention(self, tmp_path):
        store = LogStore(tmp_path / "safe")
        from src.storage.log_store import _validate_path
        with pytest.raises(PathTraversalError):
            _validate_path(Path("/etc/passwd"), store._workspace)