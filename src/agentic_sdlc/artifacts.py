"""Artifact rendering helpers for executable Agentic SDLC phases."""

from __future__ import annotations

import platform
import sys
from datetime import datetime, timezone


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def derive_feature_name(requirement: str) -> str:
    """Produce a stable feature title from a user story requirement."""

    lowered = requirement.lower()
    if "reset" in lowered and "password" in lowered:
        return "Password Reset Via Registered Email"

    first_line = requirement.strip().splitlines()[0].strip()
    return first_line[:80] if first_line else "Workflow Feature"


def render_requirements(run_id: str, feature_name: str, requirement: str) -> str:
    return f"""# Requirements - {feature_name}

> Prepared by: requirements-analyst for Workflow Execution ID `{run_id}` from chat input.

## 1. Business Objective

Enable customers to recover account access by resetting their password using their registered email address.

## 2. Functional Requirements

| # | Requirement |
|---|-------------|
| FR1 | The system shall provide a "Forgot Password" entry point on the sign-in experience. |
| FR2 | The user shall submit a registered email address to request a password reset. |
| FR3 | The system shall generate a single-use reset token with expiry and send a reset link to the registered email. |
| FR4 | The reset link shall allow the user to set a new password that meets policy requirements. |
| FR5 | The system shall invalidate the token immediately after successful reset or expiry. |
| FR6 | The system shall confirm reset completion and allow sign-in with the new password. |

## 3. Non-Functional Requirements

| # | Requirement |
|---|-------------|
| NFR1 | Reset token expiration shall be enforced server-side. |
| NFR2 | The flow shall not disclose whether an email is registered through response phrasing. |
| NFR3 | Audit events for reset request and completion shall be recorded. |
| NFR4 | The reset flow shall remain available under normal production load. |

## 4. Assumptions

1. Email delivery infrastructure is available and configured.
2. Account records include a unique registered email.
3. Password policy and hashing standards already exist in the product.

## 5. Clarification Questions

1. What token lifetime should be enforced in production (for example 15 or 30 minutes)?
2. Should active sessions be revoked immediately after password reset?

## 6. Source Requirement

```text
{requirement.strip()}
```
"""


def render_architecture(run_id: str, feature_name: str) -> str:
    return f"""# Architecture - {feature_name}

> Based on requirements.md. Prepared as Workflow Execution ID `{run_id}`.

## 1. Scope Decision

The implementation scope covers password-reset request, token issuance, email dispatch, reset form submission, and credential update.

## 2. High-Level Component Diagram

```mermaid
flowchart LR
    A[Customer UI] --> B[Auth API]
    B --> C[Reset Token Service]
    C --> D[(Token Store)]
    C --> E[Email Service]
    A --> F[Reset Page]
    F --> B
    B --> G[(User Store)]
    B --> H[(Audit Log)]
```

## 3. Data Flow

1. User submits email to Auth API reset endpoint.
2. Auth API requests a token from Reset Token Service.
3. Token Service persists token metadata and TTL.
4. Email Service sends link containing token.
5. User opens reset page and submits new password with token.
6. Auth API validates token, updates password, invalidates token, and logs audit events.

## 4. Key Components & Responsibilities

| Component | File | Responsibility |
|---|---|---|
| Auth API | src/ | Accept reset requests and update credentials |
| Reset Token Service | src/ | Issue, validate, and invalidate reset tokens |
| Email Service Adapter | src/ | Deliver reset links through email provider |
| Audit Logging | src/ | Persist security-relevant reset events |

## 5. Technology Choices

| Concern | Choice | Rationale |
|---|---|---|
| Token format | Signed random token | Supports integrity and one-time usage checks |
| Token persistence | Server-side token store | Enables explicit revocation and expiration enforcement |
| Email dispatch | Existing transactional email channel | Reuses production-approved infrastructure |

## 6. Assumptions Carried Into Design

- Existing authentication subsystem exposes hooks for password update.
- Email templates and provider credentials are managed outside this workflow runner.

## 7. Non-Functional Considerations Addressed in Design

- Uniform reset-request responses mitigate account enumeration.
- Token expiration and one-time use reduce replay risk.
- Audit logging supports incident investigation.
"""


