"""Agent specification loading for the executable workflow runner."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentSpec:
    """Minimal parsed metadata from an agent definition markdown file."""

    path: Path
    name: str
    agents: tuple[str, ...]


def _extract_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        raise ValueError("Missing frontmatter header")

    end_index = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_index = idx
            break
    if end_index is None:
        raise ValueError("Unterminated frontmatter block")

    return "\n".join(lines[1:end_index])


def _parse_list_literal(raw: str) -> tuple[str, ...]:
    stripped = raw.strip()
    if not stripped.startswith("[") or not stripped.endswith("]"):
        return ()
    inner = stripped[1:-1].strip()
    if not inner:
        return ()
    values = []
    for token in inner.split(","):
        token_value = token.strip().strip("\"'")
        if token_value:
            values.append(token_value)
    return tuple(values)


def load_agent_spec(path: Path) -> AgentSpec:
    """Load a markdown agent file and parse key frontmatter fields."""

    text = path.read_text(encoding="utf-8")
    frontmatter = _extract_frontmatter(text)

    name = ""
    agents: tuple[str, ...] = ()

    for line in frontmatter.splitlines():
        if ":" not in line:
            continue
        key, raw_value = line.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        if key == "name":
            name = raw_value.strip("\"'")
        elif key == "agents":
            agents = _parse_list_literal(raw_value)

    if not name:
        raise ValueError(f"Agent name missing in {path}")

    return AgentSpec(path=path, name=name, agents=agents)


def assert_agent_chain_exists(repo_root: Path, chain: tuple[str, ...]) -> None:
    """Ensure each referenced agent markdown file exists in the repository."""

    agents_dir = repo_root / ".claude" / "agents"
    missing = [agent for agent in chain if not (agents_dir / f"{agent}.md").exists()]
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise FileNotFoundError(f"Missing agent definition files: {missing_list}")
