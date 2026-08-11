"""Phase definitions and execution logic for the workflow runner."""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from agentic_sdlc import artifacts
from agentic_sdlc.models import PhaseDefinition, PhaseRecord, TestRunResult
from agentic_sdlc.runlog import write_confluence_publication_fallback

_SUMMARY_RE = re.compile(
    r"(?:(\d+) passed)?[,\s]*(?:(\d+) failed)?[,\s]*(?:(\d+) skipped)?[,\s]*"
    r"(?:(\d+) errors?)?[,\s]*in\s+([\d.]+)s"
)
_FAILED_RE = re.compile(r"^FAILED (.+?)(?:\s+-\s+.+)?$", re.MULTILINE)


def _run_pytest(repo_root: Path) -> TestRunResult:
    """Run pytest in repo_root and return structured results."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-v", "--tb=short"],
        capture_output=True,
        text=True,
        cwd=repo_root,
    )
    output = result.stdout + result.stderr
    match = _SUMMARY_RE.search(output)
    passed = int(match.group(1) or 0) if match else 0
    failed = int(match.group(2) or 0) if match else 0
    skipped = int(match.group(3) or 0) if match else 0
    errors = int(match.group(4) or 0) if match else 0
    duration = float(match.group(5) or 0.0) if match else 0.0
    failed_names = _FAILED_RE.findall(output)
    return TestRunResult(
        total=passed + failed + skipped + errors,
        passed=passed,
        failed=failed,
        skipped=skipped,
        errors=errors,
        duration_seconds=duration,
        failed_names=failed_names,
        raw_output=output,
        returncode=result.returncode,
    )


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def get_phase_definitions(repo_root: Path) -> tuple[PhaseDefinition, ...]:
    """Return the static 10-phase pipeline definition.

    Phase outputs are logical artifact names only — no filesystem paths.
    Rendered content is generated dynamically during execution and captured
    on the PhaseRecord; it is embedded into the workflow-runs run log rather
    than written to disk.
    """
    return (
        PhaseDefinition(1, "requirements", "requirements-analyst", ("filesystem", "docs"), ("requirements.md",)),
        PhaseDefinition(2, "architecture", "architect", ("filesystem", "docs"), ("architecture.md",)),
        PhaseDefinition(3, "design-review", "design-reviewer", ("filesystem", "docs"), ("design-review.md",)),
        PhaseDefinition(4, "implementation-plan", "implementation-planner", ("filesystem",), ("impl-plan.md",)),
        PhaseDefinition(5, "implementation", "developer", ("filesystem", "github"), ("implementation-summary.md",)),
        PhaseDefinition(6, "implementation-review", "code-reviewer", ("filesystem", "github"), ("review-findings.md",)),
        PhaseDefinition(7, "verification", "test-engineer", ("filesystem",), ("verification-report.md",)),
        PhaseDefinition(
            8,
            "reporting",
            "reporting-agent",
            ("docs", "confluence"),
            ("execution-summary.md", "workflow-run-summary.md", "release-summary.md"),
        ),
        PhaseDefinition(9, "confluence-publication", "reporting-agent", ("confluence",), ("confluence-publication.json",)),
        PhaseDefinition(10, "release", "release-manager", ("filesystem", "github"), ("pull-request-description.md",)),
    )


def _phase_timestamp(record: PhaseRecord) -> str:
    if record.completed_at is None:
        return ""
    return record.completed_at.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _content_from(phase_records: list[PhaseRecord], phase_name: str, artifact_name: str) -> str:
    for record in phase_records:
        if record.name == phase_name:
            return record.content.get(artifact_name, "")
    return ""


def execute_phase(
    phase: PhaseDefinition,
    record: PhaseRecord,
    run_id: str,
    repo_root: Path,
    feature_name: str,
    requirement: str,
    phase_records: list[PhaseRecord],
    confluence_available: bool,
    confluence_reason: str,
) -> None:
    """Render a phase's output in memory and update the phase record."""

    record.started_at = _now_utc()

    if phase.name == "requirements":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_requirements(run_id, feature_name, requirement)
        record.artifacts = [name]

    elif phase.name == "architecture":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_architecture(run_id, feature_name)
        record.artifacts = [name]

    elif phase.name == "design-review":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_design_review(run_id, feature_name)
        record.artifacts = [name]

    elif phase.name == "implementation-plan":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_implementation_plan(run_id, feature_name)
        record.artifacts = [name]

    elif phase.name == "implementation":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_implementation_summary(run_id, feature_name)
        record.artifacts = [name]

    elif phase.name == "implementation-review":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_review_findings(run_id, feature_name)
        record.artifacts = [name]

    elif phase.name == "verification":
        name = phase.artifact_names[0]
        test_result = _run_pytest(repo_root)
        record.pytest_result = test_result
        record.content[name] = artifacts.render_verification_report(run_id, feature_name, test_result)
        record.artifacts = [name]

        if test_result.failed > 0 or test_result.errors > 0:
            raise RuntimeError(
                f"pytest exited with code {test_result.returncode}: "
                f"{test_result.failed} failed, {test_result.errors} errors."
            )

    elif phase.name == "reporting":
        execution_summary_name, workflow_summary_name, release_summary_name = phase.artifact_names
        record.content[execution_summary_name] = artifacts.render_execution_summary(run_id, feature_name)

        rows = []
        for prev in phase_records:
            rows.append(
                {
                    "phase": f"{prev.number}. {prev.name}",
                    "agent": prev.agent,
                    "mcp": ", ".join(prev.required_mcp),
                    "artifact": ", ".join(prev.artifacts) if prev.artifacts else "Not Found",
                    "approval": "approved" if prev.status == "success" else "blocked",
                    "timestamp": _phase_timestamp(prev),
                }
            )
        rows.append(
            {
                "phase": "8. reporting",
                "agent": record.agent,
                "mcp": ", ".join(record.required_mcp),
                "artifact": ", ".join(phase.artifact_names),
                "approval": "approved",
                "timestamp": "",
            }
        )

        record.content[workflow_summary_name] = artifacts.render_workflow_run_summary(run_id, rows, "in_progress")

        confluence_status = "skipped - Confluence MCP unavailable"
        if confluence_available:
            confluence_status = "ready - awaiting human confirmation"
        record.content[release_summary_name] = artifacts.render_release_summary(run_id, feature_name, confluence_status)

        record.artifacts = [execution_summary_name, workflow_summary_name, release_summary_name]

    elif phase.name == "confluence-publication":
        if confluence_available:
            status = "pending"
            reason = (
                "Confluence MCP configuration is ready, but publication was not executed by the "
                "workflow runner without explicit human confirmation."
            )
        else:
            status = "pending" if "unresolved" in confluence_reason else "skipped"
            reason = confluence_reason

        pages = [
            {
                "title": "Verification Report",
                "content": _content_from(phase_records, "verification", "verification-report.md"),
                "publication_status": status,
            },
            {
                "title": "Review Findings",
                "content": _content_from(phase_records, "implementation-review", "review-findings.md"),
                "publication_status": status,
            },
            {
                "title": "Execution Summary",
                "content": _content_from(phase_records, "reporting", "execution-summary.md"),
                "publication_status": status,
            },
            {
                "title": "Workflow Run Summary",
                "content": _content_from(phase_records, "reporting", "workflow-run-summary.md"),
                "publication_status": status,
            },
        ]

        publication_path = write_confluence_publication_fallback(
            repo_root=repo_root,
            run_id=run_id,
            reason=reason,
            status=status,
            pages=pages,
        )
        record.artifacts = [publication_path.name]

    elif phase.name == "release":
        name = phase.artifact_names[0]
        record.content[name] = artifacts.render_pr_description(run_id, feature_name)
        record.artifacts = [name]

    else:
        raise RuntimeError(f"Unhandled phase name: {phase.name}")

    record.completed_at = _now_utc()
    record.status = "success"
