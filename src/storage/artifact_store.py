"""ArtifactStore — manages reading and writing of phase artifact JSON files."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from src.domain.errors import PathTraversalError
from src.domain.schemas import ArtifactInfo


def _validate_path(path: Path, base: Path) -> Path:
    """Resolve path and ensure it stays within base directory."""
    resolved = path.resolve()
    base_resolved = base.resolve()
    if not str(resolved).startswith(str(base_resolved)):
        raise PathTraversalError(
            f"Path '{path}' escapes workspace directory '{base}'"
        )
    return resolved


class ArtifactStore:
    """Manages reading and writing of artifact JSON files in the artifacts/ directory."""

    def __init__(self, workspace: str | Path) -> None:
        self._workspace = Path(workspace).resolve()
        self._artifacts_dir = self._workspace / "artifacts"

    @property
    def artifacts_dir(self) -> Path:
        return self._artifacts_dir

    def save(self, name: str, data: dict, version: int = 1) -> ArtifactInfo:
        """Write an artifact JSON file atomically and return its info."""
        self._artifacts_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{name}.json"
        filepath = self._artifacts_dir / filename
        _validate_path(filepath, self._workspace)
        content = json.dumps(data, indent=2, ensure_ascii=False)
        self._atomic_write(filepath, content)
        rel_path = f"artifacts/{filename}"
        return ArtifactInfo(name=name, path=rel_path, version=version)

    def load(self, name: str) -> dict:
        """Read and parse an artifact JSON file."""
        filepath = self._artifacts_dir / f"{name}.json"
        _validate_path(filepath, self._workspace)
        content = filepath.read_text(encoding="utf-8")
        return json.loads(content)

    def exists(self, name: str) -> bool:
        """Check whether an artifact file exists."""
        filepath = self._artifacts_dir / f"{name}.json"
        return filepath.is_file()

    def _atomic_write(self, target: Path, content: str) -> None:
        """Write content atomically via temp file + rename."""
        target_parent = target.parent
        target_parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=str(target_parent), suffix=".tmp", prefix=".artifact_"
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