# Architecture — Automated Documentation Sync (`doc-sync`)

> Based on [requirements.md](../requirements/requirements.md). Prepared as the Step 2 (Architecture) deliverable of the Agentic SDLC capstone exercise.

## 1. Scope Decision

`requirements.md` flagged that the exact scope of "Automated Documentation Sync" was unspecified in the source project statement. To move forward, the following concrete scope has been selected (see **Assumptions**, section 6):

> **`doc-sync` is a CLI tool that scans a Python codebase, extracts module/class/function signatures and docstrings via static AST analysis, and generates/verifies a Markdown API reference document.** It supports two modes:
> - `sync` — (re)generates the Markdown doc from current source.
> - `check` — verifies the committed doc is still in sync with source (used as a CI gate); exits non-zero and prints a diff if documentation has drifted.
>
> Any function, class, or module missing a docstring is rendered in the output with a **`Not Found`** marker instead of failing the scan, so drift/gaps are visible rather than silently dropped.

## 2. High-Level Component Diagram

```mermaid
flowchart LR
    subgraph Input
        SRC[Python Source Tree]
    end

    subgraph doc_sync CLI
        CLI[cli.py<br/>argparse entry point]
        SCAN[scanner.py<br/>AST Scanner]
        MODEL[models.py<br/>DocItem / ScanConfig]
        REND[renderer.py<br/>Markdown Renderer]
        ENGINE[sync_engine.py<br/>Sync / Check Engine]
    end

    subgraph Output
        DOC[docs/API_REFERENCE.md]
        CI[CI Exit Code + Diff]
    end

    SRC --> SCAN
    SCAN --> MODEL
    MODEL --> ENGINE
    ENGINE --> REND
    REND --> DOC
    ENGINE --> CI
    CLI --> ENGINE
```

## 3. Data Flow

1. **CLI invocation** (`doc-sync sync` or `doc-sync check`) parses arguments: `--root`, `--output`, `--include`, `--exclude`, `--include-private`.
2. **Scanner** walks the root directory, filters files by include/exclude glob patterns, parses each `.py` file with Python's `ast` module (no code execution — static analysis only for security), and produces a list of `DocItem` records (module, class, function/method level).
3. **Model layer** holds `DocItem` (kind, qualified name, signature, docstring or `None`, file path, line number, status) and `ScanConfig` (root, patterns, flags).
4. **Renderer** groups `DocItem`s by source file, renders a deterministic Markdown document (stable ordering by file path then line number) with a summary line (`X / Y documented`) and a `Not Found` marker for missing docstrings.
5. **Sync Engine**:
   - `sync` mode → writes rendered Markdown to `--output`.
   - `check` mode → renders in-memory, diffs against the existing output file using `difflib.unified_diff`, prints the diff, and returns a non-zero exit code if they differ (drift detected).

## 4. Key Components & Responsibilities

| Component | File | Responsibility |
|---|---|---|
| CLI Entry Point | `src/doc_sync/cli.py` | Parse arguments, dispatch to `sync`/`check` subcommands, set process exit code. |
| AST Scanner | `src/doc_sync/scanner.py` | Statically parse `.py` files, extract docstrings/signatures for modules, classes, functions/methods; skip private members by default. |
| Data Models | `src/doc_sync/models.py` | `DocItem` and `ScanConfig` dataclasses shared across components. |
| Markdown Renderer | `src/doc_sync/renderer.py` | Convert `DocItem` list into deterministic, human-readable Markdown. |
| Sync/Check Engine | `src/doc_sync/sync_engine.py` | Orchestrate scan → render → write (`sync`) or scan → render → diff (`check`). |
| Test Suite | `tests/` | Unit tests (scanner, renderer) + integration test (end-to-end sync/check round trip). |

## 5. Technology Choices

| Concern | Choice | Rationale |
|---|---|---|
| Language | Python 3.9+ | Matches the target codebase being documented; standard `ast` module gives safe static parsing without executing source. |
| Parsing | `ast` (stdlib) | No third-party dependency; avoids executing untrusted code (security — see NFR1). |
| Diffing | `difflib` (stdlib) | Sufficient for line-based Markdown diff in `check` mode; no extra dependency. |
| CLI | `argparse` (stdlib) | Simple two-subcommand CLI; avoids adding a dependency for this scope. |
| Testing | `pytest` | Team-standard test runner; supports `tmp_path` fixtures for isolated file-system tests. |
| Packaging | Plain package under `src/doc_sync` | Keeps import paths clean (`src` layout) without requiring publishing. |

## 6. Assumptions Carried Into Design

- Target codebase to document is Python (per Clarification Question #4 in `requirements.md` — assumed as the most common/teachable case).
- Sync source of truth = source code docstrings; sync target = a single Markdown file (Clarification Questions #1–2, #8).
- Trigger mechanism = manual CLI invocation, runnable from a CI pipeline step or pre-commit hook (Clarification Question #3) — the tool itself is trigger-agnostic; wiring it into a specific hook is out of scope for this exercise.
- Non-Python files, dynamic/`exec`-generated definitions, and deeply nested (>1 level) inner functions are out of scope for v1.
- No external services/network calls are required — the tool operates entirely on local file system.

## 7. Non-Functional Considerations Addressed in Design

- **Security (NFR1):** Uses `ast.parse` (no `exec`/`eval`) so scanning untrusted source cannot execute arbitrary code.
- **Reliability (NFR2):** File read errors, syntax errors in scanned files, and missing root directories are caught and reported per-file without crashing the whole run.
- **Testability (NFR3):** Deterministic output ordering enables reliable unit/integration tests and stable diffs.
- **Maintainability (NFR4):** Clear separation of scanning / modeling / rendering / orchestration responsibilities; no duplicated traversal logic.
- **Auditability (NFR5):** `check` mode's diff output is suitable for CI logs / PR evidence.
