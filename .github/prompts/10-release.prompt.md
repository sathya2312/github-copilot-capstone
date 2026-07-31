---
description: "Draft a pull request description (Summary, Changes Made, Test Evidence, Known Limitations, Reviewer Checklist) from completed SDLC artifacts, and prepare the PR via GitHub MCP after human approval."
agent: "release-manager"
---
Read all artifacts under [.github/artifacts/](../artifacts/), including [.github/artifacts/reporting/](../artifacts/reporting/), and produce `.github/artifacts/release/pull-request-description.md`:

- Summary
- Changes Made (file list with one-line descriptions)
- Test Evidence (pulled from [verification-report.md](../artifacts/verification/verification-report.md))
- Known Limitations
- Reviewer Checklist

Ask the user to explicitly approve before using the GitHub MCP ([.github/mcp/github-mcp.json](../mcp/github-mcp.json)) to prepare the pull request — never open/push it silently.
