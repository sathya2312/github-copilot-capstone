"""Unit tests for doc_sync.scanner."""

from pathlib import Path

import pytest

from doc_sync.models import ScanConfig
from doc_sync.scanner import scan_file, scan_paths

FIXTURES = Path(__file__).parent / "fixtures"


def test_scan_file_extracts_documented_and_undocumented_items():
    items = scan_file(FIXTURES / "sample_module.py", root=FIXTURES)
    by_name = {item.qualified_name: item for item in items}

    module_item = by_name["sample_module.py"]
    assert module_item.kind == "module"
    assert module_item.status == "Documented"

    documented_fn = by_name["documented_function"]
    assert documented_fn.status == "Documented"
    assert documented_fn.signature == "(a, b=2)"

    undocumented_fn = by_name["undocumented_function"]
    assert undocumented_fn.status == "Not Found"
    assert undocumented_fn.docstring is None

    sample_class = by_name["SampleClass"]
    assert sample_class.kind == "class"
    assert sample_class.status == "Documented"

    documented_method = by_name["SampleClass.documented_method"]
    assert documented_method.kind == "method"
    assert documented_method.status == "Documented"

    undocumented_method = by_name["SampleClass.undocumented_method"]
    assert undocumented_method.status == "Not Found"


def test_scan_file_excludes_private_members_by_default():
    items = scan_file(FIXTURES / "sample_module.py", root=FIXTURES)
    names = {item.qualified_name for item in items}
    assert "_private_helper" not in names


def test_scan_file_includes_private_members_when_requested():
    items = scan_file(FIXTURES / "sample_module.py", root=FIXTURES, include_private=True)
    names = {item.qualified_name for item in items}
    assert "_private_helper" in names


def test_scan_paths_is_deterministically_sorted(tmp_path):
    (tmp_path / "b_module.py").write_text(
        '"""B module."""\n\n\ndef b_func():\n    """B func."""\n    pass\n',
        encoding="utf-8",
    )
    (tmp_path / "a_module.py").write_text(
        '"""A module."""\n\n\ndef a_func():\n    """A func."""\n    pass\n',
        encoding="utf-8",
    )

    config = ScanConfig(root=tmp_path)
    items, warnings = scan_paths(config)

    assert warnings == []
    file_order = [item.file_path for item in items]
    assert file_order == sorted(file_order)
    assert file_order[0] == "a_module.py"


def test_scan_paths_reports_syntax_error_as_warning_without_aborting(tmp_path):
    (tmp_path / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
    (tmp_path / "ok.py").write_text(
        '"""OK module."""\n\n\ndef ok_func():\n    """OK func."""\n    pass\n',
        encoding="utf-8",
    )

    config = ScanConfig(root=tmp_path)
    items, warnings = scan_paths(config)

    assert len(warnings) == 1
    assert "broken.py" in warnings[0].file_path
    assert "SyntaxError" in warnings[0].message

    file_names = {item.file_path for item in items}
    assert "ok.py" in file_names
    assert "broken.py" not in file_names


def test_scan_paths_raises_for_missing_root(tmp_path):
    missing = tmp_path / "does_not_exist"
    config = ScanConfig(root=missing)
    with pytest.raises(NotADirectoryError):
        scan_paths(config)
