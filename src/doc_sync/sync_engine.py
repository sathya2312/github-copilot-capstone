"""Orchestrates scanning + rendering into `sync` (write) and `check` (verify) modes."""

from __future__ import annotations

import difflib
from dataclasses import dataclass
from pathlib import Path
from typing import List

from doc_sync.models import ScanConfig
from doc_sync.renderer import render_markdown
from doc_sync.scanner import ScanWarning, scan_paths


@dataclass
class SyncResult:
    """Result of a `generate_doc` (sync) run."""

    content: str
    warnings: List[ScanWarning]


@dataclass
class CheckResult:
    """Result of a `check_doc` run."""

    in_sync: bool
    diff: str
    warnings: List[ScanWarning]


def generate_doc(config: ScanConfig, output_path: Path) -> SyncResult:
    """Scans `config.root` and writes the rendered Markdown to `output_path`."""
    items, warnings = scan_paths(config)
    content = render_markdown(items)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return SyncResult(content=content, warnings=warnings)


def check_doc(config: ScanConfig, output_path: Path) -> CheckResult:
    """Checks whether `output_path` is in sync with the current source tree.

    A missing output file is treated as fully out-of-sync rather than an
    error (design-review.md, Finding #3).
    """
    items, warnings = scan_paths(config)
    expected = render_markdown(items)

    existing = output_path.read_text(encoding="utf-8") if output_path.exists() else ""

    if existing == expected:
        return CheckResult(in_sync=True, diff="", warnings=warnings)

    diff_lines = difflib.unified_diff(
        existing.splitlines(keepends=True),
        expected.splitlines(keepends=True),
        fromfile=str(output_path),
        tofile=f"{output_path} (expected)",
    )
    return CheckResult(in_sync=False, diff="".join(diff_lines), warnings=warnings)
