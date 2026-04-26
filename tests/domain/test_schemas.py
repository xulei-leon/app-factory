"""Tests for US-M1-02: State domain model definition."""

import json
import pytest

from src.domain.enums import PhaseName, WorkflowStatus, PhaseStatus
from src.domain.schemas import (
    ProjectInfo,
    WorkflowState,
    PhaseInfo,
    ArtifactInfo,
    LogEntry,
    State,
)


class TestPhaseNameEnum:
    def test_contains_six_phases(self):
        assert len(PhaseName) == 6

    def test_phase_values(self):
        expected = [
            "market_analysis",
            "project_approval",
            "product_spec",
            "development",
            "testing",
            "release_approval",
        ]
        actual = [p.value for p in PhaseName]
        assert actual == expected

    def test_string_comparison(self):
        assert PhaseName.MARKET_ANALYSIS == "market_analysis"
        assert PhaseName.PROJECT_APPROVAL == "project_approval"


class TestWorkflowStatusEnum:
    def test_contains_required_statuses(self):
        values = [s.value for s in WorkflowStatus]
        for required in ["idle", "running", "paused", "completed", "failed"]:
            assert required in values

    def test_extra_terminated_status(self):
        assert WorkflowStatus.TERMINATED.value == "terminated"


class TestPhaseStatusEnum:
    def test_contains_required_statuses(self):
        values = [s.value for s in PhaseStatus]
        for required in ["pending", "running", "completed", "failed", "approved", "rejected"]:
            assert required in values


class TestProjectInfo:
    def test_create_generates_fields(self):
        info = ProjectInfo.create("build a todo app")
        assert info.idea == "build a todo app"
        assert info.id.startswith("proj_")
        assert info.created_at != ""

    def test_create_with_custom_name(self):
        info = ProjectInfo.create("build a todo app", name="TodoApp")
        assert info.name == "TodoApp"

    def test_create_default_name_from_idea(self):
        info = ProjectInfo.create("a" * 100)
        assert len(info.name) == 50

    def test_to_dict_and_from_dict(self):
        info = ProjectInfo.create("test idea")
        d = info.to_dict()
        restored = ProjectInfo.from_dict(d)
        assert restored == info

    def test_json_round_trip(self):
        info = ProjectInfo.create("test idea")
        d = info.to_dict()
        json_str = json.dumps(d)
        restored = ProjectInfo.from_dict(json.loads(json_str))
        assert restored == info


class TestWorkflowState:
    def test_create_initial_state(self):
        ws = WorkflowState.create()
        assert ws.current_phase == "market_analysis"
        assert ws.status == "idle"
        assert ws.retry_counts == {}

    def test_to_dict_and_from_dict(self):
        ws = WorkflowState.create()
        d = ws.to_dict()
        restored = WorkflowState.from_dict(d)
        assert restored == ws


class TestPhaseInfo:
    def test_default_values(self):
        pi = PhaseInfo()
        assert pi.status == "pending"
        assert pi.artifact == ""
        assert pi.approved_by == ""

    def test_to_dict_and_from_dict(self):
        pi = PhaseInfo(status="completed", artifact="artifacts/test.json")
        d = pi.to_dict()
        restored = PhaseInfo.from_dict(d)
        assert restored == pi


class TestArtifactInfo:
    def test_create_with_defaults(self):
        ai = ArtifactInfo(name="market_analysis", path="artifacts/market_analysis.json")
        assert ai.version == 1

    def test_to_dict_and_from_dict(self):
        ai = ArtifactInfo(name="test", path="artifacts/test.json", version=3)
        d = ai.to_dict()
        restored = ArtifactInfo.from_dict(d)
        assert restored == ai


class TestLogEntry:
    def test_to_dict_and_from_dict(self):
        entry = LogEntry(timestamp="2026-01-01T00:00:00Z", level="info", event="started")
        d = entry.to_dict()
        restored = LogEntry.from_dict(d)
        assert restored == entry


class TestState:
    def test_create_initial_state(self):
        state = State.create("build a todo app")
        assert state.project.idea == "build a todo app"
        assert state.workflow.current_phase == "market_analysis"
        assert state.workflow.status == "idle"
        assert len(state.phases) == 6
        assert PhaseName.MARKET_ANALYSIS.value in state.phases
        assert PhaseName.RELEASE_APPROVAL.value in state.phases

    def test_all_phases_initialized_as_pending(self):
        state = State.create("test idea")
        for phase_name, phase_info in state.phases.items():
            assert phase_info.status == "pending", f"{phase_name} should be pending"

    def test_to_json_and_from_json_round_trip(self):
        state = State.create("test round trip")
        json_str = state.to_json()
        restored = State.from_json(json_str)
        assert restored.project.idea == state.project.idea
        assert restored.workflow.current_phase == state.workflow.current_phase
        assert restored.workflow.status == state.workflow.status
        assert set(restored.phases.keys()) == set(state.phases.keys())

    def test_to_dict_and_from_dict_round_trip(self):
        state = State.create("test dict round trip")
        d = state.to_dict()
        restored = State.from_dict(d)
        assert restored.project.idea == state.project.idea
        assert restored.workflow.current_phase == state.workflow.current_phase

    def test_state_with_artifacts_and_logs(self):
        state = State.create("test with data")
        state.artifacts.append(
            ArtifactInfo(name="market_analysis", path="artifacts/market_analysis.json", version=1)
        )
        state.logs.append(
            LogEntry(timestamp="2026-01-01T00:00:00Z", level="info", event="workflow_started")
        )
        json_str = state.to_json()
        restored = State.from_json(json_str)
        assert len(restored.artifacts) == 1
        assert restored.artifacts[0].name == "market_analysis"
        assert len(restored.logs) == 1
        assert restored.logs[0].event == "workflow_started"

    def test_state_json_is_valid_json(self):
        state = State.create("validate json")
        json_str = state.to_json()
        parsed = json.loads(json_str)
        assert "project" in parsed
        assert "workflow" in parsed
        assert "phases" in parsed
        assert "artifacts" in parsed
        assert "logs" in parsed