# Input Folder

This folder is one of two ways to hand a requirement to the Agentic SDLC Framework:

- **Prefer chat**: just describe the feature/user story directly in chat and run the `00-run-sdlc-workflow` prompt (or the `orchestrator`/`requirements-analyst` agent) — no file needed. The agent will ask clarifying questions live and draft `requirements.md` from the conversation.
- **Or drop a file here** for an async/batch-style handoff, e.g. `input/my-feature.md`.

## How to use (file-based)

1. Add a Markdown (or text) file describing the feature/user story, e.g. `input/my-feature.md`.
2. Run the `00-run-sdlc-workflow` prompt ([.github/prompts/00-run-sdlc-workflow.prompt.md](../prompts/00-run-sdlc-workflow.prompt.md)) in chat, or select the `orchestrator` agent and point it at your file.
3. The orchestrator drives all 8 SDLC phases and writes artifacts under [.github/artifacts/](../artifacts/), plus a run log under [.github/workflow-runs/](../workflow-runs/).

See [sample-requirement.md](./sample-requirement.md) for an example of the expected level of detail — a short user story is enough, since the Requirements Analyst agent will ask clarifying questions for anything ambiguous.
