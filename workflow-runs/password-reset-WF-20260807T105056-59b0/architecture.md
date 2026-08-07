# Architecture - Password Reset Via Registered Email

> Based on requirements.md. Prepared as Workflow Execution ID `WF-20260807T105056-59b0`.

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
