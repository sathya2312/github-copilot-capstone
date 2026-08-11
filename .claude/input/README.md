# Input Folder

This folder is one of two ways to hand a requirement to the Agentic SDLC Framework:

- **Prefer chat**: just describe the feature/user story directly in chat and run the `/00-run-sdlc-workflow` command (or the `orchestrator`/`requirements-analyst` subagent) — no file needed. The agent will ask clarifying questions live and draft `requirements.md` from the conversation.
- **Or drop a file here** for an async/batch-style handoff, e.g. `.claude/input/my-feature.md`.

## How to use (file-based)

1. Add a Markdown (or text) file describing the feature/user story, e.g. `.claude/input/my-feature.md`.
2. Run the `/00-run-sdlc-workflow` command ([.claude/commands/00-run-sdlc-workflow.md](../commands/00-run-sdlc-workflow.md)) in chat, or invoke the `orchestrator` subagent and point it at your file.
3. The orchestrator drives all 10 SDLC phases and generates output dynamically, logged in the workflow run log under [workflow-runs/](../../workflow-runs/).

See [sample-requirement.md](./sample-requirement.md) for an example of the expected level of detail — a short user story is enough, since the Requirements Analyst agent will ask clarifying questions for anything ambiguous.