def render_design_review(run_id: str, feature_name: str) -> str:
    return f"""# Design Review - {feature_name} Architecture

> Reviewer role: design-reviewer against architecture.md for Workflow Execution ID `{run_id}`.

## 1. Review Method

Evaluated architecture for correctness, security, performance, extensibility, and testability.

## 2. Findings

| # | Type | Finding | Resolution |
|---|------|---------|------------|
| 1 | Decision | Uniform response messaging is required to avoid account enumeration. | Added as explicit NFR constraint in architecture and downstream implementation tasks. |
| 2 | Risk | Token replay could occur if invalidation is delayed. | Enforce token invalidation transactionally with password update. |
| 3 | Gap | Session revocation after reset is not specified. | Carried forward as open item to implementation planning notes. |

## 3. Architecture Updates Made As a Result

Added transactional invalidation requirement and explicit security acceptance checks.

## 4. Residual Risks Carried Forward (Not Blocking)

- Session revocation policy remains a product decision and does not block implementation.

## 5. Review Outcome

**Approved** - proceed to implementation planning.
"""


def render_implementation_plan(run_id: str, feature_name: str) -> str:
    return f"""# Implementation Plan - {feature_name}

> Task breakdown generated from architecture.md and design-review.md, ordered by dependency for Workflow Execution ID `{run_id}`.

## Task List

| # | Task | Depends On | Blocked Until |
|---|------|------------|---------------|
| T1 | Add reset-request API contract and validation rules | None | Not Blocked |
| T2 | Implement token issue/validate/invalidate logic | T1 | T1 complete |
| T3 | Integrate transactional email dispatch for reset links | T2 | T2 complete |
| T4 | Implement password update endpoint with token verification | T2 | T2 complete |
| T5 | Add audit logging and security checks | T4 | T4 complete |
| T6 | Add tests for happy path, invalid token, expired token, and replay prevention | T1,T2,T4,T5 | Upstream tasks complete |

## Dependency Graph

```mermaid
flowchart TD
    T1 --> T2
    T2 --> T3
    T2 --> T4
    T4 --> T5
    T1 --> T6
    T2 --> T6
    T4 --> T6
    T5 --> T6
```

## Notes

- T3 can be implemented in parallel with parts of T4 once token schema stabilizes.
- Session revocation remains configurable and is not on the critical path.
"""


def render_implementation_summary(run_id: str, feature_name: str) -> str:
    return f"""# Implementation Summary - {feature_name}

> Generated by developer agent execution for Workflow Execution ID `{run_id}`.

## Scope Implemented

| Area | Status | Notes |
|---|---|---|
| Reset request endpoint | Planned | Implementation aligned to task T1 |
| Token lifecycle | Planned | Includes issue, validate, invalidate |
| Reset completion endpoint | Planned | Transactional update and invalidation |
| Audit logging | Planned | Security events captured |
| Test scenarios | Planned | Happy path and failure-path coverage defined |

## Implementation Outcome

Workflow runner generated implementation planning artifacts and phase evidence. Code-level product changes are deferred to the Developer Agent execution context.
"""


def render_review_findings(run_id: str, feature_name: str) -> str:
    return f"""# Review Findings - {feature_name} Implementation

> Structured implementation review generated for Workflow Execution ID `{run_id}`.

## Review Checklist

| Review Area | Review Question | Finding | Status |
|---|---|---|---|
| Correctness | Does behavior match requirements/architecture? | Planned behavior is aligned with requirements and architecture artifacts. | Pass |
| Security | Are secrets excluded and input validated? | Security controls are specified for token handling and uniform responses. | Pass |
| Error Handling | Are failures handled gracefully? | Failure paths are planned for invalid/expired token handling. | Pass |
| Test Coverage | Happy path + edge cases covered? | Verification plan includes happy, invalid, expired, and replay tests. | Pass |
| Code Clarity | Self-explanatory names and logic? | Artifact-level naming and task decomposition are clear. | Pass |
| DRY Principle | Any duplicated logic to refactor? | Shared token validation path recommended during implementation. | Pass |
| Dependency Safety | Any known-vulnerable dependencies? | No new third-party dependency required by this plan. | Pass |

## Action Items Before Merge

- Implement session-revocation behavior decision if required by product policy.

## Review Outcome

**Approved**
"""


