# Agentic SDLC Framework

This repository is organized as an **Agentic SDLC Framework**: a self-contained set of Copilot agents, prompts, instructions, skills, hooks, and MCP integrations that drive a requirement — entered directly in Copilot Chat — through the full software delivery lifecycle, with committed, auditable artifacts and optional Confluence/GitHub publication at every step.

The sample implementation currently in `.github/src/` (`doc-sync`, an automated documentation-sync CLI) is the first product built through this framework; its artifacts live under [.github/artifacts/](.github/artifacts/) and its run history is logged under [.github/workflow-runs/](.github/workflow-runs/).

## Folder Structure

```
.github/
  agents/           10 custom agent personas: orchestrator + 9 SDLC roles
  prompts/          Slash-command prompts, one per phase (00 = trigger, 01-10 = phases)
  instructions/     Always/on-demand guidance applied across phases
  skills/           Reusable, multi-step workflows with bundled templates
  hooks/            Deterministic lifecycle automation (input watch, guard rails, artifact logging)
  mcp/              MCP server configuration templates (Filesystem, Documentation, GitHub, Confluence)
  artifacts/        Committed output of each SDLC phase, including reporting/
  workflow-runs/    Orchestrator workflow definition + JSON run logs (schema v2, MCP-aware)
  input/            Optional/secondary requirement drop point (chat is the primary trigger)
  src/, tests/      The implementation produced by the framework
  docs/             Generated product documentation (e.g. API_REFERENCE.md)
.vscode/
  mcp.json          Live MCP server wiring for VS Code (secrets via ${input:...} prompts)
```

## Agentic SDLC Architecture

Ten phases, each owned by one specialist agent, coordinated by a single orchestrator:

```mermaid
flowchart LR
    U["User Requirement\nvia Copilot Chat"] --> O[Orchestrator]
    O --> R[Requirements Agent]
    R --> A[Architecture Agent]
    A --> D[Design Review Agent]
    D -->|Blocked| A
    D -->|Approved| P[Planning Agent]
    P --> DEV[Developer Agent]
    DEV --> IR[Implementation Review Agent]
    IR -->|Blocking findings| DEV
    IR -->|Approved| T[Test Agent]
    T --> REP[Reporting Agent]
    REP --> CONF[Confluence MCP]
    CONF --> RM[Release Manager]
    RM --> GH[GitHub MCP]
```

Every phase writes exactly one artifact under `.github/artifacts/<phase>/` (see [.github/workflow-runs/agentic-sdlc-workflow.md](.github/workflow-runs/agentic-sdlc-workflow.md) for the full phase table), so the whole run is traceable end to end without re-reading chat history.

## MCP Architecture

| MCP Server | Config | Used By | Purpose |
|---|---|---|---|
| Filesystem MCP | [.github/mcp/filesystem-mcp.json](.github/mcp/filesystem-mcp.json) | Requirements, Architecture, Planning, Developer, Implementation Review, Test agents | Read/write `.github/src`, `.github/tests`, `.github/artifacts` |
| Documentation MCP | [.github/mcp/documentation-mcp.json](.github/mcp/documentation-mcp.json) | Requirements, Architecture, Design Review, Reporting agents | Read/write `.github/docs`, `.github/artifacts` for grounding and report compilation |
| GitHub MCP | [.github/mcp/github-mcp.json](.github/mcp/github-mcp.json) | Developer, Implementation Review, Release Manager agents | Branch/commit/PR operations |
| Confluence MCP | [.github/mcp/confluence-mcp.json](.github/mcp/confluence-mcp.json) | Reporting agent | Publishing summary pages to a Confluence space |

These are **configuration templates** — see [.github/mcp/README.md](.github/mcp/README.md) for setup. VS Code loads the live, functional versions from [.vscode/mcp.json](.vscode/mcp.json), which prompts for credentials via `${input:...}` rather than storing them in any committed file.

## Workflow Trigger Process

- **Primary trigger: Copilot Chat.** Describe the requirement directly in chat, then issue the command **"Execute Agentic SDLC Workflow"**.
- The orchestrator ([.github/agents/orchestrator.agent.md](.github/agents/orchestrator.agent.md)) captures the requirement text verbatim and generates a unique **Workflow Execution ID** (`WF-<UTC timestamp>-<hex>`) before starting Phase 1.
- **Secondary/optional path**: a requirement file may still be dropped in [.github/input/](.github/input/) for async handoff — never required. A `SessionStart` hook ([.github/hooks/session-start-input-watch.json](.github/hooks/session-start-input-watch.json)) just reminds the user if one is pending; it does not itself trigger execution.
- Any single phase can also be run standalone (e.g., just re-run Design Review) via its prompt/agent directly instead of the full orchestrator.

