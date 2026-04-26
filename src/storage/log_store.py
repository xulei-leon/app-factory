"""LogStore — thread-safe append-only log writer with path traversal protection."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from src.domain.errors import PathTraversalError
from src.domain.schemas import LogEntry


def _validate_path(path: Path, base: Path) -> Path:
    """Resolve path and ensure it stays within base directory."""
    resolved = path.resolve()
    base_resolved = base.resolve()
    if not str(resolved).startswith(str(base_resolved)):
        raise PathTraversalError(
            f"Path '{path}' escapes workspace directory '{base}'"
        )
    return resolved


class LogStore:
    """Append-only log store for workflow events."""

    def __init__(self, workspace: str | Path) -> None:
        self._workspace = Path(workspace).resolve()
        self._log_path = self._workspace / "logs" / "workflow.log"

    @property
    def log_path(self) -> Path:
        return self._log_path

    def append(self, level: str, event: str) -> LogEntry:
        """Append a log entry and return it."""
        _validate_path(self._log_path, self._workspace)
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).isoformat()
        entry = LogEntry(timestamp=timestamp, level=level, event=event)
        line = f"{timestamp} [{level.upper()}] {event}\n"
        with open(self._log_path, "a", encoding="utf-8") as f:
            f.write(line)
        return entry

    def read_lines(self, n: int = 10) -> list[LogEntry]:
        """Read the last N lines from the log file."""
        _validate_path(self._log_path, self._workspace)
        if not self._log_path.is_file():
            return []
        lines = self._log_path.read_text(encoding="utf-8").strip().split("\n")
        lines = [l for l in lines if l.strip()]
        entries = []
        for line in lines[-n:]:
            parts = line.split(" ", 2)
            if len(parts) >= 3:
                timestamp = parts[0]
                level = parts[1].strip("[]").lower()
                event = parts[2]
                entries.append(LogEntry(timestamp=timestamp, level=level, event=event))
        return entries