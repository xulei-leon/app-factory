"""CLI commands for AutoDev Framework."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from src.domain.enums import PhaseName, PhaseStatus, WorkflowStatus
from src.domain.errors import PathTraversalError
from src.domain.schemas import State, PhaseInfo, LogEntry
from src.storage.artifact_store import ArtifactStore
from src.storage.log_store import LogStore
from src.storage.state_store import StateStore


def cmd_init(args) -> None:
    """Create a new project context from an idea."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if store.exists():
        print(f"Error: state.json already exists at {store.state_path}")
        print("Use 'opencode status' to check current state, or remove state.json to start over.")
        sys.exit(1)

    state = State.create(idea=args.idea, name=args.name)
    log_store = LogStore(workspace)
    log_entry = log_store.append("info", "project_initialized")

    state.logs.append(log_entry)
    store.create(state)

    print(f"Project initialized: {state.project.name}")
    print(f"  Idea: {state.project.idea}")
    print(f"  ID:   {state.project.id}")
    print(f"  Workspace: {workspace}")


def cmd_status(args) -> None:
    """Show current project status."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        print("Run 'opencode init \"your idea\"' to create a project first.")
        sys.exit(1)

    state = store.load()

    print(f"Project: {state.project.name}")
    print(f"  Idea:  {state.project.idea}")
    print(f"  ID:    {state.project.id}")
    print()
    print(f"Workflow Status: {state.workflow.status}")
    print(f"Current Phase:   {state.workflow.current_phase}")
    print()

    print("Phase Status:")
    for phase_name, phase_info in state.phases.items():
        status_marker = {
            "pending": "[ ]",
            "running": "[>]",
            "completed": "[x]",
            "failed": "[!]",
            "approved": "[✓]",
            "rejected": "[✗]",
        }.get(phase_info.status, "[?]")
        line = f"  {status_marker} {phase_name}: {phase_info.status}"
        if phase_info.artifact:
            line += f" → {phase_info.artifact}"
        if phase_info.approved_by:
            line += f" (approved by {phase_info.approved_by})"
        print(line)

    pending_approvals = []
    approval_phases = ["project_approval", "release_approval"]
    for phase_name in approval_phases:
        phase = state.phases.get(phase_name)
        if phase and phase.status in (PhaseStatus.PENDING.value, PhaseStatus.RUNNING.value) and state.workflow.status == WorkflowStatus.PAUSED.value:
            pending_approvals.append(phase_name)

    if pending_approvals:
        print()
        print("⚠  Pending approvals:")
        for pa in pending_approvals:
            print(f"  - {pa} (use 'opencode approve' or 'opencode reject')")

    log_store = LogStore(workspace)
    recent_logs = log_store.read_lines(n=args.logs)
    if recent_logs:
        print()
        print(f"Recent logs (last {args.logs}):")
        for entry in recent_logs:
            print(f"  {entry.timestamp} [{entry.level.upper()}] {entry.event}")


def _run_workflow_phases(state: State, store: StateStore, log_store: LogStore) -> State:
    """Execute the workflow phases sequentially and update state.

    In M1, this runs mock phases. In M2+, it will integrate with
    the LangGraph graph and agent runtime.
    """
    from src.workflow.graph import build_workflow

    graph = build_workflow()

    initial_state = {
        "current_phase": state.workflow.current_phase,
        "project_idea": state.project.idea,
    }

    result = graph.invoke(initial_state)

    if result and "current_phase" in result:
        state.workflow.current_phase = result["current_phase"]

    state.workflow.status = WorkflowStatus.COMPLETED.value
    log_store.append("info", f"{state.workflow.current_phase}_completed")

    for phase_name in PhaseName:
        if phase_name.value in state.phases:
            state.phases[phase_name.value].status = PhaseStatus.COMPLETED.value

    return state


def cmd_run(args) -> None:
    """Run the workflow from the current phase."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        print("Run 'opencode init \"your idea\"' to create a project first.")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)

    if state.workflow.status == WorkflowStatus.RUNNING.value:
        print("Workflow is already running.")
        sys.exit(1)

    state.workflow.status = WorkflowStatus.RUNNING.value
    log_entry = log_store.append("info", "workflow_run_started")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Starting workflow from phase: {state.workflow.current_phase}")

    state = _run_workflow_phases(state, store, log_store)

    log_entry = log_store.append("info", "workflow_completed")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Workflow completed. Current phase: {state.workflow.current_phase}")