## Agent Responsibilities

| # | Agent | File | Purpose | MCP Used | Approval Checkpoint |
|---|---|---|---|---|---|
| 0 | Orchestrator | [orchestrator.agent.md](.github/agents/orchestrator.agent.md) | Drives all 10 phases, mints the Workflow Execution ID, logs the run | Filesystem, Documentation, GitHub, Confluence | Enforces every checkpoint below |
| 1 | Requirements Analyst | [requirements-analyst.agent.md](.github/agents/requirements-analyst.agent.md) | Captures FR/NFR/assumptions from chat | Filesystem, Documentation | Human confirms scope |
| 2 | Architecture Agent | [architect.agent.md](.github/agents/architect.agent.md) | Component diagram, data flow, tech choices | Filesystem, Documentation | — |
| 3 | Design Review Agent | [design-reviewer.agent.md](.github/agents/design-reviewer.agent.md) | Risk/Gap/Decision review | Filesystem, Documentation | **Human confirms Approved verdict** |
| 4 | Implementation Planner | [implementation-planner.agent.md](.github/agents/implementation-planner.agent.md) | Dependency-ordered task list | Filesystem | — |
| 5 | Developer Agent | [developer.agent.md](.github/agents/developer.agent.md) | Implements the next unblocked task | Filesystem, GitHub | **Human reviews each code change** |
| 6 | Implementation Review Agent | [code-reviewer.agent.md](.github/agents/code-reviewer.agent.md) | 7-point code review checklist | Filesystem, GitHub | **Blocking findings return to Developer** |
| 7 | Test Engineer | [test-engineer.agent.md](.github/agents/test-engineer.agent.md) | Runs/generates verification suite | Filesystem | Must pass to proceed |
| 8 | Reporting Agent | [reporting-agent.agent.md](.github/agents/reporting-agent.agent.md) | Compiles execution/run/release summaries | Documentation, Confluence | **Human confirms before Confluence publish** |
| 9 | Release Manager | [release-manager.agent.md](.github/agents/release-manager.agent.md) | Drafts PR description, prepares the PR | GitHub, Filesystem | **Human approves before PR is opened** |

## Human-in-the-Loop Approval Process

The workflow is automated but never unattended at points that matter:

1. **Requirements** — human confirms the captured FR/NFR scope is accurate.
2. **Design Review** — human confirms the Approved verdict; a Blocked verdict routes back to the Architecture Agent automatically.
3. **Implementation** — human reviews every code change the Developer Agent makes.
4. **Implementation Review** — blocking findings automatically route back to the Developer Agent.
5. **Confluence Publication** — human must explicitly confirm before any page is published externally.
6. **Release** — human must explicitly approve before the Release Manager opens/pushes a pull request via GitHub MCP.

These are enforced in the orchestrator's `Constraints` section and mirrored as `human_approval_status` values (`not_required` / `pending` / `approved` / `blocked`) in the run log.

## Confluence MCP Setup

