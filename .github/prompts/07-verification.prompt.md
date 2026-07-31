---
description: "Generate and run a comprehensive verification suite (unit, integration, content-quality) and report results."
agent: "test-engineer"
---
Run the automated test suite and a manual end-to-end demo, then produce `.github/artifacts/verification/verification-report.md` using [test-strategy SKILL](../skills/test-strategy/SKILL.md):

- Environment details
- Automated test suite results (per file, pass/fail counts)
- Manual integration / CI-gate demo transcript
- Content-quality check of generated output
- Verification outcome
