# Agentic SDLC Framework — Claude Code

A 10-phase Agentic SDLC workflow orchestrated through Claude Code subagents, slash commands, and hooks with mandatory human approval gates.

## Structure

- `.claude/agents/` — subagent personas, one per SDLC phase (`orchestrator`, `requirements-analyst`, `architect`, `design-reviewer`, `implementation-planner`, `developer`, `code-reviewer`, `test-engineer`, `reporting-agent`, `release-manager`).
- `.claude/commands/` — slash commands, one per phase, each delegating to its subagent via the Task tool.
- `.claude/rules/` — coding/documentation/security rules applied across phases.
- `.claude/skills/` — reusable procedures (artifact authoring templates, code-review checklist, test-strategy).
- `.claude/hooks/scripts/` — PowerShell hook scripts wired via `.claude/settings.json`.
- `.claude/input/` — optional drop folder for file-based requirement handoff.
- `src/agentic_sdlc/` — the executable workflow dispatcher (Python) driving the phase state machine.
- `workflow-runs/` — the only on-disk output: one JSON run log per execution, plus Confluence publication metadata. All phase artifacts are generated dynamically in memory and embedded in this log — there is no artifacts folder.
- `mcp-config.json` / `.mcp.json` — MCP server definitions (filesystem, docs, GitHub, Confluence). `.mcp.json` is what Claude Code loads; `mcp-config.json` is what the Python dispatcher reads.

## Running the workflow

Type a requirement in chat and run:

```
/00-run-sdlc-workflow
```

or say "Execute Agentic SDLC Workflow" and describe the feature. The `orchestrator` subagent drives all 10 phases in sequence via the Task tool.

To run the dispatcher directly:

```
python -m agentic_sdlc.dispatcher --command "Execute Agentic SDLC Workflow" --requirement "<requirement text>" --repo-root .
```

## Mandatory human approval gates

The workflow includes **6 mandatory approval checkpoints**, enforced by the `approval-checkpoint` PreToolUse hook. Each gate requires explicit human confirmation before the next phase can proceed:

| Phase | Gate | Condition |
|-------|------|-----------|
| 2. Architecture | **Architecture Review** | Architect output approved before Design Review can start. |
| 3. Design Review | **Design Review Approved** | Design Review verdict must be explicitly approved before Implementation Planning. |
| 4. Implementation Plan | **Implementation Plan** | Implementation plan approved before development begins. |
| 6. Code Review | **Implementation Review** | Code review approved verdict before Verification can start. |
| 7. Verification | **Verification Results** | Test results approved before Reporting phase. |
| 10. Release | **Release/PR Generation** | PR creation explicitly confirmed before GitHub PR is opened. |

**How approvals work:**

1. When Claude Code invokes a gated agent via the Task tool, the `approval-checkpoint` hook intercepts the call.
2. The hook detects the gated agent type and forces an "ask" permission decision.
3. Claude Code prompts the user for approval, displaying the gate reason.
4. **If approved**: the agent executes normally and continues to the next phase.
5. **If denied**: the workflow stops immediately and does not proceed to the next phase.

All approvals are tracked in the workflow run log under each phase's `approval_status` field.

## Security

See [.claude/rules/security-baseline.md](.claude/rules/security-baseline.md). Never hardcode MCP credentials; always resolve via environment variables.
