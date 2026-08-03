---
name: test-strategy
description: 'Use when planning or writing the verification suite for an SDLC artifact — deciding what unit tests, integration tests, and content-quality checks are needed, and how to report results in verification-report.md.'
---

# Test Strategy

## When to Use
- `test-engineer` agent generating or running tests for the Verification phase.

## Test Layers

1. **Unit tests** — one component in isolation (e.g., scanner parses a fixture file correctly).
2. **Integration tests** — multiple components together (e.g., full sync → check round trip, drift detection).
3. **Content-quality check** — inspect the actual generated output artifact (not just exit codes): coverage summary present, deterministic ordering, missing items marked rather than omitted, no secrets/absolute paths leaked.

## Required Scenarios

- Happy path (documented/complete input).
- Edge case: missing/empty/"Not Found" fields.
- Error resilience: malformed input file, missing root/output path.
- Determinism: identical input produces byte-identical output.

## Reporting

Use [verification-report-template.md](../artifact-authoring/assets/verification-report-template.md): environment, automated results table, manual demo transcript, content-quality checklist, explicit outcome.
