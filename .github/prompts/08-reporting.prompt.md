---
description: "Compile the three reporting summaries from all completed SDLC artifacts, then automatically proceed into Confluence publication (with one human confirmation) for the four required documents."
agent: "reporting-agent"
---
Read every artifact under [.github/artifacts/](../artifacts/) for this Workflow Execution ID and produce, under `.github/artifacts/reporting/`:

- `execution-summary.md` — what was built and the phase-by-phase outcome
- `workflow-run-summary.md` — per-phase agent/MCP/artifact/approval/timestamp table
- `release-summary.md` — what will ship and known limitations

Use the templates in [artifact-authoring SKILL](../skills/artifact-authoring/SKILL.md).

Once the three summaries are drafted, present them to the user and ask for a single explicit confirmation, then proceed directly to Confluence publication (phase 9) for these four documents:
- `.github/artifacts/verification/verification-report.md`
- `.github/artifacts/code-review/review-findings.md`
- `.github/artifacts/reporting/execution-summary.md`
- `.github/artifacts/reporting/workflow-run-summary.md`

Record publication metadata (`page_id`, `page_url`, `published_at`, `publication_status`) per page under `.github/workflow-runs/<run_id>-confluence-publication.json`.
