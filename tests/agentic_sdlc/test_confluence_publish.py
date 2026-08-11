"""Unit tests for agentic_sdlc.confluence_publish."""

from __future__ import annotations

import json
import unittest.mock as mock
import urllib.error
from io import BytesIO
from pathlib import Path

import pytest

from agentic_sdlc.confluence_publish import (
    _Credentials,
    _load_credentials,
    _md_to_storage,
    publish_from_package,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_CREDS = dict(
    CONFLUENCE_URL="https://example.atlassian.net",
    CONFLUENCE_USERNAME="user@example.com",
    CONFLUENCE_PERSONAL_TOKEN="token123",
    CONFLUENCE_SPACE="SDLC",
)


def _make_package(pages: list[dict], status: str = "pending") -> dict:
    return {
        "run_id": "WF-TEST-0001",
        "publication_status": status,
        "reason": "test",
        "pages": pages,
    }


def _fake_api_response(page_id: str = "42") -> mock.MagicMock:
    body = json.dumps(
        {
            "id": page_id,
            "_links": {
                "base": "https://example.atlassian.net/wiki",
                "webui": f"/spaces/SDLC/pages/{page_id}/Title",
            },
        }
    ).encode()
    cm = mock.MagicMock()
    cm.__enter__ = mock.Mock(return_value=cm)
    cm.__exit__ = mock.Mock(return_value=False)
    cm.read = mock.Mock(return_value=body)
    return cm


def _fake_search_response(results: list[dict]) -> mock.MagicMock:
    body = json.dumps({"results": results}).encode()
    cm = mock.MagicMock()
    cm.__enter__ = mock.Mock(return_value=cm)
    cm.__exit__ = mock.Mock(return_value=False)
    cm.read = mock.Mock(return_value=body)
    return cm


def _write_mcp_config(repo_root: Path) -> None:
    path = repo_root / "mcp-config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "servers": {
                    "confluence-mcp": {
                        "type": "stdio",
                        "env": {
                            "CONFLUENCE_URL": "${CONFLUENCE_URL}",
                            "CONFLUENCE_USERNAME": "${CONFLUENCE_USERNAME}",
                            "CONFLUENCE_PERSONAL_TOKEN": "${CONFLUENCE_PERSONAL_TOKEN}",
                            "CONFLUENCE_SPACE": "${CONFLUENCE_SPACE}",
                        },
                    }
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# _load_credentials
# ---------------------------------------------------------------------------

def test_load_credentials_raises_when_env_var_missing(monkeypatch):
    for key in _CREDS:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(EnvironmentError) as exc_info:
        _load_credentials()
    msg = str(exc_info.value)
    assert "CONFLUENCE_URL" in msg
    assert "CONFLUENCE_PERSONAL_TOKEN" in msg


def test_load_credentials_raises_naming_only_missing_var(monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    monkeypatch.delenv("CONFLUENCE_SPACE")
    with pytest.raises(EnvironmentError) as exc_info:
        _load_credentials()
    assert "CONFLUENCE_SPACE" in str(exc_info.value)
    assert "CONFLUENCE_URL" not in str(exc_info.value)


def test_load_credentials_succeeds_when_all_set(monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    creds = _load_credentials()
    assert isinstance(creds, _Credentials)
    assert creds.url == "https://example.atlassian.net"
    assert creds.space == "SDLC"


# ---------------------------------------------------------------------------
# _md_to_storage
# ---------------------------------------------------------------------------

def test_md_to_storage_converts_headings():
    result = _md_to_storage("# Title\n## Sub\n### Sub2")
    assert "<h1>Title</h1>" in result
    assert "<h2>Sub</h2>" in result
    assert "<h3>Sub2</h3>" in result


def test_md_to_storage_wraps_fenced_code_blocks():
    md = "```python\nprint('hello')\n```"
    result = _md_to_storage(md)
    assert '<ac:structured-macro ac:name="code">' in result
    assert "<ac:parameter ac:name=\"language\">python</ac:parameter>" in result
    assert "print('hello')" in result


def test_md_to_storage_converts_table():
    md = "| A | B |\n|---|---|\n| 1 | 2 |"
    result = _md_to_storage(md)
    assert "<table>" in result
    assert "<th>A</th>" in result
    assert "<td>1</td>" in result


def test_md_to_storage_converts_bold_and_inline_code():
    result = _md_to_storage("This is **bold** and `code`.")
    assert "<strong>bold</strong>" in result
    assert "<code>code</code>" in result


def test_md_to_storage_converts_unordered_list():
    result = _md_to_storage("- alpha\n- beta\n- gamma")
    assert "<ul>" in result
    assert "<li>alpha</li>" in result
    assert "<li>gamma</li>" in result


def test_md_to_storage_converts_links():
    result = _md_to_storage("[Click here](https://example.com)")
    assert '<a href="https://example.com">Click here</a>' in result


# ---------------------------------------------------------------------------
# dry_run
# ---------------------------------------------------------------------------

def test_dry_run_does_not_call_api(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)

    package = _make_package([
        {
            "title": "Verification Report",
            "content": "# Report\nAll good.",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    with mock.patch("urllib.request.urlopen") as mock_open:
        result = publish_from_package(pub_file, tmp_path, dry_run=True)

    mock_open.assert_not_called()
    # File should not be mutated in dry-run
    reloaded = json.loads(pub_file.read_text(encoding="utf-8"))
    assert reloaded["pages"][0]["publication_status"] == "pending"


# ---------------------------------------------------------------------------
# publish_from_package — success path
# ---------------------------------------------------------------------------

def test_publish_updates_json_on_success(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Verification Report",
            "content": "# Verification Report\nAll tests passed.",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    with mock.patch("urllib.request.urlopen", return_value=_fake_api_response("99")):
        result = publish_from_package(pub_file, tmp_path, dry_run=False)

    page = result["pages"][0]
    assert page["publication_status"] == "published"
    assert page["page_id"] == "99"
    assert "example.atlassian.net" in page["page_url"]
    assert result["publication_status"] == "published"

    # Verify persisted to disk
    saved = json.loads(pub_file.read_text(encoding="utf-8"))
    assert saved["pages"][0]["page_id"] == "99"
    assert saved["publication_status"] == "published"


def test_publish_skips_already_published_pages(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Already Done",
            "content": "# Report",
            "publication_status": "published",
            "page_id": "55",
            "page_url": "https://example.atlassian.net/wiki/spaces/SDLC/pages/55",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    with mock.patch("urllib.request.urlopen") as mock_open:
        result = publish_from_package(pub_file, tmp_path, dry_run=False)

    mock_open.assert_not_called()
    assert result["pages"][0]["page_id"] == "55"


def test_publish_records_failed_status_on_http_error(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Report",
            "content": "# Report",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    http_err = urllib.error.HTTPError(
        url="https://example.atlassian.net/wiki/rest/api/content",
        code=403,
        msg="Forbidden",
        hdrs=None,  # type: ignore[arg-type]
        fp=BytesIO(b"Not authorized"),
    )
    with mock.patch("urllib.request.urlopen", side_effect=http_err):
        result = publish_from_package(pub_file, tmp_path, dry_run=False)

    page = result["pages"][0]
    assert page["publication_status"] == "failed"
    assert "403" in page["error"]
    assert result["publication_status"] == "failed"


def test_publish_raises_for_missing_publication_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        publish_from_package(tmp_path / "nonexistent.json", tmp_path)


# ---------------------------------------------------------------------------
# publish_from_package — create-or-update behavior
# ---------------------------------------------------------------------------

def test_publish_creates_page_when_title_not_found(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Verification Report",
            "content": "# Verification Report\nAll tests passed.",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    search_response = _fake_search_response([])
    create_response = _fake_api_response("99")

    def _dispatch(req, *args, **kwargs):
        return search_response if req.get_method() == "GET" else create_response

    with mock.patch("urllib.request.urlopen", side_effect=_dispatch):
        result = publish_from_package(pub_file, tmp_path, dry_run=False)

    page = result["pages"][0]
    assert page["publication_status"] == "published"
    assert page["action"] == "created"
    assert page["page_id"] == "99"


def test_publish_updates_existing_page_preserving_version_history(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Verification Report",
            "content": "# Verification Report\nUpdated content.",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    search_response = _fake_search_response([{"id": "77", "version": {"number": 3}}])
    update_response = _fake_api_response("77")
    put_requests = []

    def _dispatch(req, *args, **kwargs):
        if req.get_method() == "GET":
            return search_response
        put_requests.append(req)
        return update_response

    with mock.patch("urllib.request.urlopen", side_effect=_dispatch):
        result = publish_from_package(pub_file, tmp_path, dry_run=False)

    page = result["pages"][0]
    assert page["publication_status"] == "published"
    assert page["action"] == "updated"
    assert page["page_id"] == "77"

    assert len(put_requests) == 1
    assert put_requests[0].get_method() == "PUT"
    put_payload = json.loads(put_requests[0].data.decode())
    # version incremented from the existing page's version (3 -> 4), so
    # Confluence records this as a new version on top of prior history
    # instead of overwriting it.
    assert put_payload["version"]["number"] == 4


def test_publish_does_not_call_create_when_page_already_exists(tmp_path, monkeypatch):
    for key, val in _CREDS.items():
        monkeypatch.setenv(key, val)
    _write_mcp_config(tmp_path)

    package = _make_package([
        {
            "title": "Verification Report",
            "content": "# Verification Report",
            "publication_status": "pending",
        }
    ])
    pub_file = tmp_path / "pub.json"
    pub_file.write_text(json.dumps(package), encoding="utf-8")

    search_response = _fake_search_response([{"id": "77", "version": {"number": 1}}])
    update_response = _fake_api_response("77")
    methods_called = []

    def _dispatch(req, *args, **kwargs):
        methods_called.append(req.get_method())
        return search_response if req.get_method() == "GET" else update_response

    with mock.patch("urllib.request.urlopen", side_effect=_dispatch):
        publish_from_package(pub_file, tmp_path, dry_run=False)

    assert "POST" not in methods_called
    assert methods_called == ["GET", "PUT"]
