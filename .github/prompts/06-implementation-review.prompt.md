---
description: "Perform a structured code review against the Correctness/Security/Error Handling/Test Coverage/Code Clarity/DRY/Dependency Safety checklist."
agent: "code-reviewer"
---
Review the implementation in `.github/src/` against [requirements.md](../artifacts/requirements/requirements.md) and [architecture.md](../artifacts/architecture/architecture.md), then produce `.github/artifacts/code-review/review-findings.md` using the checklist in [code-review-checklist SKILL](../skills/code-review-checklist/SKILL.md):

- Correctness, Security, Error Handling, Test Coverage, Code Clarity, DRY Principle, Dependency Safety
- Evidence for each Pass/Fail
- Action items before merge
- Explicit Review Outcome

Blocking findings return control to the Developer Agent before Testing can proceed.
