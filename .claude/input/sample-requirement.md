# Sample Requirement: Automated Documentation Sync

As a maintainer, I want project documentation to stay in sync with the actual source code, so that API references never go stale.

- Not sure yet exactly what "in sync" means (docstrings vs. a wiki vs. an external doc site) — flag this as a clarification question.
- Should work as a CLI so it can be wired into CI later.
- Should not fail silently on undocumented items — surface gaps instead of hiding them.
