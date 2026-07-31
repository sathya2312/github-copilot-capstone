---
description: "Python coding standards for this repository: standard-library-first, static analysis only, deterministic output, per-file error resilience."
applyTo: "**/*.py"
---
# Python Coding Standards

- Prefer the standard library over third-party dependencies; justify any new dependency in the architecture artifact.
- Never use `exec`/`eval` on source being analyzed — use `ast.parse` for static analysis (see `security-baseline.instructions.md`).
- Catch and log per-file errors (`SyntaxError`, `OSError`) instead of aborting a whole scan/run.
- Keep output deterministic: stable sort order (e.g., by file path then line number) so diffs are meaningful.
- Use self-explanatory function/module names; avoid needing comments to explain "what" the code does.
- Extract duplicated logic (e.g., signature formatting, private-name checks) into shared helper functions.