The Confluence MCP integration uses [mcp-atlassian](https://github.com/sooperset/mcp-atlassian) 0.23.0, verified installed in this environment.

### Installation (required once per Python environment)

```powershell
# 1. Install mcp-atlassian
python -m pip install mcp-atlassian

# 2. Install uv (needed for portable cross-PATH invocation)
python -m pip install uv

# 3. Verify the server starts correctly
python -m uv tool run mcp-atlassian --help
```

Expected output on step 3:
```
Usage: mcp-atlassian [OPTIONS]
  MCP Atlassian Server - Jira and Confluence functionality for MCP
  ...
```

### Authentication

| What you need | Where to get it |
|---|---|
| **Confluence base URL** | Your Atlassian Cloud URL, e.g. `https://yourteam.atlassian.net` |
| **Confluence username** | Your Atlassian account email address |
| **Confluence API token** | Create at [id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens) |

Credentials are **never stored in any committed file**. VS Code prompts for them interactively via the `${input:...}` entries in [.vscode/mcp.json](.vscode/mcp.json) when the Confluence MCP server starts. VS Code holds them in its own encrypted secret storage for the session only.

### Credential prompts (when the Confluence server starts in VS Code)

| Prompt | What to enter |
|---|---|
| `confluence_url` | `https://yourteam.atlassian.net` |
| `confluence_username` | your email |
| `confluence_api_token` | your API token (password field — not visible) |

### Verification

Run the health check script to verify all three conditions before relying on Confluence publication in a real workflow run:

```powershell
.\.github\mcp\scripts\confluence-health-check.ps1
```

Checks performed:
1. **Server reachable** — `python -m uv tool run mcp-atlassian --help` exits 0
2. **Authentication** — `GET /rest/api/user/current` returns your account
3. **Page creation** — creates a small test page in a space you specify; leaves it in Confluence for manual inspection/deletion

Results are written to `.github/workflow-runs/health-check-<timestamp>.json`.

To skip the page-creation step (checks 1 and 2 only):
```powershell
.\.github\mcp\scripts\confluence-health-check.ps1 -SkipPageCreation
```

## Confluence Publication Workflow

1. **Automatic routing**: after phase 7 (Verification), the orchestrator automatically invokes the Reporting Agent (phase 8), which drafts the three summary documents and then proceeds directly to the Confluence publication step — no additional manual trigger is needed.
2. **Single confirmation gate**: the Reporting Agent presents the summaries to the user and waits for one explicit confirmation before any external action.
3. **Exactly four documents** are published per run:
   - `verification-report.md` → Confluence page "Verification Report - `<run_id>`"
   - `review-findings.md` → Confluence page "Review Findings - `<run_id>`"
   - `execution-summary.md` → Confluence page "Execution Summary - `<run_id>`"
   - `workflow-run-summary.md` → Confluence page "Workflow Run Summary - `<run_id>`"
4. **Metadata recorded per page** in `.github/workflow-runs/<run_id>-confluence-publication.json`:
   ```json
   { "page_id": "...", "page_url": "...", "published_at": "...", "publication_status": "published | failed | skipped" }
   ```
5. If the user declines confirmation, all pages record `publication_status: skipped` with `page_id: null` and `page_url: null`.

## Confluence Publishing Flow

1. The **Reporting Agent** (phase 8) compiles `execution-summary.md`, `workflow-run-summary.md`, and `release-summary.md` under [.github/artifacts/reporting/](.github/artifacts/reporting/).
2. It automatically proceeds to Confluence publication (phase 9) — the user sees the summaries and is asked for a **single explicit confirmation** before any external publish action runs.
3. Once confirmed, the Reporting Agent publishes exactly **four documents** (verification-report, review-findings, execution-summary, workflow-run-summary) to the configured Confluence space via the Confluence MCP.
4. Publication metadata (`page_id`, `page_url`, `published_at`, `publication_status` per page) is recorded per-run in `.github/workflow-runs/<run_id>-confluence-publication.json` (see the `confluence_publication` object in [run-WF-EXAMPLE-mcp-schema.json](.github/workflow-runs/run-WF-EXAMPLE-mcp-schema.json)).
5. If the user declines, all pages record `publication_status: skipped` with null IDs/URLs — nothing is published silently.

## End-to-End Workflow Diagram

```mermaid
flowchart TD
    A["User enters requirement in Copilot Chat\n+ 'Execute Agentic SDLC Workflow'"] --> B[Orchestrator generates Workflow Execution ID]
    B --> C[Requirements Analysis]
    C --> D[Architecture Design]
    D --> E[Design Review]
    E -->|Blocked| D
    E -->|Approved| F[Implementation Planning]
    F --> G[Development]
    G --> H[Implementation Review]
    H -->|Blocking| G
    H -->|Approved| I[Testing]
    I --> J[Reporting]
    J --> K[Confluence Publication]
    K --> L[Pull Request Preparation]
    L --> M["Workflow Run Log\n.github/workflow-runs/"]
```

## Reusable Instructions & Skills

- **Instructions** (`.github/instructions/`) — always-relevant guidance: general SDLC conventions, Python coding standards, documentation style, and a security baseline (now including MCP credential handling rules).
- **Skills** (`.github/skills/`) — bundled, on-demand workflows: `artifact-authoring` (templates for every artifact type, including the 3 new reporting templates), `code-review-checklist` (Risk/Gap/Decision + the 7-point code-review rubric), and `test-strategy` (unit/integration/content-quality test planning).
- **Hooks** (`.github/hooks/`) — deterministic automation: watch `.github/input/` on session start, block destructive commands before they run, and log artifact writes for traceability.

## Running the Sample Implementation

The `doc-sync` CLI produced by a completed run of this framework can be exercised directly:

```powershell
python -m pytest -v
python -m doc_sync.cli sync --root .github/src/doc_sync --output .github/docs/API_REFERENCE.md
python -m doc_sync.cli check --root .github/src/doc_sync --output .github/docs/API_REFERENCE.md
```
