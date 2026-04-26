"""Tests for US-M1-07: CLI run workflow and US-M1-08: CLI resume interrupt."""

from pathlib import Path

import pytest

from src.cli.commands import cmd_init, cmd_run, cmd_resume, cmd_approve, cmd_reject
from src.domain.enums import PhaseName, PhaseStatus, WorkflowStatus
from src.storage.state_store import StateStore
from src.storage.log_store import LogStore


class Namespace:
    """Simple namespace for argparse args."""
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class TestCmdRun:
    def test_run_from_init_completes_workflow(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="build a todo app", name=None, workspace=str(workspace)))
        cmd_run(Namespace(workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.status == WorkflowStatus.COMPLETED.value

    def test_run_sets_current_phase_to_done(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        cmd_run(Namespace(workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.current_phase == "done"

    def test_run_updates_all_phases_to_completed(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        cmd_run(Namespace(workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        for phase_name in PhaseName:
            assert state.phases[phase_name.value].status == PhaseStatus.COMPLETED.value

    def test_run_without_init_shows_error(self, tmp_path, capsys):
        workspace = tmp_path / "empty_project"
        with pytest.raises(SystemExit):
            cmd_run(Namespace(workspace=str(workspace)))

    def test_run_logs_event(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        cmd_run(Namespace(workspace=str(workspace)))
        log_store = LogStore(workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert "workflow_run_started" in events

    def test_run_from_current_phase_when_already_idle(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.status == WorkflowStatus.IDLE.value
        cmd_run(Namespace(workspace=str(workspace)))
        state = store.load()
        assert state.workflow.status == WorkflowStatus.COMPLETED.value


class TestCmdResume:
    def test_resume_from_paused_state(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.workflow.status = WorkflowStatus.PAUSED.value
        state.workflow.current_phase = PhaseName.PRODUCT_SPEC.value
        store.save(state)

        cmd_resume(Namespace(workspace=str(workspace)))
        state = store.load()
        assert state.workflow.status == WorkflowStatus.COMPLETED.value

    def test_resume_from_failed_state(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.workflow.status = WorkflowStatus.FAILED.value
        store.save(state)

        cmd_resume(Namespace(workspace=str(workspace)))
        state = store.load()
        assert state.workflow.status == WorkflowStatus.COMPLETED.value

    def test_resume_from_running_state_shows_message(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.workflow.status = WorkflowStatus.RUNNING.value
        store.save(state)

        with pytest.raises(SystemExit) as exc_info:
            cmd_resume(Namespace(workspace=str(workspace)))
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "already running" in captured.out.lower()

    def test_resume_from_completed_state_shows_message(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        cmd_run(Namespace(workspace=str(workspace)))

        with pytest.raises(SystemExit) as exc_info:
            cmd_resume(Namespace(workspace=str(workspace)))
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "already completed" in captured.out.lower()

    def test_resume_logs_event(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.workflow.status = WorkflowStatus.PAUSED.value
        store.save(state)

        cmd_resume(Namespace(workspace=str(workspace)))
        log_store = LogStore(workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("resumed" in e for e in events)

    def test_resume_saves_state_correctly(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test idea", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        state.workflow.status = WorkflowStatus.PAUSED.value
        state.workflow.current_phase = PhaseName.PRODUCT_SPEC.value
        store.save(state)

        cmd_resume(Namespace(workspace=str(workspace)))
        state = store.load()
        assert state.workflow.current_phase == "done"

    def test_resume_without_init_shows_error(self, tmp_path):
        workspace = tmp_path / "empty"
        with pytest.raises(SystemExit):
            cmd_resume(Namespace(workspace=str(workspace)))


class TestCmdApprove:
    def test_approve_project(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        phase = state.phases[PhaseName.PROJECT_APPROVAL.value]
        phase.status = PhaseStatus.PENDING.value
        state.phases[PhaseName.PROJECT_APPROVAL.value] = phase
        store.save(state)

        cmd_approve(Namespace(type="project", workspace=str(workspace)))
        state = store.load()
        assert state.phases[PhaseName.PROJECT_APPROVAL.value].status == PhaseStatus.APPROVED.value
        assert state.phases[PhaseName.PROJECT_APPROVAL.value].approved_by == "user"

    def test_approve_release(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        phase = state.phases[PhaseName.RELEASE_APPROVAL.value]
        phase.status = PhaseStatus.PENDING.value
        state.phases[PhaseName.RELEASE_APPROVAL.value] = phase
        store.save(state)

        cmd_approve(Namespace(type="release", workspace=str(workspace)))
        state = store.load()
        assert state.phases[PhaseName.RELEASE_APPROVAL.value].status == PhaseStatus.APPROVED.value


class TestCmdReject:
    def test_reject_project_terminates_workflow(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        cmd_reject(Namespace(type="project", workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.phases[PhaseName.PROJECT_APPROVAL.value].status == PhaseStatus.REJECTED.value
        assert state.workflow.status == WorkflowStatus.TERMINATED.value

    def test_reject_release_terminates_workflow(self, tmp_path):
        workspace = tmp_path / "project"
        cmd_init(Namespace(idea="test", name=None, workspace=str(workspace)))

        cmd_reject(Namespace(type="release", workspace=str(workspace)))
        store = StateStore(workspace)
        state = store.load()
        assert state.phases[PhaseName.RELEASE_APPROVAL.value].status == PhaseStatus.REJECTED.value
        assert state.workflow.status == WorkflowStatus.TERMINATED.value