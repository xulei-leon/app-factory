"""Testing phase — calls tester agent, loops back to development on failure."""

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

DEFAULT_MAX_RETRIES = 3


def run_testing(
    state: dict[str, Any],
    workspace: Path | str | None = None,
    adapter: OpenCodeAdapter | None = None,
    max_retries: int = DEFAULT_MAX_RETRIES,
) -> dict[str, Any]:
    """Execute the testing phase.

    When tests fail, sets current_phase back to development for loopback.
    When retry count exceeds max_retries, pauses for human intervention.

    Args:
        state: Current workflow state dict.
        workspace: Project workspace directory.
        adapter: Optional OpenCodeAdapter instance.
        max_retries: Maximum number of dev-test loopback attempts.

    Returns:
        Updated state dict with current_phase set appropriately.
    """
    if workspace is None:
        return {"current_phase": PhaseName.RELEASE_APPROVAL.value}

    workspace = Path(workspace) if isinstance(workspace, str) else workspace
    store = StateStore(workspace)
    log_store = LogStore(workspace)
    artifact_store = ArtifactStore(workspace)
    runtime = adapter or OpenCodeAdapter()

    full_state = store.load()
    phase_key = PhaseName.TESTING.value

    full_state.phases[phase_key].status = PhaseStatus.RUNNING.value
    full_state.workflow.status = "running"
    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    log_store.append("info", f"{phase_key}_started")
    store.save(full_state)

    dev_data: dict[str, Any] = {}
    dev_phase = full_state.phases.get(PhaseName.DEVELOPMENT.value)
    if dev_phase and dev_phase.artifact:
        try:
            dev_data = artifact_store.load(PhaseName.DEVELOPMENT.value)
        except Exception:
            log_store.append("warning", f"{phase_key}_development_artifact_not_found")

    ps_data: dict[str, Any] = {}
    ps_phase = full_state.phases.get(PhaseName.PRODUCT_SPEC.value)
    if ps_phase and ps_phase.artifact:
        try:
            ps_data = artifact_store.load(PhaseName.PRODUCT_SPEC.value)
        except Exception:
            log_store.append("warning", f"{phase_key}_product_spec_artifact_not_found")

    task = AgentTask(
        phase=phase_key,
        idea=full_state.project.idea,
        artifacts={"product_spec": ps_data, "development": dev_data},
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
            full_state.phases[phase_key].status = PhaseStatus.COMPLETED.value
            full_state.phases[phase_key].artifact = info.path
            full_state.artifacts = [a for a in full_state.artifacts if a.name != phase_key]
            full_state.artifacts.append(info)
            full_state.workflow.current_phase = PhaseName.RELEASE_APPROVAL.value
            log_store.append("info", f"{phase_key}_completed")
        except ValidationError as e:
            full_state.phases[phase_key].status = PhaseStatus.FAILED.value
            log_store.append("error", f"{phase_key}_validation_failed: {e}")
            full_state.workflow.current_phase = PhaseName.DEVELOPMENT.value
    else:
        full_state.phases[phase_key].status = PhaseStatus.FAILED.value
        log_store.append("error", f"{phase_key}_failed: {result.error}")

        retry_count = full_state.workflow.retry_counts.get(phase_key, 0) + 1
        full_state.workflow.retry_counts[phase_key] = retry_count
        log_store.append("info", f"loop_back_from_{phase_key}_to_{PhaseName.DEVELOPMENT.value}_retry_{retry_count}")

        if retry_count >= max_retries:
            full_state.workflow.status = "paused"
            full_state.workflow.current_phase = PhaseName.DEVELOPMENT.value
            log_store.append("warning", f"{phase_key}_max_retries_reached_pausing_for_human_intervention")
        else:
            full_state.workflow.current_phase = PhaseName.DEVELOPMENT.value

    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    store.save(full_state)

    if full_state.phases[phase_key].status == PhaseStatus.COMPLETED.value:
        return {"current_phase": PhaseName.RELEASE_APPROVAL.value}
    else:
        return {"current_phase": PhaseName.DEVELOPMENT.value}