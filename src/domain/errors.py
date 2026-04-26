"""Shared exceptions for the AutoDev Framework."""


class AutoDevError(Exception):
    """Base exception for AutoDev Framework."""


class PathTraversalError(AutoDevError):
    """Raised when a path escapes the workspace directory."""


class StateNotFoundError(AutoDevError):
    """Raised when state.json is not found."""