---
description: "Markdown documentation style for SDLC phase output: headings, tables, mermaid diagrams, and cross-linking conventions."
applyTo: "**/*.md"
---
# Documentation Style

- Start each piece of phase output with a one-line attribution/context blockquote (e.g., "> Step N deliverable. Based on requirements.md.").
- Use tables for findings, requirements, and task lists rather than free-form prose.
- Use mermaid `flowchart` fences for component diagrams and dependency graphs.
- Reference other phases' output by logical name (e.g., `architecture.md`), not by file path — output is dynamic, in-memory content embedded in the workflow run log, not a file on disk.
- Mark missing information explicitly (e.g., `Not Found`) rather than omitting it silently.
