"""Project approval phase — interrupt point for human decision on project viability."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.enums import PhaseName, PhaseStatus
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore


def run_project_approval(
    state: dict[str, Any],
    workspace: Path | None = None,
) -> dict[str, Any]:
    """Execute the project_approval phase.

    This phase pauses the workflow and waits for human approval.
    It does NOT call an agent — it is purely an interrupt point.

    Args:
        state: Current workflow state dict (from LangGraph).
        workspace: Project workspace directory (optional in mock mode).

    Returns:
        State dict advancing to product_spec if already approved,
        or staying at project_approval if pending.
    """
    if workspace is None:
        return {"current_phase": PhaseName.PRODUCT_SPEC.value}

    store = StateStore(workspace)
    log_store = LogStore(workspace)

    full_state = store.load()
    phase_key = PhaseName.PROJECT_APPROVAL.value
    phase = full_state.phases[phase_key]

    if phase.status == PhaseStatus.APPROVED.value:
        full_state.workflow.current_phase = PhaseName.PRODUCT_SPEC.value
        full_state.workflow.status = "running"
        full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
        log_store.append("info", f"{phase_key}_already_approved_proceeding")
        store.save(full_state)
        return {"current_phase": PhaseName.PRODUCT_SPEC.value}

    full_state.phases[phase_key].status = PhaseStatus.PENDING.value
    full_state.workflow.status = "paused"
    full_state.workflow.current_phase = phase_key
    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    log_store.append("info", f"{phase_key}_interrupt_waiting_for_approval")
    store.save(full_state)

    return {"current_phase": PhaseName.PRODUCT_SPEC.value}