# Requirements - Password Reset Via Registered Email

> Prepared by: requirements-analyst for Workflow Execution ID `WF-20260807T105056-59b0` from chat input.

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
As a customer, I want to reset my password, so that I can regain access to my account.
```
