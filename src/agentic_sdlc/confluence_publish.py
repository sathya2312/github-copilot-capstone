"""Standalone Confluence publication phase for the Agentic SDLC workflow.

Reads a ``*-confluence-publication.json`` package produced by the dispatcher,
publishes each pending page to Confluence via the REST API v1 (storage format)
— creating it if no page with that title exists yet, or updating it in place
(preserving Confluence's version history) if one already does — and writes
the updated package JSON back to disk.

Usage::

    python -m agentic_sdlc.confluence_publish \\
        --publication-file workflow-runs/WF-...-confluence-publication.json \\
        [--repo-root <path>] \\
        [--dry-run]

Required environment variables::

    CONFLUENCE_URL        https://yourteam.atlassian.net
    CONFLUENCE_USERNAME   you@example.com
    CONFLUENCE_PERSONAL_TOKEN  your-api-token
    CONFLUENCE_SPACE      SDLC
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

from agentic_sdlc.mcp_support import validate_confluence_publish_configuration


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------

_REQUIRED_ENV_KEYS = (
    "CONFLUENCE_URL",
    "CONFLUENCE_USERNAME",
    "CONFLUENCE_PERSONAL_TOKEN",
    "CONFLUENCE_SPACE",
)


class _Credentials(NamedTuple):
    url: str
    username: str
    personal_token: str
    space: str


def _load_credentials() -> _Credentials:
    """Read and validate all required Confluence env vars.

    Raises EnvironmentError naming every missing variable rather than just
    the first one, so the caller can fix all issues in one go.
    """
    missing = [k for k in _REQUIRED_ENV_KEYS if not os.environ.get(k, "").strip()]
    if missing:
        raise EnvironmentError(
            "Missing required Confluence environment variable(s): "
            + ", ".join(missing)
            + ". Set them in the current shell before running this command."
        )
    return _Credentials(
        url=os.environ["CONFLUENCE_URL"].rstrip("/"),
        username=os.environ["CONFLUENCE_USERNAME"],
        personal_token=os.environ["CONFLUENCE_PERSONAL_TOKEN"],
        space=os.environ["CONFLUENCE_SPACE"],
    )


# ---------------------------------------------------------------------------
# Markdown → Confluence storage format (standard-library only)
# ---------------------------------------------------------------------------

def _escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
    )


def _inline(text: str) -> str:
    """Apply inline markdown transformations to plain text."""
    # Links: [text](url)
    text = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{_escape_xml(m.group(2))}">{_escape_xml(m.group(1))}</a>',
        text,
    )
    # Bold: **text** or __text__
    text = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", text)
    # Italic: *text* or _text_
    text = re.sub(r"\*(.+?)\*|_(.+?)_", lambda m: f"<em>{m.group(1) or m.group(2)}</em>", text)
    # Inline code: `code`
    text = re.sub(r"`([^`]+)`", lambda m: f"<code>{_escape_xml(m.group(1))}</code>", text)
    return text


def _md_to_storage(md: str) -> str:
    """Convert a Markdown string to Confluence storage format (XHTML subset).

    Handles: headings, fenced code blocks, blockquotes, tables, unordered
    lists, ordered lists, bold, italic, inline code, links, and paragraphs.
    Intentionally minimal — uses standard library only.
    """
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]

        # --- Fenced code block ```[lang] ... ``` ---
        code_match = re.match(r"^```(\w*)", line)
        if code_match:
            lang = code_match.group(1) or "none"
            body_lines: list[str] = []
            i += 1
            while i < n and not lines[i].startswith("```"):
                body_lines.append(lines[i])
                i += 1
            body = "\n".join(body_lines)
            out.append(
                f'<ac:structured-macro ac:name="code">'
                f'<ac:parameter ac:name="language">{_escape_xml(lang)}</ac:parameter>'
                f"<ac:plain-text-body><![CDATA[{body}]]></ac:plain-text-body>"
                f"</ac:structured-macro>"
            )
            i += 1
            continue

        # --- Heading # ... ###### ---
        heading_match = re.match(r"^(#{1,6})\s+(.*)", line)
        if heading_match:
            level = len(heading_match.group(1))
            text = _inline(heading_match.group(2).strip())
            out.append(f"<h{level}>{text}</h{level}>")
            i += 1
            continue

        # --- Blockquote > ---
        if line.startswith("> "):
            quote_lines = []
            while i < n and lines[i].startswith("> "):
                quote_lines.append(lines[i][2:])
                i += 1
            inner = _inline(" ".join(quote_lines))
            out.append(f"<blockquote><p>{inner}</p></blockquote>")
            continue

        # --- Table | col | col | ---
        if re.match(r"^\|", line):
            rows: list[str] = []
            while i < n and re.match(r"^\|", lines[i]):
                rows.append(lines[i])
                i += 1
            table_html = ["<table><tbody>"]
            first_data = True
            for row in rows:
                # Skip separator rows like |---|---|
                if re.match(r"^\|[\s\-:]+[\|\-]+$", row.replace(" ", "")):
                    continue
                cells = [c.strip() for c in row.strip("|").split("|")]
                if first_data:
                    table_html.append(
                        "<tr>" + "".join(f"<th>{_inline(c)}</th>" for c in cells) + "</tr>"
                    )
                    first_data = False
                else:
                    table_html.append(
                        "<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>"
                    )
            table_html.append("</tbody></table>")
            out.append("\n".join(table_html))
            continue

        # --- Unordered list - / * ---
        if re.match(r"^[-*]\s+", line):
            items = []
            while i < n and re.match(r"^[-*]\s+", lines[i]):
                items.append(_inline(re.sub(r"^[-*]\s+", "", lines[i])))
                i += 1
            out.append("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
            continue

        # --- Ordered list 1. ---
        if re.match(r"^\d+\.\s+", line):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i]):
                items.append(_inline(re.sub(r"^\d+\.\s+", "", lines[i])))
                i += 1
            out.append("<ol>" + "".join(f"<li>{item}</li>" for item in items) + "</ol>")
            continue

        # --- Blank line — skip ---
        if not line.strip():
            i += 1
            continue

        # --- Paragraph (runs of non-blank, non-special lines) ---
        para_lines = []
        while i < n and lines[i].strip() and not re.match(
            r"^(#{1,6}\s|```|>\s|\|[-*]|\d+\.)", lines[i]
        ):
            para_lines.append(lines[i])
            i += 1
        if para_lines:
            out.append(f"<p>{_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# Confluence REST API
# ---------------------------------------------------------------------------

def _auth_header(creds: _Credentials) -> str:
    token = base64.b64encode(
        f"{creds.username}:{creds.personal_token}".encode()
    ).decode()
    return f"Basic {token}"


def _page_body_payload(creds: _Credentials, title: str, storage_xml: str) -> dict:
    return {
        "type": "page",
        "title": title,
        "space": {"key": creds.space},
        "body": {
            "storage": {
                "value": storage_xml,
                "representation": "storage",
            }
        },
    }


def _parse_page_response(creds: _Credentials, body: dict) -> tuple[str, str]:
    page_id = str(body["id"])
    base = body.get("_links", {}).get("base", creds.url + "/wiki")
    webui = body.get("_links", {}).get("webui", f"/spaces/{creds.space}/pages/{page_id}")
    page_url = base + webui
    return page_id, page_url


def _find_existing_page(creds: _Credentials, title: str) -> dict | None:
    """Search the configured space for a page with an exact title match.

    Returns {"id": str, "version": int} for the first match, or None if no
    page with this title exists yet. Raises urllib.error.HTTPError on API
    failure (a real error, as distinct from "no match found").
    """
    query = urllib.parse.urlencode({"spaceKey": creds.space, "title": title, "expand": "version"})
    endpoint = f"{creds.url}/wiki/rest/api/content?{query}"
    req = urllib.request.Request(
        endpoint,
        headers={
            "Authorization": _auth_header(creds),
            "Accept": "application/json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode())

    results = body.get("results", [])
    if not results:
        return None
    match = results[0]
    return {"id": str(match["id"]), "version": int(match["version"]["number"])}


def _create_page(creds: _Credentials, title: str, storage_xml: str) -> tuple[str, str]:
    """POST a new page to Confluence.

    Returns (page_id, page_url).
    Raises urllib.error.HTTPError on API failure.
    """
    endpoint = f"{creds.url}/wiki/rest/api/content"
    data = json.dumps(_page_body_payload(creds, title, storage_xml)).encode()
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": _auth_header(creds),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode())

    return _parse_page_response(creds, body)


def _update_page(creds: _Credentials, page_id: str, title: str, storage_xml: str, current_version: int) -> tuple[str, str]:
    """PUT an update to an existing Confluence page.

    Confluence keeps every prior version in the page's history; submitting
    version.number as current_version + 1 creates a new version on top of
    that history rather than replacing it. Returns (page_id, page_url).
    Raises urllib.error.HTTPError on API failure.
    """
    endpoint = f"{creds.url}/wiki/rest/api/content/{page_id}"
    payload = _page_body_payload(creds, title, storage_xml)
    payload["version"] = {"number": current_version + 1}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": _auth_header(creds),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="PUT",
    )
    with urllib.request.urlopen(req) as resp:
        body = json.loads(resp.read().decode())

    return _parse_page_response(creds, body)


def _create_or_update_page(creds: _Credentials, title: str, storage_xml: str) -> tuple[str, str, str]:
    """Create a page, or update it in place if a page with this title already exists.

    Returns (page_id, page_url, action) where action is "created" or "updated".
    """
    existing = _find_existing_page(creds, title)
    if existing is None:
        page_id, page_url = _create_page(creds, title, storage_xml)
        return page_id, page_url, "created"

    page_id, page_url = _update_page(creds, existing["id"], title, storage_xml, existing["version"])
    return page_id, page_url, "updated"


# ---------------------------------------------------------------------------
# Publication logic
# ---------------------------------------------------------------------------

def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def publish_from_package(
    publication_file: Path,
    repo_root: Path,
    dry_run: bool = False,
) -> dict:
    """Publish all pending pages described in a confluence-publication JSON package.

    Returns the updated package dict.
    Skips pages whose publication_status is already ``"published"``.
    On API error for a page, records ``"failed"`` and continues to the next page.
    Writes the updated JSON back to *publication_file* atomically.
    """
    if not publication_file.exists():
        raise FileNotFoundError(f"Publication file not found: {publication_file}")

    package = json.loads(publication_file.read_text(encoding="utf-8"))

    if not dry_run:
        validate_confluence_publish_configuration(repo_root)
        creds = _load_credentials()
    else:
        creds = None  # type: ignore[assignment]
        print("[dry-run] Confluence API calls will be skipped.")

    pages = package.get("pages", [])
    published_count = 0
    failed_count = 0
    skipped_count = 0

    for page in pages:
        status = page.get("publication_status", "pending")

        if status == "published":
            skipped_count += 1
            print(f"  [skip]    {page['title']} — already published")
            continue

        md_content = page.get("content") or ""
        if not md_content.strip():
            page["publication_status"] = "failed"
            page["error"] = "Missing embedded content for page"
            failed_count += 1
            print(f"  [error]   {page['title']} — {page['error']}")
            continue

        storage_xml = _md_to_storage(md_content)

        if dry_run:
            print(f"  [dry-run] Would publish: '{page['title']}'")
            print(f"            Storage XML preview ({min(120, len(storage_xml))} chars): {storage_xml[:120]}...")
            continue

        try:
            page_id, page_url, action = _create_or_update_page(creds, page["title"], storage_xml)
            page["page_id"] = page_id
            page["page_url"] = page_url
            page["publication_status"] = "published"
            page["action"] = action
            page.pop("error", None)
            published_count += 1
            print(f"  [ok]      {page['title']} ({action}) -> {page_url}")
        except urllib.error.HTTPError as exc:
            body_text = ""
            try:
                body_text = exc.read().decode(errors="replace")[:200]
            except Exception:
                pass
            page["publication_status"] = "failed"
            page["error"] = f"HTTP {exc.code}: {exc.reason}. {body_text}".strip()
            failed_count += 1
            print(f"  [error]   {page['title']} — {page['error']}")
        except Exception as exc:  # noqa: BLE001
            page["publication_status"] = "failed"
            page["error"] = str(exc)
            failed_count += 1
            print(f"  [error]   {page['title']} — {page['error']}")

    if not dry_run:
        if failed_count == 0 and published_count > 0:
            package["publication_status"] = "published"
            package["reason"] = f"All {published_count} page(s) published successfully at {_utc_now()}."
        elif failed_count > 0 and published_count > 0:
            package["publication_status"] = "partial"
            package["reason"] = (
                f"{published_count} page(s) published, {failed_count} failed at {_utc_now()}."
            )
        elif failed_count > 0 and published_count == 0:
            package["publication_status"] = "failed"
            package["reason"] = f"All {failed_count} page(s) failed at {_utc_now()}."
        # else: all skipped — leave status unchanged

        # Atomic write: write to a temp file, then rename
        tmp = publication_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(package, indent=2), encoding="utf-8")
        tmp.replace(publication_file)
        print(f"\nUpdated: {publication_file}")

    return package


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentic-sdlc-publish",
        description="Publish pending Confluence pages from a workflow publication package.",
    )
    parser.add_argument(
        "--publication-file",
        required=True,
        help="Path to the *-confluence-publication.json file.",
    )
    parser.add_argument(
        "--repo-root",
        help="Repository root path. Defaults to the repo containing this module.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be published without calling the Confluence API.",
    )
    return parser


def _repo_root_from_module() -> Path:
    return Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    pub_file = Path(args.publication_file).resolve()
    repo_root = Path(args.repo_root).resolve() if args.repo_root else _repo_root_from_module()

    print(f"Publication file : {pub_file}")
    print(f"Repository root  : {repo_root}")
    print(f"Dry run          : {args.dry_run}")
    print()

    try:
        result = publish_from_package(pub_file, repo_root, dry_run=args.dry_run)
    except (FileNotFoundError, EnvironmentError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    top_status = result.get("publication_status", "unknown")
    print(f"\nFinal publication status: {top_status}")
    return 0 if top_status in ("published", "pending") else 1


if __name__ == "__main__":
    sys.exit(main())
