"""AST-based scanner that extracts documentable items from Python source files."""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import List

from doc_sync.models import DocItem, ScanConfig


class ScanWarning:
    """A non-fatal warning produced while scanning a single file."""

    def __init__(self, file_path: str, message: str) -> None:
        self.file_path = file_path
        self.message = message

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.file_path}: {self.message}"


def _is_private(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def _format_signature(node: ast.AST) -> str:
    """Builds a "(args...)" string for a function/method definition."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return ""
    try:
        return "(" + ast.unparse(node.args) + ")"
    except Exception:
        return "(...)"


def scan_file(file_path: Path, root: Path, include_private: bool = False) -> List[DocItem]:
    """Scans a single Python file and returns the DocItems it contains.

    Raises:
        SyntaxError: If the file cannot be parsed as valid Python.
        OSError: If the file cannot be read.
    """
    source = file_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(file_path))
    rel_path = str(file_path.relative_to(root)).replace("\\", "/")

    items: List[DocItem] = []

    module_doc = ast.get_docstring(tree)
    items.append(
        DocItem(
            kind="module",
            qualified_name=rel_path,
            signature="",
            docstring=module_doc,
            file_path=rel_path,
            lineno=1,
        )
    )

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not include_private and _is_private(node.name):
                continue
            items.append(
                DocItem(
                    kind="function",
                    qualified_name=node.name,
                    signature=_format_signature(node),
                    docstring=ast.get_docstring(node),
                    file_path=rel_path,
                    lineno=node.lineno,
                )
            )
        elif isinstance(node, ast.ClassDef):
            if not include_private and _is_private(node.name):
                continue
            items.append(
                DocItem(
                    kind="class",
                    qualified_name=node.name,
                    signature="",
                    docstring=ast.get_docstring(node),
                    file_path=rel_path,
                    lineno=node.lineno,
                )
            )
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not include_private and _is_private(sub.name):
                        continue
                    items.append(
                        DocItem(
                            kind="method",
                            qualified_name=f"{node.name}.{sub.name}",
                            signature=_format_signature(sub),
                            docstring=ast.get_docstring(sub),
                            file_path=rel_path,
                            lineno=sub.lineno,
                        )
                    )

    return items


def scan_paths(config: ScanConfig) -> tuple[List[DocItem], List[ScanWarning]]:
    """Scans all files under `config.root` matching the include/exclude patterns.

    Files with syntax errors or unreadable content produce a `ScanWarning`
    instead of aborting the entire scan (design-review.md, Finding #1).

    Returns:
        A tuple of (items, warnings), where items are sorted deterministically
        by file path then line number (design-review.md, Finding #8).
    """
    root = config.root
    if not root.exists() or not root.is_dir():
        raise NotADirectoryError(f"Scan root does not exist or is not a directory: {root}")

    included: set[Path] = set()
    for pattern in config.include_patterns:
        included.update(root.glob(pattern))

    excluded: set[Path] = set()
    for pattern in config.exclude_patterns:
        excluded.update(root.glob(pattern))

    candidate_files = sorted(p for p in included - excluded if p.is_file())

    all_items: List[DocItem] = []
    warnings: List[ScanWarning] = []

    for file_path in candidate_files:
        try:
            all_items.extend(scan_file(file_path, root, include_private=config.include_private))
        except SyntaxError as exc:
            rel = str(file_path.relative_to(root)).replace("\\", "/")
            warnings.append(ScanWarning(rel, f"SyntaxError: {exc}"))
        except OSError as exc:
            rel = str(file_path.relative_to(root)).replace("\\", "/")
            warnings.append(ScanWarning(rel, f"OSError: {exc}"))

    all_items.sort(key=lambda item: (item.file_path, item.lineno))
    return all_items, warnings


if __name__ == "__main__":  # pragma: no cover
    cfg = ScanConfig(root=Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    found_items, found_warnings = scan_paths(cfg)
    for i in found_items:
        print(i.status, i.kind, i.file_path, i.qualified_name)
    for w in found_warnings:
        print("WARNING:", w)
