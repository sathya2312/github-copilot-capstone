# Requirements — GitHub Copilot Capstone Project
## Agentic SDLC Use Case: Automated Documentation Sync

> Prepared by: Business Analyst review of `copilot-claude-cursor-capstone-project-stmt-v01 1 (1).docx`

---

## 1. Business Objective

Build and practice a complete **Agentic Software Development Lifecycle (SDLC)** end-to-end using GitHub Copilot's capabilities (Agent Mode, Chat/CLI, Prompts, Instructions, Skills, and Hooks), applied to the use case of **"Automated Documentation Sync."**

The goal is for the team to experience the full software delivery lifecycle — from capturing requirements for a user story through to merging a production-ready Pull Request — with GitHub Copilot acting as an AI pair programmer/reviewer at every stage (Requirements → Architecture → Design Review → Implementation Planning → Implementation → Code Review → Verification → PR).

Success is measured by demonstrating that each SDLC stage was driven through Copilot (not manual/ad-hoc work), and that each stage produces a corresponding, committed artifact (`requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md`, tests, and a PR with a complete description).

---

## 2. Functional Requirements

| # | Requirement |
|---|-------------|
| FR1 | The team must read/ingest a User Story (from JIRA, Confluence, or a Word document) describing the "Automated Documentation Sync" use case. |
| FR2 | GitHub Copilot must be used to ask clarifying questions about the user story, and the team must respond to those questions before finalizing scope. |
| FR3 | Final agreed requirements (business objective, functional/non-functional requirements, assumptions, open questions) must be captured in `requirements.md` and committed to the repository. |
| FR4 | Copilot must be used to propose a high-level system architecture (component diagram, technology choices, data flow) based on `requirements.md`. |
| FR5 | The proposed architecture, including key components and their responsibilities, must be documented in `architecture.md`. |
| FR6 | A structured design review must be conducted with Copilot acting as a senior reviewer to identify risks/gaps in the architecture; findings and agreed decisions must be documented in `design-review.md`, and `architecture.md` updated if issues are found. |
| FR7 | Copilot must be used to break the approved architecture into a prioritized, dependency-ordered implementation task list, documented in `impl-plan.md`, including identification of blocked/dependent tasks. |
| FR8 | The solution must be implemented using Copilot-suggested changes, with each change approved by a human reviewer (human-in-the-loop). |
| FR9 | A structured self/peer code review must be performed using Copilot against a defined checklist covering: Correctness, Security, Error Handling, Test Coverage, Code Clarity, DRY Principle, and Dependency Safety. |
| FR10 | Copilot must be used to generate and run a comprehensive verification suite: unit tests, integration tests, and a content-quality check of the final output document(s) produced by the documentation sync tool. |
| FR11 | A Pull Request must be created via GitHub Copilot Agent Mode containing: Summary, Changes Made, Test Evidence, Known Limitations, and a Reviewer Checklist. |
| FR12 | The underlying feature to be built — "Automated Documentation Sync" — must keep project documentation synchronized with its actual source (see Clarification Questions; exact sync source/target is not yet defined in the source document). |

---

## 3. Non-Functional Requirements

| # | Requirement |
|---|-------------|
| NFR1 | **Security** — No secrets/credentials may appear in generated output; all user/external input must be validated. |
| NFR2 | **Reliability** — API failures, missing files, and empty repositories must be handled gracefully (no unhandled crashes). |
| NFR3 | **Testability** — Automated tests must cover both the happy path and edge cases (e.g., "Not Found" / missing-field scenarios). |
| NFR4 | **Maintainability** — Code must have self-explanatory function/variable names and clear logic; duplicated logic should be refactored into shared functions (DRY). |
| NFR5 | **Traceability/Auditability** — Every SDLC stage must produce a committed markdown artifact, and the final PR must include test evidence and a reviewer checklist for auditability. |
| NFR6 | **Dependency Safety** — No known-vulnerable third-party package versions may be introduced. |
| NFR7 | **Tooling Constraint** — All SDLC stages must be driven through GitHub Copilot (Agent Mode, Chat, CLI, Prompts, Instructions, Skills, Hooks) rather than manual/non-AI-assisted work. |
| NFR8 | **Documentation Quality** — Output documentation must pass a content-quality check as part of verification (Step 7). |

---

## 4. Assumptions

1. The exact functional scope of "Automated Documentation Sync" (e.g., what is synced, from where, to where) is not fully specified in the source document and is assumed to be defined by the team during the Requirements/clarification stage.
2. A source-controlled Git repository already exists (or will be created) to host all artifacts and code for this exercise.
3. The team has access to GitHub Copilot Chat, CLI, and Agent Mode with appropriate licensing/entitlements.
4. A CI system or test runner is available to produce the "Test Evidence" referenced in the PR description.
5. Self-review/peer-review by team members is acceptable for the "human-in-the-loop" approval and code review steps (no external/independent reviewer is mandated).
6. All intermediate artifacts (`requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md`) live in the same repository as the implementation code.
7. "Known Limitations" in the PR refers to any feature marked "Not Found" or explicitly out of scope, not a defect list.
8. The capstone is a learning/practice exercise; production-scale non-functional targets (e.g., specific SLAs, throughput) are not required unless stated by the team's own architecture.

---

## 5. Clarification Questions

1. What exactly does "Automated Documentation Sync" mean in this context — e.g., syncing code docstrings/comments into a README, syncing an API spec (OpenAPI) into published docs, or syncing docs across multiple repos?
2. What is the source of truth and the target output for the sync process (e.g., source code → `docs/` folder, code → wiki, code → external doc site)?
3. What triggers the sync — a manual CLI command, a git hook, a CI/CD pipeline step, or a scheduled job?
4. What programming language/framework/tech stack is expected or preferred for the implementation?
5. Is there an existing codebase/repository this feature must integrate with, or is everything built from scratch for this exercise?
6. Who acts as the "reviewer" for the Step 6 code review and the Step 8 PR — a real teammate, an instructor, or is Copilot expected to fully self-assess?
7. Are specific custom GitHub Copilot artifacts (custom Skills, Instructions files, Hooks scripts) required as graded deliverables, or is using built-in Agent Mode/Chat sufficient?
8. What is the expected output format of the documentation sync tool — a single markdown file, multiple files, or a hosted documentation site?
9. Is this an individual or team submission, and what are the specific grading/evaluation criteria?
10. Are there deadlines or milestones tied to each of the 8 steps, or is the entire exercise submitted as one final PR?