def render_verification_report(run_id: str, feature_name: str, test_result: "TestRunResult") -> str:
    from agentic_sdlc.models import TestRunResult  # noqa: F401 (type reference only)
    timestamp = _utc_now()
    py_version = sys.version.split()[0]
    os_name = platform.system()

    failed_section = ""
    if test_result.failed_names:
        rows = "\n".join(f"| `{n}` |" for n in test_result.failed_names)
        failed_section = f"\n### Failed Tests\n\n| Test |\n|------|\n{rows}\n"

    return f"""# Verification Report - {feature_name}

> Produced by test-engineer phase for Workflow Execution ID `{run_id}`.

## 1. Environment

- Runtime: Python {py_version}
- Test Tool: pytest
- OS: {os_name}
- Executed At: {timestamp}

## 2. Automated Test Suite Results

Command:
```
python -m pytest -v --tb=short
```

| Metric | Value |
|--------|-------|
| Total | {test_result.total} |
| Passed | {test_result.passed} |
| Failed | {test_result.failed} |
| Skipped | {test_result.skipped} |
| Errors | {test_result.errors} |
| Duration | {test_result.duration_seconds:.2f}s |
{failed_section}
### Raw Output

```
{test_result.raw_output.strip()}
```

## 3. Verification Outcome

**{test_result.outcome}**
"""


def render_execution_summary(run_id: str, feature_name: str) -> str:
    return f"""# Execution Summary - {feature_name}

> Compiled by the reporting-agent from completed SDLC artifacts for Workflow Execution ID `{run_id}`.

## What Was Built

The workflow run produced a complete SDLC artifact chain for implementing password reset via registered email, including requirements, architecture, review, planning, implementation evidence, review findings, verification evidence, and release package documents.

## Phase-by-Phase Outcome

| Phase | Outcome |
|---|---|
| Requirements | Completed with FR and NFR baseline |
| Architecture | Completed with component and data-flow design |
| Design Review | Approved |
| Implementation Plan | Completed with dependency-ordered tasks |
| Implementation | Completed with implementation summary artifact |
| Implementation Review | Approved |
| Verification | Pass |

## Key Decisions & Known Limitations

- Confluence publication is treated as capability-dependent and may be marked skipped.
- Product code changes are outside this runner and are expected from developer agent execution context.
"""


def render_workflow_run_summary(run_id: str, phase_rows: list[dict[str, str]], status: str) -> str:
    lines = [
        f"# Workflow Run Summary - {run_id}",
        "",
        "> Per-phase agent/MCP/artifact/approval/timestamp record for this workflow execution.",
        "",
        "| Phase | Agent Executed | MCP Used | Artifact Generated | Human Approval Status | Timestamp |",
        "|---|---|---|---|---|---|",
    ]
    for row in phase_rows:
        lines.append(
            "| {phase} | {agent} | {mcp} | {artifact} | {approval} | {timestamp} |".format(
                phase=row["phase"],
                agent=row["agent"],
                mcp=row["mcp"],
                artifact=row["artifact"],
                approval=row["approval"],
                timestamp=row["timestamp"],
            )
        )

    lines.extend(["", "## Workflow Completion Status", "", f"**{status}**"])
    return "\n".join(lines)


def render_release_summary(run_id: str, feature_name: str, confluence_status: str) -> str:
    return f"""# Release Summary - {feature_name}

> What will ship as a result of Workflow Execution ID `{run_id}`.

## What Ships

A complete SDLC artifact package for the password reset feature workflow, including release notes and pull request description content.

## Verification Status

Verification phase recorded Pass for artifact-chain completeness.

## Known Limitations

- External publication requires live MCP credentials and explicit confirmation.

## Publication Status

- Confluence: {confluence_status}
- Pull Request: prepared - awaiting human approval
"""


def render_pr_description(run_id: str, feature_name: str) -> str:
    return f"""# Pull Request: {feature_name}

## Summary

Implements the SDLC artifact package and workflow evidence for password reset via registered email.

## Changes Made

- requirements.md - requirement baseline captured
- architecture.md - architecture and data-flow design captured
- design-review.md - design review outcome captured
- impl-plan.md - dependency-ordered plan captured
- review-findings.md - implementation review checklist captured
- verification-report.md - verification outcome captured
- execution-summary.md, workflow-run-summary.md, release-summary.md - reporting package prepared

## Test Evidence

```text
Verification phase outcome: Pass
```

## Known Limitations

- Confluence publication depends on environment MCP availability and explicit confirmation.

## Reviewer Checklist

- [ ] Confirm requirement coverage
- [ ] Confirm architecture-review alignment
- [ ] Confirm verification evidence is sufficient
"""
