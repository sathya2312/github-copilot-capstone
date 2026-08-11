"""MCP configuration loading and availability checks."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

CORE_MCP = ("filesystem", "docs")
OPTIONAL_MCP = ("github", "confluence")

_MCP_CONFIG_PATH = ("mcp-config.json",)

_SERVER_ALIASES = {
    "filesystem": ("filesystem", "filesystem-mcp"),
    "docs": ("docs", "documentation", "documentation-mcp"),
    "github": ("github", "github-mcp"),
    "confluence": ("confluence", "confluence-mcp"),
}

_INPUT_PLACEHOLDER_RE = re.compile(r"\$\{input:[^}]+\}")
_ENV_PLACEHOLDER_RE = re.compile(r"\$\{([A-Z0-9_]+)\}")

_CONFLUENCE_ENV_KEYS = (
    "CONFLUENCE_URL",
    "CONFLUENCE_USERNAME",
    "CONFLUENCE_PERSONAL_TOKEN",
    "CONFLUENCE_SPACE",
)


def _has_unresolved_inputs(value: str) -> bool:
    """Return True if the string contains an unresolved ${input:...} placeholder."""
    return bool(_INPUT_PLACEHOLDER_RE.search(value))


def _config_path(repo_root: Path) -> Path:
    return repo_root.joinpath(*_MCP_CONFIG_PATH)


def _resolve_env_placeholders(value: str) -> str:
    """Resolve ${ENV_VAR} placeholders using current process environment values."""

    def _replace(match: re.Match[str]) -> str:
        return os.environ.get(match.group(1), "")

    return _ENV_PLACEHOLDER_RE.sub(_replace, value)


def _load_servers(repo_root: Path) -> dict:
    """Load MCP server definitions from mcp-config.json."""
    config_file = _config_path(repo_root)
    if not config_file.exists():
        return {}
    payload = json.loads(config_file.read_text(encoding="utf-8"))
    return payload.get("servers", {})


def _find_server(servers: dict, logical_name: str) -> dict:
    """Find server config by logical name, supporting alias server keys."""
    aliases = _SERVER_ALIASES.get(logical_name, (logical_name,))
    for alias in aliases:
        if alias in servers:
            return servers.get(alias, {})
    return {}


def _confluence_server_env(servers: dict) -> dict[str, str]:
    """Extract the env block from the confluence server config, if present."""
    return _find_server(servers, "confluence").get("env", {})


def _configured_logical_mcp(servers: dict, logical_name: str) -> bool:
    aliases = _SERVER_ALIASES.get(logical_name, (logical_name,))
    return any(alias in servers for alias in aliases)


def check_confluence_readiness(repo_root: Path) -> tuple[bool, str]:
    """Return (available, reason) for Confluence MCP.

    Source of truth is mcp-config.json, with ${ENV_VAR} placeholders
    resolved against current process environment variables.
    """
    config_file = _config_path(repo_root)
    if not config_file.exists():
        return False, "Confluence MCP server is not configured in mcp-config.json"

    servers = _load_servers(repo_root)
    if not _configured_logical_mcp(servers, "confluence"):
        return False, "Confluence MCP server is not configured in mcp-config.json"

    env = _confluence_server_env(servers)
    unresolved = [k for k, v in env.items() if isinstance(v, str) and _has_unresolved_inputs(v)]
    if unresolved:
        placeholder_list = ", ".join(sorted(unresolved))
        env_list = ", ".join(_CONFLUENCE_ENV_KEYS)
        return (
            False,
            f"Confluence MCP publication unavailable: unsupported input placeholders for "
            f"{placeholder_list}. "
            f"Set OS env vars {env_list} to enable.",
        )

    missing = []
    for key in _CONFLUENCE_ENV_KEYS:
        raw = env.get(key, "")
        resolved = _resolve_env_placeholders(raw) if isinstance(raw, str) else ""
        if not resolved.strip():
            missing.append(key)

    if missing:
        return (
            False,
            "Confluence MCP publication unavailable: missing resolved environment variable(s): "
            + ", ".join(missing)
            + ".",
        )

    return True, "Confluence MCP server configured with resolved credentials."


def load_mcp_availability(repo_root: Path) -> dict[str, bool]:
    """Read mcp-config.json and report configured MCP server availability."""

    try:
        servers = _load_servers(repo_root)
    except (json.JSONDecodeError, OSError):
        return {name: False for name in CORE_MCP + OPTIONAL_MCP}

    confluence_available, _ = check_confluence_readiness(repo_root)
    return {
        "filesystem": _configured_logical_mcp(servers, "filesystem"),
        "docs": _configured_logical_mcp(servers, "docs"),
        "github": _configured_logical_mcp(servers, "github"),
        "confluence": confluence_available,
    }


def validate_confluence_publish_configuration(repo_root: Path) -> None:
    """Validate Confluence publish configuration before external publication."""
    config_file = _config_path(repo_root)
    if not config_file.exists():
        raise RuntimeError("Missing MCP config: mcp-config.json")

    try:
        servers = _load_servers(repo_root)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Invalid JSON in mcp-config.json") from exc

    if not _configured_logical_mcp(servers, "confluence"):
        raise RuntimeError("Confluence server is missing in mcp-config.json")

    env = _confluence_server_env(servers)
    missing_keys = [key for key in _CONFLUENCE_ENV_KEYS if key not in env]
    if missing_keys:
        raise RuntimeError(
            "Confluence server env is missing required key(s): " + ", ".join(missing_keys)
        )

    input_placeholder_keys = [
        key for key in _CONFLUENCE_ENV_KEYS if _has_unresolved_inputs(str(env.get(key, "")))
    ]
    if input_placeholder_keys:
        raise RuntimeError(
            "Confluence server env uses unsupported ${input:...} placeholders for: "
            + ", ".join(input_placeholder_keys)
        )

    unresolved = []
    for key in _CONFLUENCE_ENV_KEYS:
        resolved = _resolve_env_placeholders(str(env.get(key, "")))
        if not resolved.strip():
            unresolved.append(key)
    if unresolved:
        raise RuntimeError(
            "Missing resolved Confluence environment variable(s): " + ", ".join(unresolved)
        )


def require_core_mcp(availability: dict[str, bool], required: tuple[str, ...]) -> None:
    """Fail fast if core MCP dependencies for a phase are missing."""

    missing = [name for name in required if name in CORE_MCP and not availability.get(name, False)]
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise RuntimeError(f"Missing required core MCP server configuration: {missing_list}")
