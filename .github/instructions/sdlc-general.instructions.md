---
description: "General Agentic SDLC conventions: artifact locations, phase gating, and traceability rules that apply to every phase of the workflow."
applyTo: "**"
---
# Agentic SDLC — General Conventions

- Every phase writes its artifact under `.github/artifacts/<phase>/`, never at the repo root.
- Do not start a phase whose predecessor's artifact does not exist yet (see `.github/workflow-runs/agentic-sdlc-workflow.md` for the phase order).
- Design Review (`design-review.md`) must record an explicit **Approved** or **Blocked** outcome; implementation planning cannot start while Blocked.
- Cross-reference other artifacts with relative Markdown links so the chain stays navigable.
- Every SDLC stage must produce a committed, human-readable Markdown (or JSON, for run logs) artifact — no stage is "done" without a corresponding file.
