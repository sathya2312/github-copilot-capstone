# Implementation Plan — `doc-sync`

> Step 4 deliverable. Task breakdown generated from [architecture.md](../architecture/architecture.md) and [design-review.md](../design-review/design-review.md), ordered by dependency.

## Task List

| # | Task | Depends On | Blocked Until |
|---|------|------------|---------------|
| T1 | Create project skeleton: `src/doc_sync/` package (`__init__.py`), `tests/` folder, `docs/` output folder. | — | Not blocked. |
| T2 | Implement `models.py`: `DocItem` and `ScanConfig` dataclasses. | T1 | Not blocked. |
| T3 | Implement `scanner.py`: AST-based extraction of module/class/function/method docstrings + signatures, private-member filtering, per-file `SyntaxError`/`OSError` handling (Finding #1, #7). | T2 | Blocked until T2 (needs `DocItem`/`ScanConfig`). |
| T4 | Implement `renderer.py`: deterministic Markdown rendering, grouped by file, sorted by path/line (Finding #8), `Not Found` marker for missing docstrings, summary coverage line. | T2 | Blocked until T2. |
| T5 | Implement `sync_engine.py`: `generate_doc()` (sync mode) and `check_doc()` (check mode incl. missing-output-file handling, Finding #3) using `scanner` + `renderer`. | T3, T4 | Blocked until T3 and T4 complete. |
| T6 | Implement `cli.py`: `argparse` entry point with `sync`/`check` subcommands, `--root` validation (Finding #10), exit codes. | T5 | Blocked until T5. |
| T7 | Unit tests — `tests/test_scanner.py` (documented/undocumented items, private filtering, syntax-error file). | T3 | Blocked until T3. |
| T8 | Unit tests — `tests/test_renderer.py` (ordering, `Not Found` marker, summary line). | T4 | Blocked until T4. |
| T9 | Integration tests — `tests/test_sync_engine.py` (end-to-end sync → check round trip, drift detection after source change). | T5 | Blocked until T5. |
| T10 | Self-documentation demo: run `doc-sync sync` against `src/doc_sync` itself to produce `docs/API_REFERENCE.md` as a working example. | T6, T7, T8, T9 passing | Blocked until CLI + tests pass. |
| T11 | Code review against checklist (Correctness, Security, Error Handling, Test Coverage, Code Clarity, DRY, Dependency Safety) → `review-findings.md`. | T10 | Blocked until implementation + demo complete. |
| T12 | Run full verification suite (pytest) + content-quality check of generated `docs/API_REFERENCE.md` → `verification-report.md`. | T11 | Blocked until review findings addressed. |
| T13 | Draft `pull-request-description.md` (Summary, Changes Made, Test Evidence, Known Limitations, Reviewer Checklist). | T12 | Blocked until verification report is final. |

## Dependency Graph

```mermaid
flowchart TD
    T1 --> T2
    T2 --> T3
    T2 --> T4
    T3 --> T5
    T4 --> T5
    T5 --> T6
    T3 --> T7
    T4 --> T8
    T5 --> T9
    T6 --> T10
    T7 --> T10
    T8 --> T10
    T9 --> T10
    T10 --> T11
    T11 --> T12
    T12 --> T13
```

## Notes

- No task is blocked by an external dependency (no third-party services); all blockers are internal task-completion order.
- T7–T9 (tests) can be written in parallel with T6 (CLI) since they depend only on T3/T4/T5, not on the CLI layer itself.
