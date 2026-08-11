"""Run-log generation for executable Agentic SDLC workflow runs."""

from __future__ import annotations

import json
from datetime import timezone
from pathlib import Path

from agentic_sdlc.models import PhaseRecord


def _format_dt(value):
    if value is None:
        return ""
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_run_log(
    repo_root: Path,
    run_id: str,
    command: str,
    requirement: str,
    phase_records: list[PhaseRecord],
    workflow_status: str,
) -> Path:
    """Write the workflow execution JSON run log under workflow-runs/.

    Every phase's dynamically rendered content is embedded directly in this
    log (no separate artifact files are written to disk).
    """

    run_dir = repo_root / "workflow-runs"
    run_dir.mkdir(parents=True, exist_ok=True)

    started_values = [record.started_at for record in phase_records if record.started_at is not None]
    completed_values = [record.completed_at for record in phase_records if record.completed_at is not None]

    payload = {
        "run_id": run_id,
        "requirement_received": requirement,
        "command": command,
        "started_at": _format_dt(min(started_values) if started_values else None),
        "completed_at": _format_dt(max(completed_values) if completed_values else None),
        "workflow_completion_status": workflow_status,
        "phases": [],
    }

    for record in phase_records:
        payload["phases"].append(
            {
                "phase": record.number,
                "name": record.name,
                "agent_executed": record.agent,
                "mcp_used": record.required_mcp,
                "mcp_available": record.mcp_available,
                "artifacts": record.artifacts,
                "content": record.content,
                "status": record.status,
                "error": record.error,
                "started_at": _format_dt(record.started_at),
                "completed_at": _format_dt(record.completed_at),
                **(
                    {
                        "pytest_results": {
                            "total": record.pytest_result.total,
                            "passed": record.pytest_result.passed,
                            "failed": record.pytest_result.failed,
                            "skipped": record.pytest_result.skipped,
                            "errors": record.pytest_result.errors,
                            "duration_seconds": record.pytest_result.duration_seconds,
                            "failed_names": record.pytest_result.failed_names,
                            "outcome": record.pytest_result.outcome,
                        }
                    }
                    if record.pytest_result is not None
                    else {}
                ),
            }
        )

    run_path = run_dir / f"run-{run_id}.json"
    run_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return run_path


def write_confluence_publication_fallback(
    repo_root: Path,
    run_id: str,
    reason: str,
    pages: list[dict],
    status: str = "skipped",
) -> Path:
    """Write publication metadata (with page content embedded inline) to workflow-runs/.

    No artifact files are read from or written to disk — each page's markdown
    content is carried in-memory from the originating phase's PhaseRecord.
    """

    run_dir = repo_root / "workflow-runs"
    run_dir.mkdir(parents=True, exist_ok=True)

    payload = {
        "run_id": run_id,
        "publication_status": status,
        "reason": reason,
        "target": "Confluence MCP publication for reporting summaries",
        "pages": pages,
    }

    publication_path = run_dir / f"{run_id}-confluence-publication.json"
    publication_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return publication_path
