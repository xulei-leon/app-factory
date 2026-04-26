"""Tests for US-M1-04: CLI init project command and US-M1-05: CLI status command."""

import json
from pathlib import Path

import pytest

from src.cli.commands import cmd_init, cmd_status
from src.domain.enums import PhaseName, WorkflowStatus
from src.storage.state_store import StateStore


class Namespace:
    """Simple namespace for argparse args."""
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class TestCmdInit:
    def test_init_creates_state_json(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        assert (workspace / "state.json").is_file()

    def test_init_state_contains_idea(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        assert state.project.idea == "build a todo app"

    def test_init_creates_artifacts_and_logs_dirs(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        assert (workspace / "artifacts").is_dir()
        assert (workspace / "logs").is_dir()

    def test_init_sets_current_phase_to_market_analysis(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.MARKET_ANALYSIS.value

    def test_init_sets_workflow_status_to_idle(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        assert state.workflow.status == WorkflowStatus.IDLE.value

    def test_init_duplicate_raises_error(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="build a todo app", name=None, workspace=str(workspace))
        cmd_init(args)
        with pytest.raises(SystemExit):
            cmd_init(args)

    def test_init_with_custom_name(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="my idea", name="MyProject", workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        assert state.project.name == "MyProject"

    def test_init_initializes_all_phases_as_pending(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="test", name=None, workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        for phase_name in PhaseName:
            assert state.phases[phase_name.value].status == "pending"

    def test_init_logs_initialization_event(self, tmp_path):
        workspace = tmp_path / "project"
        args = Namespace(idea="test", name=None, workspace=str(workspace))
        cmd_init(args)
        store = StateStore(workspace)
        state = store.load()
        assert len(state.logs) >= 1
        assert state.logs[0].event == "project_initialized"


class TestCmdStatus:
    def test_status_shows_current_phase(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        args = Namespace(idea="test idea", name=None, workspace=str(workspace))
        cmd_init(args)
        args_status = Namespace(workspace=str(workspace), logs=10)
        cmd_status(args_status)
        captured = capsys.readouterr()
        assert "market_analysis" in captured.out

    def test_status_shows_workflow_status(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        args = Namespace(idea="test idea", name=None, workspace=str(workspace))
        cmd_init(args)
        args_status = Namespace(workspace=str(workspace), logs=10)
        cmd_status(args_status)
        captured = capsys.readouterr()
        assert "idle" in captured.out.lower()

    def test_status_shows_phase_summary(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        args = Namespace(idea="test idea", name=None, workspace=str(workspace))
        cmd_init(args)
        args_status = Namespace(workspace=str(workspace), logs=10)
        cmd_status(args_status)
        captured = capsys.readouterr()
        for phase in PhaseName:
            assert phase.value in captured.out

    def test_status_no_state_shows_error(self, tmp_path, capsys):
        workspace = tmp_path / "empty_project"
        args_status = Namespace(workspace=str(workspace), logs=10)
        with pytest.raises(SystemExit):
            cmd_status(args_status)

    def test_status_shows_recent_logs(self, tmp_path, capsys):
        workspace = tmp_path / "project"
        args = Namespace(idea="test idea", name=None, workspace=str(workspace))
        cmd_init(args)
        args_status = Namespace(workspace=str(workspace), logs=10)
        cmd_status(args_status)
        captured = capsys.readouterr()
        assert "project_initialized" in captured.out or "Recent logs" in captured.out