"""Data model definitions for AutoDev Framework state, project, and artifacts."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.domain.enums import PhaseName, PhaseStatus, WorkflowStatus


@dataclass
class ProjectInfo:
    """Basic project identification and idea."""
    id: str
    name: str
    idea: str
    created_at: str

    @classmethod
    def create(cls, idea: str, name: str | None = None) -> ProjectInfo:
        """Create a new ProjectInfo with generated id and timestamp."""
        now = datetime.now(timezone.utc).isoformat()
        project_id = f"proj_{uuid4().hex[:8]}"
        project_name = name or idea[:50]
        return cls(id=project_id, name=project_name, idea=idea, created_at=now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ProjectInfo:
        return cls(**data)


@dataclass
class WorkflowState:
    """Tracks current workflow execution state."""
    current_phase: str
    status: str
    last_updated_at: str = ""
    retry_counts: dict[str, int] = field(default_factory=dict)

    @classmethod
    def create(cls) -> WorkflowState:
        """Create initial workflow state at market_analysis, idle status."""
        now = datetime.now(timezone.utc).isoformat()
        return cls(
            current_phase=PhaseName.MARKET_ANALYSIS.value,
            status=WorkflowStatus.IDLE.value,
            last_updated_at=now,
            retry_counts={},
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowState:
        return cls(**data)


@dataclass
class PhaseInfo:
    """Status and metadata for a single workflow phase."""
    status: str = PhaseStatus.PENDING.value
    artifact: str = ""
    approved_by: str = ""
    approved_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PhaseInfo:
        return cls(**data)


@dataclass
class ArtifactInfo:
    """Reference to a persisted artifact file."""
    name: str
    path: str
    version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ArtifactInfo:
        return cls(**data)


@dataclass
class LogEntry:
    """A single log event."""
    timestamp: str
    level: str
    event: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LogEntry:
        return cls(**data)


@dataclass
class State:
    """Root state object for an AutoDev project — the single source of truth."""
    project: ProjectInfo
    workflow: WorkflowState
    phases: dict[str, PhaseInfo] = field(default_factory=dict)
    artifacts: list[ArtifactInfo] = field(default_factory=list)
    logs: list[LogEntry] = field(default_factory=list)

    @classmethod
    def create(cls, idea: str, name: str | None = None) -> State:
        """Create initial State for a new project."""
        project = ProjectInfo.create(idea=idea, name=name)
        workflow = WorkflowState.create()
        phases = {
            phase.value: PhaseInfo() for phase in PhaseName
        }
        return cls(project=project, workflow=workflow, phases=phases)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project": self.project.to_dict(),
            "workflow": self.workflow.to_dict(),
            "phases": {k: v.to_dict() for k, v in self.phases.items()},
            "artifacts": [a.to_dict() for a in self.artifacts],
            "logs": [l.to_dict() for l in self.logs],
        }

    def to_json(self) -> str:
        """Serialize state to JSON string."""
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> State:
        """Deserialize state from a dictionary."""
        project = ProjectInfo.from_dict(data["project"])
        workflow = WorkflowState.from_dict(data["workflow"])
        phases = {k: PhaseInfo.from_dict(v) for k, v in data.get("phases", {}).items()}
        artifacts = [ArtifactInfo.from_dict(a) for a in data.get("artifacts", [])]
        logs = [LogEntry.from_dict(l) for l in data.get("logs", [])]
        return cls(
            project=project,
            workflow=workflow,
            phases=phases,
            artifacts=artifacts,
            logs=logs,
        )

    @classmethod
    def from_json(cls, json_str: str) -> State:
        """Deserialize state from JSON string."""
        return cls.from_dict(json.loads(json_str))