"""Tests for the executable Agentic SDLC workflow dispatcher."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentic_sdlc.dispatcher import EXECUTE_COMMAND, execute_workflow


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _seed_repo(tmp_path: Path, include_core_mcp: bool = True) -> Path:
    repo = tmp_path / "repo"

    orchestrator = """---
name: "SDLC Orchestrator"
agents: [requirements-analyst, architect, design-reviewer, implementation-planner, developer, code-reviewer, test-engineer, reporting-agent, release-manager]
---
"""
    _write(repo / ".claude" / "agents" / "orchestrator.md", orchestrator)

    for name in (
        "requirements-analyst",
        "architect",
        "design-reviewer",
        "implementation-planner",
        "developer",
        "code-reviewer",
        "test-engineer",
        "reporting-agent",
        "release-manager",
    ):
        _write(repo / ".claude" / "agents" / f"{name}.md", f"---\nname: '{name}'\n---\n")

    servers = {
        "github": {"type": "http", "url": "https://example.invalid/mcp"},
        "confluence-mcp": {
            "type": "stdio",
            "command": "uvx",
            "args": ["mcp-atlassian"],
            "env": {
                "CONFLUENCE_URL": "${CONFLUENCE_URL}",
                "CONFLUENCE_USERNAME": "${CONFLUENCE_USERNAME}",
                "CONFLUENCE_PERSONAL_TOKEN": "${CONFLUENCE_PERSONAL_TOKEN}",
                "CONFLUENCE_SPACE": "${CONFLUENCE_SPACE}",
            },
        },
    }
    if include_core_mcp:
        servers["filesystem"] = {"type": "stdio"}
        servers["docs"] = {"type": "stdio"}

    _write(repo / "mcp-config.json", json.dumps({"servers": servers}, indent=2))
    return repo


def test_requires_exact_command_phrase(tmp_path: Path) -> None:
    repo = _seed_repo(tmp_path)

    with pytest.raises(ValueError):
        execute_workflow(
            requirement="As a customer, I want to reset my password.",
            command="run workflow",
            repo_root=repo,
        )


def test_generates_dynamic_content_and_run_log(tmp_path: Path) -> None:
    repo = _seed_repo(tmp_path)

    result = execute_workflow(
        requirement=(
            "As a customer,\n"
            "I want to reset my password using my registered email,\n"
            "so that I can regain access to my account."
        ),
        command=EXECUTE_COMMAND,
        repo_root=repo,
    )

    assert result.status == "completed"
    assert result.run_log_path.exists()
    assert len(result.phase_records) == 10

    # No artifacts/ folder should ever be created — outputs are dynamic and
    # embedded only in workflow-runs/.
    assert not (repo / "artifacts").exists()
    assert not (repo / ".github").exists()

    expected_artifact_names = [
        "requirements.md",
        "architecture.md",
        "design-review.md",
        "impl-plan.md",
        "implementation-summary.md",
        "review-findings.md",
        "verification-report.md",
        ["execution-summary.md", "workflow-run-summary.md", "release-summary.md"],
        ["confluence-publication.json"],
        "pull-request-description.md",
    ]

    for record, expected in zip(result.phase_records, expected_artifact_names):
        expected_names = expected if isinstance(expected, list) else [expected]
        if record.name == "confluence-publication":
            assert record.artifacts[0].endswith("-confluence-publication.json")
        else:
            assert record.artifacts == expected_names
            for name in expected_names:
                assert record.content.get(name), f"Missing rendered content for {name}"

    run_log = json.loads(result.run_log_path.read_text(encoding="utf-8"))
    assert run_log["workflow_completion_status"] == "completed"
    requirements_phase = run_log["phases"][0]
    assert "requirements.md" in requirements_phase["content"]
    assert requirements_phase["content"]["requirements.md"].strip()

    publication_logs = list((repo / "workflow-runs").glob("*-confluence-publication.json"))
    assert publication_logs, "Missing confluence publication metadata log"
    publication_payload = json.loads(publication_logs[0].read_text(encoding="utf-8"))
    assert publication_payload["pages"], "Publication log should embed page content inline"
    for page in publication_payload["pages"]:
        assert "content" in page
        assert "source_artifact" not in page


def test_halts_when_core_mcp_is_missing(tmp_path: Path) -> None:
    repo = _seed_repo(tmp_path, include_core_mcp=False)

    result = execute_workflow(
        requirement="As a customer, I want to reset my password using my registered email.",
        command=EXECUTE_COMMAND,
        repo_root=repo,
    )

    assert result.status == "blocked"
    assert len(result.phase_records) == 1
    assert result.phase_records[0].status == "failed"
    assert "Missing required core MCP server configuration" in (result.phase_records[0].error or "")
