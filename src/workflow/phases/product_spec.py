"""Product spec phase — calls spec_writer agent via the OpenCode adapter."""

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


MAX_RETRIES = 3


def run_product_spec(
    state: dict[str, Any],
    workspace: Path | str | None = None,
    adapter: OpenCodeAdapter | None = None,
) -> dict[str, Any]:
    """Execute the product_spec phase.

    Args:
        state: Current workflow state dict.
        workspace: Project workspace directory.
        adapter: Optional OpenCodeAdapter instance.

    Returns:
        Updated state dict with current_phase advanced.
    """
    if workspace is None:
        return {"current_phase": PhaseName.DEVELOPMENT.value}

    workspace = Path(workspace) if isinstance(workspace, str) else workspace
    store = StateStore(workspace)
    log_store = LogStore(workspace)
    artifact_store = ArtifactStore(workspace)
    runtime = adapter or OpenCodeAdapter()

    full_state = store.load()
    phase_key = PhaseName.PRODUCT_SPEC.value

    full_state.phases[phase_key].status = PhaseStatus.RUNNING.value
    full_state.workflow.status = "running"
    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    log_store.append("info", f"{phase_key}_started")
    store.save(full_state)

    market_analysis_artifact: dict[str, Any] = {}
    market_phase = full_state.phases.get(PhaseName.MARKET_ANALYSIS.value)
    if market_phase and market_phase.artifact:
        try:
            market_analysis_artifact = artifact_store.load(PhaseName.MARKET_ANALYSIS.value)
        except Exception:
            log_store.append("warning", f"{phase_key}_market_analysis_artifact_not_found")

    task = AgentTask(
        phase=phase_key,
        idea=full_state.project.idea,
        artifacts={"market_analysis": market_analysis_artifact},
        output_format="json",
    )

    retries = 0
    result = runtime.execute(task)

    while not result.success and retries < MAX_RETRIES:
        retries += 1
        log_store.append("warning", f"{phase_key}_retry_{retries}")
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
            log_store.append("info", f"{phase_key}_completed")
        except ValidationError as e:
            full_state.phases[phase_key].status = PhaseStatus.FAILED.value
            log_store.append("error", f"{phase_key}_validation_failed: {e}")
    else:
        full_state.phases[phase_key].status = PhaseStatus.FAILED.value
        log_store.append("error", f"{phase_key}_failed: {result.error}")

    full_state.workflow.last_updated_at = datetime.now(timezone.utc).isoformat()
    full_state.workflow.current_phase = PhaseName.DEVELOPMENT.value
    store.save(full_state)

    return {"current_phase": PhaseName.DEVELOPMENT.value}