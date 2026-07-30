"""Integration tests for doc_sync.sync_engine (end-to-end sync/check round trip)."""

from pathlib import Path

from doc_sync.models import ScanConfig
from doc_sync.sync_engine import check_doc, generate_doc


def _write_module(path: Path, documented: bool = True) -> None:
    if documented:
        path.write_text(
            '"""A sample module."""\n\n\ndef greet(name):\n    """Greets a person by name."""\n    return f"hi {name}"\n',
            encoding="utf-8",
        )
    else:
        path.write_text(
            '"""A sample module."""\n\n\ndef greet(name):\n    return f"hi {name}"\n',
            encoding="utf-8",
        )


def test_generate_doc_writes_expected_markdown(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _write_module(src / "greeter.py")

    output = tmp_path / "docs" / "API_REFERENCE.md"
    config = ScanConfig(root=src)

    result = generate_doc(config, output)

    assert output.exists()
    assert output.read_text(encoding="utf-8") == result.content
    assert "greet(name)" in result.content
    assert "Greets a person by name." in result.content


def test_check_doc_reports_in_sync_immediately_after_generate(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _write_module(src / "greeter.py")

    output = tmp_path / "docs" / "API_REFERENCE.md"
    config = ScanConfig(root=src)

    generate_doc(config, output)
    result = check_doc(config, output)

    assert result.in_sync is True
    assert result.diff == ""


def test_check_doc_detects_drift_after_source_change(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    module_path = src / "greeter.py"
    _write_module(module_path)

    output = tmp_path / "docs" / "API_REFERENCE.md"
    config = ScanConfig(root=src)

    generate_doc(config, output)

    # Simulate a code change that removes the docstring without updating docs.
    _write_module(module_path, documented=False)

    result = check_doc(config, output)

    assert result.in_sync is False
    assert "Not Found" in result.diff or "greet" in result.diff


def test_check_doc_treats_missing_output_file_as_out_of_sync(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _write_module(src / "greeter.py")

    output = tmp_path / "docs" / "API_REFERENCE.md"  # never generated
    config = ScanConfig(root=src)

    result = check_doc(config, output)

    assert result.in_sync is False
    assert "greet" in result.diff


def test_full_round_trip_resyncs_after_drift(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    module_path = src / "greeter.py"
    _write_module(module_path)

    output = tmp_path / "docs" / "API_REFERENCE.md"
    config = ScanConfig(root=src)

    generate_doc(config, output)
    _write_module(module_path, documented=False)
    assert check_doc(config, output).in_sync is False

    generate_doc(config, output)  # re-sync
    assert check_doc(config, output).in_sync is True
