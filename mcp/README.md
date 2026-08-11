# MCP Servers — Agentic SDLC Framework

This folder documents the four Model Context Protocol (MCP) servers used by the Agentic SDLC Framework's agents. These are **configuration templates** — they define the correct server shape but require you to install the actual server package and supply your own credentials before they're functional. Nothing here is pre-installed or pre-authenticated.

| Server | File | Used By (agents) | Purpose |
|---|---|---|---|
| Filesystem MCP | [filesystem-mcp.json](./filesystem-mcp.json) | requirements-analyst, architect, implementation-planner, developer, code-reviewer, test-engineer | Read/write access to `src`, `tests`, `workflow-runs` |
| Documentation MCP | [documentation-mcp.json](./documentation-mcp.json) | requirements-analyst, architect, design-reviewer, reporting-agent | Read/write access scoped to `docs` and `workflow-runs` for documentation grounding and report compilation |
| GitHub MCP | [github-mcp.json](./github-mcp.json) | developer, code-reviewer, release-manager | Repository, issue, and pull request operations |
| Confluence MCP | [confluence-mcp.json](./confluence-mcp.json) | reporting-agent | Publishing summary pages to a Confluence space |

## Setup

1. **Filesystem / Documentation MCP** — both use the official [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) reference package via `npx`. No credentials needed; only a root path, which is already scoped to this repository.
2. **GitHub MCP** — requires a GitHub Personal Access Token with `repo` scope, supplied via the `GITHUB_MCP_PAT` environment variable. Never write the token into any `.json` file.
3. **Confluence MCP** — modeled on the open-source [`mcp-atlassian`](https://github.com/sooperset/mcp-atlassian) project. Requires `CONFLUENCE_URL`, `CONFLUENCE_USERNAME`, `CONFLUENCE_PERSONAL_TOKEN`, and `CONFLUENCE_SPACE` environment variables. Verify the current package name/version before installing — Confluence/Atlassian MCP servers are an active area with multiple community implementations.

## How Claude Code Loads These

These `mcp/*.json` files are **reference documentation** for the framework. Claude Code itself reads live MCP server definitions from `.mcp.json` at the repository root — see that file for the version that's actually wired up. The workflow dispatcher (`src/agentic_sdlc`) reads its own copy from `mcp-config.json`, also at the repository root.

## Security

Per [security-baseline.md](../.claude/rules/security-baseline.md): MCP credentials must never be hardcoded in any committed file. Always use environment variables, never literal secret values.
