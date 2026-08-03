---
description: "Markdown documentation style for SDLC artifacts: headings, tables, mermaid diagrams, and cross-linking conventions."
applyTo: "**/*.md"
---
# Documentation Style

- Start each artifact with a one-line attribution/context blockquote (e.g., "> Step N deliverable. Based on X.").
- Use tables for findings, requirements, and task lists rather than free-form prose.
- Use mermaid `flowchart` fences for component diagrams and dependency graphs.
- Cross-link other artifacts with relative paths (e.g., `../architecture/architecture.md`), not absolute paths.
- Mark missing information explicitly (e.g., `Not Found`) rather than omitting it silently.
