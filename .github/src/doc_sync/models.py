"""Shared data models for doc_sync."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

NOT_FOUND = "Not Found"


@dataclass(frozen=True)
class DocItem:
    """A single documentable unit discovered by the scanner.

    Attributes:
        kind: One of "module", "class", "function", "method".
        qualified_name: Dotted name, e.g. "MyClass.my_method".
        signature: Rendered signature string, e.g. "(a, b=1)".
        docstring: The extracted docstring, or None if missing.
        file_path: Path to the source file, relative to the scan root.
        lineno: 1-based line number where the item is defined.
    """

    kind: str
    qualified_name: str
    signature: str
    docstring: Optional[str]
    file_path: str
    lineno: int

    @property
    def status(self) -> str:
        """Returns "Documented" or "Not Found" based on docstring presence."""
        return "Documented" if self.docstring else NOT_FOUND


@dataclass
class ScanConfig:
    """Configuration controlling how a source tree is scanned.

    Attributes:
        root: Root directory to scan.
        include_patterns: Glob patterns (relative to root) to include.
        exclude_patterns: Glob patterns (relative to root) to exclude.
        include_private: Whether to include names starting with "_".
    """

    root: Path
    include_patterns: List[str] = field(default_factory=lambda: ["**/*.py"])
    exclude_patterns: List[str] = field(
        default_factory=lambda: ["**/test_*.py", "**/__pycache__/**"]
    )
    include_private: bool = False
