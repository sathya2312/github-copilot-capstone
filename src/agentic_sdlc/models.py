"""Data models for the executable Agentic SDLC workflow runner."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path  # noqa: F401 (Path retained for WorkflowResult.run_log_path)


@dataclass
class TestRunResult:
    """Captured output from a live pytest execution."""

    total: int
    passed: int
    failed: int
    skipped: int
    errors: int
    duration_seconds: float
    failed_names: list[str]
    raw_output: str
    returncode: int

    @property
    def outcome(self) -> str:
        return "Pass" if self.returncode == 0 else "Fail"


@dataclass(frozen=True)
class PhaseDefinition:
    """Static metadata for a workflow phase."""

    number: int
    name: str
    agent: str
    required_mcp: tuple[str, ...]
    artifact_names: tuple[str, ...]


@dataclass
class PhaseRecord:
    """Runtime result details for one phase."""

    number: int
    name: str
    agent: str
    required_mcp: list[str]
    mcp_available: dict[str, bool]
    artifacts: list[str] = field(default_factory=list)
    content: dict[str, str] = field(default_factory=dict)
    status: str = "not_started"
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    pytest_result: TestRunResult | None = None


@dataclass
class WorkflowResult:
    """Final status returned by the dispatcher."""

    run_id: str
    status: str
    run_log_path: Path
    phase_records: list[PhaseRecord]
