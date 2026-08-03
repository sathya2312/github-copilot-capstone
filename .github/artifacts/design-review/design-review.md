# Design Review — `doc-sync` Architecture

> Step 3 deliverable. Reviewer role: GitHub Copilot acting as senior reviewer against [architecture.md](../architecture/architecture.md), prior to implementation.

## 1. Review Method

Architecture was reviewed against: correctness/completeness of scope, security posture, performance/scalability, extensibility, and testability. Each finding below is tagged **Risk**, **Gap**, or **Decision**, with resolution status.

## 2. Findings

| # | Type | Finding | Resolution |
|---|------|---------|------------|
| 1 | Risk | Static `ast` parsing will silently skip files with syntax errors in older/incompatible Python versions, potentially under-reporting documentation coverage. | **Accepted with mitigation**: scanner must catch `SyntaxError` per-file, log a warning, and continue scanning remaining files rather than aborting the whole run. Added to `impl-plan.md`. |
| 2 | Gap | Original architecture draft did not define behavior for **nested classes/functions beyond one level** (e.g., method-in-method). | **Decision**: v1 explicitly scopes to module → class → method/function (one level of nesting). Deeper nesting is documented as a known limitation, not silently mis-rendered. |
| 3 | Gap | No defined behavior when `--output` file does not yet exist during `check` mode (first run, before any `sync`). | **Decision**: treat a missing output file as "out of sync" (drift = entire generated content), same as any other diff — not an error. |
| 4 | Risk | Docstring extraction only supports plain docstrings; does not parse Google/NumPy/reST style sections (Args/Returns/Raises). | **Accepted as out-of-scope for v1** — full docstring text is rendered as-is; structured parsing deferred to a future iteration. Captured as a Known Limitation. |
| 5 | Risk | Scanning very large repositories (thousands of files) synchronously could be slow. | **Accepted for capstone scope** — no async/parallel scanning required for v1; noted as a future optimization, not a blocker. |
| 6 | Security | Using `ast.parse` (not `exec`/`eval`) avoids code execution risk from untrusted source files — confirmed correct choice; no action needed. |
| 7 | Gap | Architecture did not specify how private members (`_foo`, `__bar`) are treated. | **Decision**: excluded by default (`include_private=False`), overridable via `--include-private` CLI flag. Documented in `architecture.md` §6 and reflected in `models.ScanConfig`. |
| 8 | Gap | No defined ordering guarantee for rendered Markdown, which could cause noisy/non-deterministic diffs in `check` mode. | **Decision**: renderer must sort by file path then line number, deterministically, so `check` diffs only reflect real drift. Added as an explicit design constraint. |
| 9 | Risk | `difflib.unified_diff` output could be large/noisy for big drift; could clutter CI logs. | **Accepted for v1** — no truncation logic required for capstone scope; can be revisited if used at larger scale. |
| 10 | Gap | Error handling for a non-existent `--root` directory was unspecified. | **Decision**: CLI must validate `--root` exists and is a directory before scanning, and exit with a clear error message and non-zero exit code otherwise. |

## 3. Architecture Updates Made As a Result

Based on findings #1, #3, #7, #8, and #10, [architecture.md](../architecture/architecture.md) is considered final as written (these decisions were folded into §3 "Data Flow", §6 "Assumptions", and §7 "Non-Functional Considerations" rather than requiring a separate revision pass) — no structural component changes were needed, only clarified behavioral contracts, which are now also reflected as explicit tasks in [impl-plan.md](../implementation-plan/impl-plan.md) and test cases in the sample implementation.

## 4. Residual Risks Carried Forward (Not Blocking)

- No support for non-Python languages (JS/TS, Java, etc.) — explicitly out of scope for this capstone.
- No structured docstring section parsing (Args/Returns/Raises tables).
- No performance testing at scale (1000+ file repositories).

These are captured as **Known Limitations** in [pull-request-description.md](../release/pull-request-description.md).

## 5. Review Outcome

**Approved to proceed to Implementation Planning (Step 4)**, with the above decisions treated as binding design constraints for the sample implementation.
