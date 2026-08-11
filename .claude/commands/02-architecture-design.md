---
description: "Propose a high-level system architecture (component diagram, data flow, technology choices) from an approved requirements.md."
---
Invoke the `architect` subagent (via the Task tool) to read the `requirements.md` content from the prior phase and produce `architecture.md` content:

- Scope decision (if requirements left anything open)
- Component diagram (mermaid `flowchart`)
- Data flow (numbered steps)
- Key components & responsibilities table
- Technology choices with rationale
- Assumptions carried into design
- Non-functional considerations addressed

Use the template in [architecture-template.md](../skills/artifact-authoring/assets/architecture-template.md).

**Human approval checkpoint:** this phase's output must be approved before Design Review begins.
