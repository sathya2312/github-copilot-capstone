---
description: "Security baseline for all phases: no secrets in output, validate external input, avoid code execution on untrusted content."
applyTo: "**"
---
# Security Baseline

- Never write secrets, credentials, tokens, or absolute local file-system paths into committed artifacts or generated documentation.
- Validate all external/user-supplied input (e.g., `--root` paths, files dropped in `.github/input/`) before use; fail with a clear error rather than crashing.
- When analyzing source code, use static analysis (`ast.parse`) — never execute or `eval`/`exec` untrusted code.
- Flag any known-vulnerable third-party dependency during Code Review; prefer standard-library solutions when feasible.
- MCP credentials (`GITHUB_PERSONAL_ACCESS_TOKEN`, `CONFLUENCE_API_TOKEN`, `CONFLUENCE_URL`, `CONFLUENCE_USERNAME`, etc.) must never be hardcoded in `.github/mcp/*.json`, `.vscode/mcp.json`, or any other committed file — reference them only via environment variables or VS Code's `${input:...}` secret-input prompts.
- Confluence publication and GitHub pull request creation are external, shared-system actions and must always require explicit human confirmation before executing, regardless of how automated the rest of the workflow is.
- Hooks that run shell commands (`.github/hooks/*.json`) must be small, auditable, and must not hardcode secrets.
