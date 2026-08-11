"""Unit tests for doc_sync.renderer."""

from doc_sync.models import DocItem
from doc_sync.renderer import render_markdown


def _item(kind, name, sig, doc, file_path, lineno):
    return DocItem(
        kind=kind,
        qualified_name=name,
        signature=sig,
        docstring=doc,
        file_path=file_path,
        lineno=lineno,
    )


def test_render_markdown_includes_coverage_summary():
    items = [
        _item("module", "a.py", "", "A module.", "a.py", 1),
        _item("function", "foo", "()", "Does foo.", "a.py", 3),
        _item("function", "bar", "()", None, "a.py", 6),
    ]
    output = render_markdown(items)
    assert "**Coverage:** 2 / 3 items documented." in output


def test_render_markdown_marks_missing_docstrings_as_not_found():
    items = [
        _item("function", "bar", "()", None, "a.py", 6),
    ]
    output = render_markdown(items)
    assert "_Not Found_" in output


def test_render_markdown_groups_by_file_and_preserves_order():
    items = [
        _item("module", "a.py", "", "A module.", "a.py", 1),
        _item("function", "foo", "()", "Does foo.", "a.py", 3),
        _item("module", "b.py", "", "B module.", "b.py", 1),
    ]
    output = render_markdown(items)
    a_index = output.index("## `a.py`")
    foo_index = output.index("Function: `foo()`")
    b_index = output.index("## `b.py`")
    assert a_index < foo_index < b_index


def test_render_markdown_is_deterministic_for_same_input():
    items = [
        _item("function", "foo", "()", "Does foo.", "a.py", 3),
    ]
    assert render_markdown(items) == render_markdown(items)
