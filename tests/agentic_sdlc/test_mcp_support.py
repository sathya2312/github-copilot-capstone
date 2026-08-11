"""Tests for MCP config loading and Confluence readiness checks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentic_sdlc.mcp_support import (
    check_confluence_readiness,
    load_mcp_availability,
    validate_confluence_publish_configuration,
)


_CONFLUENCE_KEYS = (
    "CONFLUENCE_URL",
    "CONFLUENCE_USERNAME",
    "CONFLUENCE_PERSONAL_TOKEN",
    "CONFLUENCE_SPACE",
)


def _write_mcp_config(repo: Path, payload: dict) -> None:
    path = repo / "mcp-config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _clear_confluence_env(monkeypatch) -> None:
    for key in _CONFLUENCE_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_load_mcp_availability_uses_mcp_config_and_aliases(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    _clear_confluence_env(monkeypatch)

    for key, value in {
        "CONFLUENCE_URL": "https://example.atlassian.net",
        "CONFLUENCE_USERNAME": "user@example.com",
        "CONFLUENCE_PERSONAL_TOKEN": "token123",
        "CONFLUENCE_SPACE": "SDLC",
    }.items():
        monkeypatch.setenv(key, value)

    _write_mcp_config(
        repo,
        {
            "servers": {
                "filesystem": {"type": "stdio"},
                "documentation-mcp": {"type": "stdio"},
                "github-mcp": {"type": "http", "url": "https://example.invalid/mcp"},
                "confluence-mcp": {
                    "type": "stdio",
                    "env": {
                        "CONFLUENCE_URL": "${CONFLUENCE_URL}",
                        "CONFLUENCE_USERNAME": "${CONFLUENCE_USERNAME}",
                        "CONFLUENCE_PERSONAL_TOKEN": "${CONFLUENCE_PERSONAL_TOKEN}",
                        "CONFLUENCE_SPACE": "${CONFLUENCE_SPACE}",
                    },
                },
            }
        },
    )

    availability = load_mcp_availability(repo)

    assert availability["filesystem"] is True
    assert availability["docs"] is True
    assert availability["github"] is True
    assert availability["confluence"] is True


def test_check_confluence_readiness_reports_missing_resolved_env(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    _clear_confluence_env(monkeypatch)

    _write_mcp_config(
        repo,
        {
            "servers": {
                "confluence-mcp": {
                    "type": "stdio",
                    "env": {
                        "CONFLUENCE_URL": "${CONFLUENCE_URL}",
                        "CONFLUENCE_USERNAME": "${CONFLUENCE_USERNAME}",
                        "CONFLUENCE_PERSONAL_TOKEN": "${CONFLUENCE_PERSONAL_TOKEN}",
                        "CONFLUENCE_SPACE": "${CONFLUENCE_SPACE}",
                    },
                }
            }
        },
    )

    ready, reason = check_confluence_readiness(repo)
    assert ready is False
    assert "CONFLUENCE_PERSONAL_TOKEN" in reason


def test_validate_confluence_publish_configuration_rejects_input_placeholders(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "repo"
    _clear_confluence_env(monkeypatch)

    _write_mcp_config(
        repo,
        {
            "servers": {
                "confluence-mcp": {
                    "type": "stdio",
                    "env": {
                        "CONFLUENCE_URL": "${input:confluence_url}",
                        "CONFLUENCE_USERNAME": "${CONFLUENCE_USERNAME}",
                        "CONFLUENCE_PERSONAL_TOKEN": "${CONFLUENCE_PERSONAL_TOKEN}",
                        "CONFLUENCE_SPACE": "${CONFLUENCE_SPACE}",
                    },
                }
            }
        },
    )

    with pytest.raises(RuntimeError) as exc_info:
        validate_confluence_publish_configuration(repo)

    assert "unsupported ${input:...} placeholders" in str(exc_info.value)


def test_validate_confluence_publish_configuration_fails_when_server_missing(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    _write_mcp_config(repo, {"servers": {"filesystem": {"type": "stdio"}}})

    with pytest.raises(RuntimeError) as exc_info:
        validate_confluence_publish_configuration(repo)

    assert "Confluence server is missing" in str(exc_info.value)
