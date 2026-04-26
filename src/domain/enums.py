"""Enumeration definitions for AutoDev Framework workflow phases and statuses."""

from enum import Enum


class PhaseName(str, Enum):
    """Names of the six phases in the AutoDev workflow pipeline."""
    MARKET_ANALYSIS = "market_analysis"
    PROJECT_APPROVAL = "project_approval"
    PRODUCT_SPEC = "product_spec"
    DEVELOPMENT = "development"
    TESTING = "testing"
    RELEASE_APPROVAL = "release_approval"


class WorkflowStatus(str, Enum):
    """Overall workflow execution status."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"


class PhaseStatus(str, Enum):
    """Status of an individual phase within the workflow."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    APPROVED = "approved"
    REJECTED = "rejected"