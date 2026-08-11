---
description: "Compile the three reporting summaries from all completed SDLC phase content, then automatically proceed into Confluence publication (with one human confirmation) for the four required documents."
---
Invoke the `reporting-agent` subagent (via the Task tool) to read all prior phase content for this Workflow Execution ID and produce:

- `execution-summary.md` — what was built and the phase-by-phase outcome
- `workflow-run-summary.md` — per-phase agent/MCP/artifact/approval/timestamp table
- `release-summary.md` — what will ship and known limitations

Use the templates in [artifact-authoring SKILL](../skills/artifact-authoring/SKILL.md).

Once the three summaries are drafted, present them to the user and ask for a single explicit confirmation, then proceed directly to Confluence publication (phase 9) for these four documents:
- `verification-report.md` content
- `review-findings.md` content
- `execution-summary.md` content
- `workflow-run-summary.md` content

Record publication metadata (`page_id`, `page_url`, `published_at`, `publication_status`) per page under `workflow-runs/<run_id>-confluence-publication.json`.
