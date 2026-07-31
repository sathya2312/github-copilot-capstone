"""Command-line interface for doc_sync.

Usage:
    python -m doc_sync.cli sync  --root SRC --output DOC.md [--include-private]
    python -m doc_sync.cli check --root SRC --output DOC.md [--include-private]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from doc_sync.models import ScanConfig
from doc_sync.sync_engine import check_doc, generate_doc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="doc-sync", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name, help_text in (
        ("sync", "Regenerate the Markdown API reference from source."),
        ("check", "Verify the Markdown API reference is up to date (CI gate)."),
    ):
        sub = subparsers.add_parser(name, help=help_text)
        sub.add_argument("--root", required=True, help="Root directory of the source tree to scan.")
        sub.add_argument("--output", required=True, help="Path to the Markdown output file.")
        sub.add_argument(
            "--include-private",
            action="store_true",
            help="Include private (leading underscore) members.",
        )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    root = Path(args.root)
    output = Path(args.output)

    if not root.exists() or not root.is_dir():
        print(f"error: --root '{root}' does not exist or is not a directory", file=sys.stderr)
        return 2

    config = ScanConfig(root=root, include_private=args.include_private)

    if args.command == "sync":
        result = generate_doc(config, output)
        for warning in result.warnings:
            print(f"warning: {warning}", file=sys.stderr)
        print(f"doc-sync: wrote {output} ({len(result.content.splitlines())} lines)")
        return 0

    if args.command == "check":
        result = check_doc(config, output)
        for warning in result.warnings:
            print(f"warning: {warning}", file=sys.stderr)
        if result.in_sync:
            print(f"doc-sync: {output} is up to date.")
            return 0
        print(f"doc-sync: {output} is OUT OF SYNC with source.", file=sys.stderr)
        print(result.diff, file=sys.stderr)
        return 1

    return 2  # pragma: no cover - argparse enforces valid commands


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
