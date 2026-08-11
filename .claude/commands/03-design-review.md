---
description: "Conduct a structured senior design review of architecture.md, recording risks, gaps, and decisions."
---
Invoke the `design-reviewer` subagent (via the Task tool) to review the `architecture.md` content and produce `design-review.md` content:

- Review method (what was evaluated)
- Findings table: # | Type (Risk/Gap/Decision) | Finding | Resolution
- Architecture updates made as a result
- Residual risks carried forward (non-blocking)
- Explicit Review Outcome: Approved / Blocked

Use the checklist in [code-review-checklist SKILL](../skills/code-review-checklist/SKILL.md) for evaluation categories.

**Human approval checkpoint:** an Approved verdict must be explicitly confirmed by a human before Implementation Planning starts.
