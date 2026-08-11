---
description: "Generate and run a comprehensive verification suite (unit, integration, content-quality) and report results."
---
Invoke the `test-engineer` subagent (via the Task tool) to run the automated test suite and a manual end-to-end demo, then produce `verification-report.md` content using [test-strategy SKILL](../skills/test-strategy/SKILL.md):

- Environment details
- Automated test suite results (per file, pass/fail counts)
- Manual integration / CI-gate demo transcript
- Content-quality check of generated output
- Verification outcome
