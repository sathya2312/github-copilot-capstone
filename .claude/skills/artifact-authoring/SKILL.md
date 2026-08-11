---
name: artifact-authoring
description: 'Use when drafting or updating any SDLC artifact (requirements, architecture, design review, implementation plan, review findings, verification report, execution summary, workflow-run summary, release summary, PR description) to keep structure and section headings consistent across phases.'
---

# Artifact Authoring

## When to Use
- Any agent drafting or updating phase output content (embedded in the workflow run log, never written to an artifacts folder).

## Procedure
1. Identify which phase you're authoring for.
2. Copy the matching template from `./assets/`:
   - [requirements-template.md](./assets/requirements-template.md)
   - [architecture-template.md](./assets/architecture-template.md)
   - [design-review-template.md](./assets/design-review-template.md)
   - [impl-plan-template.md](./assets/impl-plan-template.md)
   - [review-findings-template.md](./assets/review-findings-template.md)
   - [verification-report-template.md](./assets/verification-report-template.md)
   - [execution-summary-template.md](./assets/execution-summary-template.md)
   - [workflow-run-summary-template.md](./assets/workflow-run-summary-template.md)
   - [release-summary-template.md](./assets/release-summary-template.md)
   - [pr-description-template.md](./assets/pr-description-template.md)
3. Fill in every section — do not delete a section heading just because it's empty; write "None" or "Not Found" instead.
4. Reference by logical name the prior phase output this one depends on.
5. Return the content for the `PhaseRecord` — it is embedded in the workflow run log, not written to a file.

## Core Principle
Consistent structure across runs makes artifacts diffable and lets the orchestrator and reviewers scan them predictably.
