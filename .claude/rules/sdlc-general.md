---
description: "General Agentic SDLC conventions: dynamic output, phase gating, and traceability rules that apply to every phase of the workflow."
applyTo: "**"
---
# Agentic SDLC — General Conventions

- Every phase produces its output dynamically in memory (`PhaseRecord.content`) and must be persisted to the run log (`workflow-runs/run-<run_id>.json`) immediately on completion — never written to a separate artifacts folder, and never left only in an agent's live context.
- Downstream agents (e.g. `reporting-agent`) read prior phase content from the persisted run log, not from another agent's memory. An agent invoked independently of the orchestrator must treat a missing or incomplete run log entry as missing input, not fabricate substitute content.
- Do not start a phase whose predecessor's output has not been produced yet (see the 10-phase order in `.claude/agents/orchestrator.md`).
- Design Review (`design-review.md`) must record an explicit **Approved** or **Blocked** outcome; implementation planning cannot start while Blocked, and an Approved verdict requires explicit human confirmation (see the Design Review approval checkpoint).
- Cross-reference other phases' output by logical name so the chain stays navigable.
- Every SDLC stage must produce human-readable Markdown (or JSON, for run logs) content — no stage is "done" without corresponding content recorded on its `PhaseRecord`.