def cmd_resume(args) -> None:
    """Resume workflow from the last interruption point."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        print("Run 'opencode init \"your idea\"' to create a project first.")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)

    if state.workflow.status not in (WorkflowStatus.PAUSED.value, WorkflowStatus.FAILED.value):
        current_status = state.workflow.status
        if current_status == WorkflowStatus.RUNNING.value:
            print("Workflow is already running. Use 'opencode status' to check progress.")
        elif current_status == WorkflowStatus.COMPLETED.value:
            print("Workflow is already completed. Use 'opencode status' to check results.")
        else:
            print(f"Workflow status is '{current_status}', nothing to resume.")
        sys.exit(0)

    state.workflow.status = WorkflowStatus.RUNNING.value
    log_entry = log_store.append("info", f"workflow_resumed_from_{state.workflow.current_phase}")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Resuming workflow from phase: {state.workflow.current_phase}")

    state = _run_workflow_phases(state, store, log_store)

    log_entry = log_store.append("info", "workflow_resume_completed")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Workflow resumed and completed. Current phase: {state.workflow.current_phase}")


def cmd_approve(args) -> None:
    """Approve a project or release."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)

    approval_type = args.type
    if approval_type == "project":
        phase_key = PhaseName.PROJECT_APPROVAL.value
    elif approval_type == "release":
        phase_key = PhaseName.RELEASE_APPROVAL.value
    else:
        print(f"Error: Unknown approval type '{approval_type}'. Use 'project' or 'release'.")
        sys.exit(1)

    phase = state.phases.get(phase_key)
    if not phase:
        print(f"Error: Phase '{phase_key}' not found in state.")
        sys.exit(1)

    phase.status = PhaseStatus.APPROVED.value
    phase.approved_by = "user"
    phase.approved_at = datetime.now(timezone.utc).isoformat()
    state.phases[phase_key] = phase

    log_entry = log_store.append("info", f"{phase_key}_approved_by_user")
    state.logs.append(log_entry)
    store.save(state)

    print(f"{approval_type} approved.")


def cmd_reject(args) -> None:
    """Reject a project or release."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)

    rejection_type = args.type
    if rejection_type == "project":
        phase_key = PhaseName.PROJECT_APPROVAL.value
    elif rejection_type == "release":
        phase_key = PhaseName.RELEASE_APPROVAL.value
    else:
        print(f"Error: Unknown rejection type '{rejection_type}'. Use 'project' or 'release'.")
        sys.exit(1)

    phase = state.phases.get(phase_key)
    if not phase:
        print(f"Error: Phase '{phase_key}' not found in state.")
        sys.exit(1)

    phase.status = PhaseStatus.REJECTED.value
    phase.approved_by = "user"
    phase.approved_at = datetime.now(timezone.utc).isoformat()
    state.phases[phase_key] = phase
    state.workflow.status = WorkflowStatus.TERMINATED.value

    log_entry = log_store.append("info", f"{phase_key}_rejected_by_user")
    state.logs.append(log_entry)
    store.save(state)

    print(f"{rejection_type} rejected. Workflow terminated.")


def cmd_retry(args) -> None:
    """Retry a specific phase."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)
    phase_name = args.phase

    if phase_name not in state.phases:
        print(f"Error: Unknown phase '{phase_name}'.")
        print(f"Valid phases: {', '.join(p.value for p in PhaseName)}")
        sys.exit(1)

    phase = state.phases[phase_name]
    if phase.status == PhaseStatus.COMPLETED.value:
        print(f"Warning: Phase '{phase_name}' is already completed. Retrying anyway.")

    phase.status = PhaseStatus.PENDING.value
    state.phases[phase_name] = phase
    state.workflow.current_phase = phase_name
    state.workflow.status = WorkflowStatus.IDLE.value

    retry_key = phase_name
    state.workflow.retry_counts[retry_key] = state.workflow.retry_counts.get(retry_key, 0) + 1

    log_entry = log_store.append("info", f"retry_phase_{phase_name}")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Phase '{phase_name}' reset to pending. Use 'opencode run' to execute.")


