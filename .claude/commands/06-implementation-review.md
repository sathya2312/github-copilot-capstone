---
description: "Perform a structured code review against the Correctness/Security/Error Handling/Test Coverage/Code Clarity/DRY/Dependency Safety checklist."
---
Invoke the `code-reviewer` subagent (via the Task tool) to review the implementation in `src/` against the `requirements.md` and `architecture.md` content, then produce `review-findings.md` content using the checklist in [code-review-checklist SKILL](../skills/code-review-checklist/SKILL.md):

- Correctness, Security, Error Handling, Test Coverage, Code Clarity, DRY Principle, Dependency Safety
- Evidence for each Pass/Fail
- Action items before merge
- Explicit Review Outcome

Blocking findings return control to the Developer Agent before Testing can proceed.

**Human approval checkpoint:** an Approved verdict must be explicitly confirmed by a human before Verification proceeds.
