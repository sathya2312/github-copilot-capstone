---
description: "Trigger the full Agentic SDLC workflow end-to-end for a requirement described directly in Copilot Chat (primary trigger) using the command \"Execute Agentic SDLC Workflow\"."
agent: "orchestrator"
argument-hint: "describe the requirement, then say \"Execute Agentic SDLC Workflow\""
---
Run the complete Agentic SDLC workflow for the requirement given in this chat.

- Chat input is the primary trigger: use the requirement as described directly above. A file in `.github/input/` is only a secondary/optional fallback; if neither is present, ask the user directly for a short user story before continuing.
- Generate a unique Workflow Execution ID (`WF-<UTC yyyyMMddTHHmmss>-<4-char hex>`) before starting Phase 1.
- Drive all 10 phases in order (Requirements → Architecture → Design Review → Implementation Plan → Implementation → Implementation Review → Verification → Reporting → Confluence Publication → Release), delegating each phase to its matching subagent in `.github/agents/`.
- Halt and report if Design Review or Implementation Review records a blocking, unresolved finding.
- Never let Confluence publication or PR creation happen without explicit human confirmation.
- Record a new run-log entry under `.github/workflow-runs/`, following the schema described in [agentic-sdlc-workflow.md](../workflow-runs/agentic-sdlc-workflow.md).