def cmd_override(args) -> None:
    """Override a phase result with a user-provided artifact file."""
    workspace = Path(args.workspace).resolve() if args.workspace else Path.cwd()
    store = StateStore(workspace)

    if not store.exists():
        print(f"Error: No state.json found in {workspace}")
        sys.exit(1)

    state = store.load()
    log_store = LogStore(workspace)

    phase_name = args.phase
    artifact_path = Path(args.artifact_path).resolve()

    if phase_name not in state.phases:
        print(f"Error: Unknown phase '{phase_name}'.")
        print(f"Valid phases: {', '.join(p.value for p in PhaseName)}")
        sys.exit(1)

    if not artifact_path.is_file():
        print(f"Error: Artifact file not found: {artifact_path}")
        sys.exit(1)

    import json
    try:
        data = json.loads(artifact_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in artifact file: {e}")
        sys.exit(1)

    artifact_store = ArtifactStore(workspace)
    info = artifact_store.save(phase_name, data)

    from src.domain.schemas_artifacts import validate_artifact
    missing = validate_artifact(phase_name, data)
    if missing:
        print(f"Warning: Artifact missing required fields: {', '.join(missing)}")
        print("The artifact has been saved, but may not be valid for downstream phases.")

    existing_version = 0
    for a in state.artifacts:
        if a.name == phase_name:
            existing_version = max(existing_version, a.version)
    info.version = existing_version + 1

    state.artifacts = [a for a in state.artifacts if a.name != phase_name]
    state.artifacts.append(info)

    phase = state.phases[phase_name]
    phase.status = PhaseStatus.COMPLETED.value
    phase.artifact = info.path
    state.phases[phase_name] = phase

    log_entry = log_store.append("info", f"override_{phase_name}_with_{args.artifact_path}")
    state.logs.append(log_entry)
    store.save(state)

    print(f"Phase '{phase_name}' overridden with artifact: {args.artifact_path}")


def main() -> None:
    """Main entry point for the AutoDev CLI."""
    parser = argparse.ArgumentParser(
        prog="opencode",
        description="AutoDev Framework — automated software development pipeline",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    init_parser = subparsers.add_parser("init", help="Initialize a new project")
    init_parser.add_argument("idea", help="Product idea description")
    init_parser.add_argument("--name", help="Project name (defaults to idea excerpt)")
    init_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    init_parser.set_defaults(func=cmd_init)

    status_parser = subparsers.add_parser("status", help="Show project status")
    status_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    status_parser.add_argument("--logs", type=int, default=10, help="Number of recent log lines to show")
    status_parser.set_defaults(func=cmd_status)

    run_parser = subparsers.add_parser("run", help="Run the workflow")
    run_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    run_parser.set_defaults(func=cmd_run)

    resume_parser = subparsers.add_parser("resume", help="Resume an interrupted workflow")
    resume_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    resume_parser.set_defaults(func=cmd_resume)

    approve_parser = subparsers.add_parser("approve", help="Approve a project or release")
    approve_parser.add_argument("type", choices=["project", "release"], help="Approval type")
    approve_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    approve_parser.set_defaults(func=cmd_approve)

    reject_parser = subparsers.add_parser("reject", help="Reject a project or release")
    reject_parser.add_argument("type", choices=["project", "release"], help="Rejection type")
    reject_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    reject_parser.set_defaults(func=cmd_reject)

    retry_parser = subparsers.add_parser("retry", help="Retry a specific phase")
    retry_parser.add_argument("phase", help="Phase name to retry")
    retry_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    retry_parser.set_defaults(func=cmd_retry)

    override_parser = subparsers.add_parser("override", help="Override a phase result")
    override_parser.add_argument("phase", help="Phase name to override")
    override_parser.add_argument("artifact_path", help="Path to the artifact file")
    override_parser.add_argument("--workspace", help="Workspace directory (defaults to cwd)")
    override_parser.set_defaults(func=cmd_override)

    args = parser.parse_args()

    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()