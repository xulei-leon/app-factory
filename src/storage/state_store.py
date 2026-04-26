"""StateStore — atomic read/write for state.json with path traversal protection."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from src.domain.errors import PathTraversalError
from src.domain.schemas import State


def _validate_path(path: Path, base: Path) -> Path:
    """Resolve path and ensure it stays within base directory."""
    resolved = path.resolve()
    base_resolved = base.resolve()
    if not str(resolved).startswith(str(base_resolved)):
        raise PathTraversalError(
            f"Path '{path}' escapes workspace directory '{base}'"
        )
    return resolved


class StateStore:
    """Manages reading and writing of state.json with atomic writes."""

    def __init__(self, workspace: str | Path) -> None:
        self._workspace = Path(workspace).resolve()
        self._state_path = self._workspace / "state.json"

    @property
    def workspace(self) -> Path:
        return self._workspace

    @property
    def state_path(self) -> Path:
        return self._state_path

    def exists(self) -> bool:
        """Check whether state.json already exists."""
        return self._state_path.is_file()

    def create(self, state: State) -> None:
        """Create state.json, raising FileExistsError if it already exists."""
        if self.exists():
            raise FileExistsError(
                f"state.json already exists at {self._state_path}"
            )
        self._ensure_directories()
        self._atomic_write(self._state_path, state.to_json())

    def load(self) -> State:
        """Load and deserialize state from state.json."""
        _validate_path(self._state_path, self._workspace)
        content = self._state_path.read_text(encoding="utf-8")
        return State.from_json(content)

    def save(self, state: State) -> None:
        """Atomically write the current state to state.json."""
        _validate_path(self._state_path, self._workspace)
        self._atomic_write(self._state_path, state.to_json())

    def _atomic_write(self, target: Path, content: str) -> None:
        """Write content to target using atomic write (write to temp then rename)."""
        target_parent = target.parent
        target_parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=str(target_parent), suffix=".tmp", prefix=".state_"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, str(target))
        except BaseException:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
            raise

    def _ensure_directories(self) -> None:
        """Create workspace directories if they don't exist."""
        self._workspace.mkdir(parents=True, exist_ok=True)
        (self._workspace / "artifacts").mkdir(exist_ok=True)
        (self._workspace / "logs").mkdir(exist_ok=True)