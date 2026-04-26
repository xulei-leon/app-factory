"""Release approval phase — interrupt point with risk summary for human decision."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.domain.enums import PhaseName, PhaseStatus
from src.domain.schemas_artifacts import validate_artifact_strict, ValidationError
from src.runtime.opencode_adapter import OpenCodeAdapter, AgentTask
from src.storage.artifact_store import ArtifactStore
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore


def run_release_approval(
    state: dict[str, Any],
    workspace: Path | str | None = None,
    adapter: OpenCodeAdapter | None = None,
) -> dict[str, Any]:
    """Execute the release_approval phase (interrupt point).

    Generates a risk summary and pauses the workflow for human approval.

    Args:
        state: Current workflow state dict.
        workspace: Project workspace directory.
        adapter: Optional OpenCodeAdapter instance.

    Returns:
        Updated state dict advancing to done.
    """
    if workspace is None:
        return {"current_phase": "done"}

    workspace = Path(workspace) if isinstance(workspace, str) else workspace
    store = StateStore(workspace)
    log_store = LogStore(workspace)
    artifact_store = ArtifactStore(workspace)
    runtime = adapter or OpenCodeAdapter()

    full_state = store.load()
    phase_key = PhaseName.RELEASE_APPROVAL.value

    full_state.phases[phase_key].status = PhaseStatus.RUNNING.value
    full_state.workflow.status = "running"
    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    log_store.append("info", f"{phase_key}_started")
    store.save(full_state)

    artifacts_context: dict[str, Any] = {}
    for phase_name in [PhaseName.MARKET_ANALYSIS.value, PhaseName.PRODUCT_SPEC.value,
                        PhaseName.DEVELOPMENT.value, PhaseName.TESTING.value]:
        phase_state = full_state.phases.get(phase_name)
        if phase_state and phase_state.artifact:
            try:
                artifacts_context[phase_name] = artifact_store.load(phase_name)
            except Exception:
                log_store.append("warning", f"{phase_key}_{phase_name}_artifact_not_found")

    task = AgentTask(
        phase=phase_key,
        idea=full_state.project.idea,
        artifacts=artifacts_context,
        output_format="json",
    )

    result = runtime.execute(task)

    if result.success:
        data = result.result
        try:
            validate_artifact_strict(phase_key, data)
            existing_version = 0
            for a in full_state.artifacts:
                if a.name == phase_key:
                    existing_version = max(existing_version, a.version)
            info = artifact_store.save(phase_key, data, version=existing_version + 1)
            full_state.phases[phase_key].status = PhaseStatus.PENDING.value
            full_state.phases[phase_key].artifact = info.path
            full_state.artifacts = [a for a in full_state.artifacts if a.name != phase_key]
            full_state.artifacts.append(info)
            log_store.append("info", f"{phase_key}_risk_summary_generated")
        except ValidationError as e:
            full_state.phases[phase_key].status = PhaseStatus.FAILED.value
            log_store.append("error", f"{phase_key}_validation_failed: {e}")
    else:
        full_state.phases[phase_key].status = PhaseStatus.FAILED.value
        log_store.append("error", f"{phase_key}_failed: {result.error}")

    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    full_state.workflow.status = "paused"
    full_state.workflow.current_phase = phase_key
    log_store.append("info", f"{phase_key}_waiting_for_approval")
    store.save(full_state)

    return {"current_phase": "done"}