---
name: code-review-checklist
description: 'Use when performing a design review or code review and you need the standard Agentic SDLC checklist categories (Risk/Gap/Decision for design; Correctness/Security/Error Handling/Test Coverage/Code Clarity/DRY/Dependency Safety for code) and how to grade each one.'
---

# Code & Design Review Checklist

## When to Use
- `design-reviewer` agent reviewing an architecture.
- `code-reviewer` agent reviewing an implementation.

## Design Review Categories

| Tag | Meaning |
|---|---|
| Risk | Could cause a defect or failure if unaddressed. |
| Gap | Architecture doesn't specify behavior for a case. |
| Decision | An explicit choice made to resolve a Risk/Gap. |

Each finding needs: what was found, and its resolution (Accepted with mitigation / Decision / Deferred as out-of-scope).

## Code Review Categories

| Area | Question |
|---|---|
| Correctness | Does each component behave as specified in requirements/architecture? |
| Security | Are secrets excluded from output? Is external input validated? Is untrusted content only statically analyzed, never executed? |
| Error Handling | Are API failures, missing files, and empty inputs handled gracefully (no unhandled crashes)? |
| Test Coverage | Do tests cover the happy path AND edge/"Not Found"/missing-field cases? |
| Code Clarity | Are names self-explanatory? Is logic followable without comments? |
| DRY Principle | Is there duplicated logic that should be a shared helper? |
| Dependency Safety | Any known-vulnerable third-party package versions introduced? |

## Grading

Mark each area Pass, Pass with noted gap, or Fail (blocking). A review can only reach **Approved** with zero blocking Fails.
