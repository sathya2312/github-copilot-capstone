---
description: "Turn a raw requirement into a committed requirements.md artifact (business objective, FR/NFR, assumptions, open questions)."
agent: "requirements-analyst"
argument-hint: "describe the requirement directly, or give a path like input/sample-requirement.md"
---
Gather the raw requirement and produce `.github/artifacts/requirements/requirements.md`:

- If the requirement wasn't already described above, ask the user directly in chat for a short user story before continuing.
- Ask clarifying questions in chat for anything ambiguous (scope, source of truth, trigger mechanism) and wait for the user's answers.
- Business Objective
- Functional Requirements (numbered, FR#)
- Non-Functional Requirements (numbered, NFR#)
- Assumptions
- Clarification Questions for anything the user couldn't resolve

Use the template in [requirements-template.md](../skills/artifact-authoring/assets/requirements-template.md).
