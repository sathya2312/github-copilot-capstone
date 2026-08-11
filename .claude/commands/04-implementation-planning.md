---
description: "Break an approved architecture into a prioritized, dependency-ordered implementation task list."
---
Invoke the `implementation-planner` subagent (via the Task tool) to read the `architecture.md` and `design-review.md` content, then produce `impl-plan.md` content:

- Task table: # | Task | Depends On | Blocked Until
- Dependency graph (mermaid `flowchart`)
- Notes on tasks that can run in parallel

Use the template in [impl-plan-template.md](../skills/artifact-authoring/assets/impl-plan-template.md).
