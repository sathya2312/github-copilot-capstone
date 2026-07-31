# Agentic SDLC Workflow — Orchestrator Definition

> Defines how the Agentic SDLC Framework in this repository is triggered end-to-end, how each phase hands off to the next, and how MCP servers and Confluence publication fit into the pipeline.

## Trigger (Chat-Primary)

- **Chat input is the primary and default trigger.** The user describes a requirement directly in Copilot Chat and issues the command **"Execute Agentic SDLC Workflow"**. No file is required.
- **File intake is secondary/optional only** — a user may still drop a requirement file into [`input/`](../input/) (see [input/README.md](../input/README.md)) for an async/batch-style handoff, but the orchestrator must never require it.

Either way:

1. The user runs the `00-run-sdlc-workflow` prompt (`.github/prompts/00-run-sdlc-workflow.prompt.md`), or manually selects the `orchestrator` custom agent (`.github/agents/orchestrator.agent.md`) in chat, then issues **"Execute Agentic SDLC Workflow"**.
2. The orchestrator captures the requirement text verbatim and generates a unique **Workflow Execution ID**: `WF-<UTC yyyyMMddTHHmmss>-<4-char hex>` (e.g. `WF-20260731T193000-a1b2`).
3. If no requirement was given in chat and `.github/input/` is empty, the orchestrator/`requirements-analyst` asks the user directly for a short user story before Phase 1 starts.
4. A `SessionStart` hook (`.github/hooks/session-start-input-watch.json`) surfaces any pending, unprocessed files in `.github/input/` as a reminder — this is a convenience, not the trigger itself.

## MCP Architecture

Four MCP servers, defined in [.github/mcp/](../mcp/) and wired for live use in [.vscode/mcp.json](../../.vscode/mcp.json):

| MCP Server | Config | Purpose |
|---|---|---|
| Filesystem MCP | [filesystem-mcp.json](../mcp/filesystem-mcp.json) | Read/write `.github/src`, `.github/tests`, `.github/artifacts` |
| Documentation MCP | [documentation-mcp.json](../mcp/documentation-mcp.json) | Read/write `.github/docs`, `.github/artifacts` for grounding and report compilation |
| GitHub MCP | [github-mcp.json](../mcp/github-mcp.json) | Repository, issue, and pull request operations |
| Confluence MCP | [confluence-mcp.json](../mcp/confluence-mcp.json) | Publish summary pages to a Confluence space |

## Phase Sequence (10 Phases)

| # | Phase | Agent | Prompt | MCP Used | Reads | Writes |
|---|-------|-------|--------|----------|-------|--------|
| 1 | Requirements | `requirements-analyst` | `01-requirements-intake.prompt.md` | Filesystem, Documentation | Chat input / `.github/input/<requirement>.md` | `.github/artifacts/requirements/requirements.md` |
| 2 | Architecture | `architect` | `02-architecture-design.prompt.md` | Filesystem, Documentation | requirements.md | `.github/artifacts/architecture/architecture.md` |
| 3 | Design Review | `design-reviewer` | `03-design-review.prompt.md` | Filesystem, Documentation | architecture.md | `.github/artifacts/design-review/design-review.md` |
| 4 | Implementation Plan | `implementation-planner` | `04-implementation-planning.prompt.md` | Filesystem | architecture + design-review | `.github/artifacts/implementation-plan/impl-plan.md` |
| 5 | Implementation | `developer` | `05-implementation.prompt.md` | Filesystem, GitHub | impl-plan.md | `.github/src/`, `.github/tests/` |
| 6 | Implementation Review | `code-reviewer` | `06-implementation-review.prompt.md` | Filesystem, GitHub | `.github/src/`, requirements, architecture | `.github/artifacts/code-review/review-findings.md` |
| 7 | Verification | `test-engineer` | `07-verification.prompt.md` | Filesystem | `.github/src/`, `.github/tests/` | `.github/artifacts/verification/verification-report.md` |
| 8 | Reporting | `reporting-agent` | `08-reporting.prompt.md` | Documentation | all prior artifacts | `.github/artifacts/reporting/*.md` |
| 9 | Confluence Publication | `reporting-agent` | `09-confluence-publication.prompt.md` | Confluence | reporting summaries | Confluence pages + publication metadata in `.github/workflow-runs/` |
| 10 | Release | `release-manager` | `10-release.prompt.md` | GitHub, Filesystem | all artifacts | `.github/artifacts/release/pull-request-description.md` |

## Gating Rules

- Phase *N* cannot start until phase *N-1*'s artifact exists.
- Design Review (phase 3) must record an explicit **Approved** outcome, confirmed by a human. A **Blocked** outcome sends control back to the Architect (phase 2).
- Implementation Review (phase 6) blocking findings return control to the Developer (phase 5) before Verification (phase 7) starts.
- Confluence Publication (phase 9) requires **explicit human confirmation** before any page is published.
- Release (phase 10) requires **explicit human approval** before a pull request is actually opened/pushed via GitHub MCP.

## Run Logging (Schema v2)

Each run appends a JSON entry to `.github/workflow-runs/`, named by its Workflow Execution ID. Every entry records, per phase:

- `run_id` — the Workflow Execution ID
- `requirement_received` — the verbatim requirement text captured from chat
- `agent_executed`
- `mcp_used`
- `artifact_generated`
- `human_approval_status` (`not_required` / `pending` / `approved` / `blocked`)
- `timestamp`
- `workflow_completion_status` (`in_progress` / `completed` / `blocked`)

See [run-WF-EXAMPLE-mcp-schema.json](./run-WF-EXAMPLE-mcp-schema.json) for a worked example of this schema. The original pre-MCP sample, [run-20260731-000001.json](./run-20260731-000001.json), is kept as the legacy (v1) schema reference. Confluence publication metadata (page titles, IDs/URLs, publish timestamp) is stored in the same run entry under a `confluence_publication` object. A `PostToolUse` hook (`.github/hooks/posttooluse-log-artifact.json`) traces artifact writes as they happen.

## Manual Phase Invocation

Any phase can also be run standalone (e.g., to redo just Design Review) by invoking its prompt/agent directly instead of the orchestrator — useful when iterating on a single phase without re-running the whole pipeline.
