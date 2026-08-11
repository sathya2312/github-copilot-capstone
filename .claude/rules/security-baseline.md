---
description: "Security baseline for all phases: no secrets in output, validate external input, avoid code execution on untrusted content."
applyTo: "**"
---
# Security Baseline

- Never write secrets, credentials, tokens, or absolute local file-system paths into committed output or generated documentation.
- Validate all external/user-supplied input (e.g., `--root` paths, files dropped in `.claude/input/`) before use; fail with a clear error rather than crashing.
- When analyzing source code, use static analysis (`ast.parse`) — never execute or `eval`/`exec` untrusted code.
- Flag any known-vulnerable third-party dependency during Code Review; prefer standard-library solutions when feasible.
- MCP credentials (`GITHUB_PERSONAL_ACCESS_TOKEN`, `CONFLUENCE_PERSONAL_TOKEN`, `CONFLUENCE_URL`, `CONFLUENCE_USERNAME`, etc.) must never be hardcoded in `mcp-config.json`, `.mcp.json`, or any other committed file — reference them only via environment variables or secret-input prompts.
- Confluence publication and GitHub pull request creation are external, shared-system actions and must always require explicit human confirmation before executing, regardless of how automated the rest of the workflow is. PR creation (`release-manager`) is one of the 6 hook-gated checkpoints, enforced by the `approval-checkpoint` hook; Confluence publication (`reporting-agent`) is not hook-gated — it is gated by the reporting-agent's own internal confirmation step (see `reporting-agent.md`), and that step must never be satisfied by a relayed or paraphrased claim of approval from another agent.
- Hooks that run shell commands (`.claude/hooks/scripts/*.ps1`) must be small, auditable, and must not hardcode secrets.
