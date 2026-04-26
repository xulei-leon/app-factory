"""Tests for US-M2-04/05/06: Market analysis, project approval, and product spec phases."""

import json
from pathlib import Path

import pytest

from src.domain.enums import PhaseName, PhaseStatus
from src.domain.schemas import State
from src.runtime.opencode_adapter import OpenCodeAdapter
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore
from src.workflow.phases.market_analysis import run_market_analysis
from src.workflow.phases.project_approval import run_project_approval
from src.workflow.phases.product_spec import run_product_spec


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


class TestMarketAnalysisPhase:
    def test_market_analysis_completes_successfully(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.MARKET_ANALYSIS.value].status == PhaseStatus.COMPLETED.value
        assert state.phases[PhaseName.MARKET_ANALYSIS.value].artifact != ""

    def test_market_analysis_creates_artifact_file(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "market_analysis.json"
        assert artifact_path.is_file()
        data = json.loads(artifact_path.read_text())
        assert "target_users" in data
        assert "opportunity_score" in data

    def test_market_analysis_advances_to_project_approval(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.PROJECT_APPROVAL.value

    def test_market_analysis_logs_events(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("market_analysis_started" in e for e in events)
        assert any("market_analysis_completed" in e for e in events)

    def test_market_analysis_artifact_has_required_fields(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "market_analysis.json"
        data = json.loads(artifact_path.read_text())
        for field in ["target_users", "competitors", "differentiation_opportunities", "risks", "opportunity_score"]:
            assert field in data

    def test_market_analysis_sets_workflow_to_paused(self, initialized_workspace):
        run_market_analysis({"current_phase": "market_analysis"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.status == "paused"


class TestProjectApprovalPhase:
    def test_project_approval_stays_paused_without_approval(self, initialized_workspace):
        run_project_approval({"current_phase": "project_approval"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.status == "paused"

    def test_project_approval_advances_when_approved(self, initialized_workspace):
        store = StateStore(initialized_workspace)
        state = store.load()
        state.phases[PhaseName.PROJECT_APPROVAL.value].status = PhaseStatus.APPROVED.value
        state.phases[PhaseName.PROJECT_APPROVAL.value].approved_by = "user"
        store.save(state)

        run_project_approval({"current_phase": "project_approval"}, initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.PRODUCT_SPEC.value

    def test_project_approval_logs_interrupt(self, initialized_workspace):
        run_project_approval({"current_phase": "project_approval"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("interrupt" in e or "waiting" in e for e in events)

    def test_project_approval_without_workspace_uses_default(self):
        result = run_project_approval({"current_phase": "project_approval"})
        assert result["current_phase"] == PhaseName.PRODUCT_SPEC.value


class TestProductSpecPhase:
    def test_product_spec_completes_successfully(self, initialized_workspace):
        run_product_spec({"current_phase": "product_spec"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.phases[PhaseName.PRODUCT_SPEC.value].status == PhaseStatus.COMPLETED.value

    def test_product_spec_creates_artifact_file(self, initialized_workspace):
        run_product_spec({"current_phase": "product_spec"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "product_spec.json"
        assert artifact_path.is_file()
        data = json.loads(artifact_path.read_text())
        assert "product_goal" in data
        assert "mvp_features" in data

    def test_product_spec_advances_to_development(self, initialized_workspace):
        run_product_spec({"current_phase": "product_spec"}, initialized_workspace)
        store = StateStore(initialized_workspace)
        state = store.load()
        assert state.workflow.current_phase == PhaseName.DEVELOPMENT.value

    def test_product_spec_logs_events(self, initialized_workspace):
        run_product_spec({"current_phase": "product_spec"}, initialized_workspace)
        log_store = LogStore(initialized_workspace)
        entries = log_store.read_lines(n=20)
        events = [e.event for e in entries]
        assert any("product_spec_started" in e for e in events)
        assert any("product_spec_completed" in e for e in events)

    def test_product_spec_has_required_fields(self, initialized_workspace):
        run_product_spec({"current_phase": "product_spec"}, initialized_workspace)
        artifact_path = initialized_workspace / "artifacts" / "product_spec.json"
        data = json.loads(artifact_path.read_text())
        for field in ["product_goal", "user_scenarios", "mvp_features", "non_goals", "tech_stack_recommendation", "constraints_and_risks"]:
            assert field in data