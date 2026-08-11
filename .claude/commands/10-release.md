---
description: "Draft a pull request description (Summary, Changes Made, Test Evidence, Known Limitations, Reviewer Checklist) from completed SDLC phase content, and prepare the PR via GitHub MCP after human approval."
---
Invoke the `release-manager` subagent (via the Task tool) to read all prior phase content, including the reporting summaries, and produce `pull-request-description.md` content:

- Summary
- Changes Made (file list with one-line descriptions)
- Test Evidence (pulled from `verification-report.md` content)
- Known Limitations
- Reviewer Checklist

Ask the user to explicitly approve before using the GitHub MCP to prepare the pull request — never open/push it silently.

**Human approval checkpoint (mandatory):** PR creation must not run without explicit human confirmation immediately prior — enforced by the `approval-checkpoint` hook.
