"""Test the repository file size limits."""

from pathlib import Path

from scripts.check_sizes import find_violations


def test_flags_python_file_over_500_lines(tmp_path: Path) -> None:
    """Flag a Python file exceeding the limit in a nested source directory."""
    path = tmp_path / "src" / "package" / "large.py"
    path.parent.mkdir(parents=True)
    path.write_text("# line\n" * 501, encoding="utf-8")

    violations = find_violations(tmp_path)

    assert len(violations) == 1
    assert "src/package/large.py" in violations[0]


def test_flags_web_files_over_500_lines(tmp_path: Path) -> None:
    """Hold the script and style sheets of the web interface to the same limit."""
    for name in ("big.js", "big.css"):
        path = tmp_path / "src" / "package" / "web" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("/* line */\n" * 501, encoding="utf-8")

    violations = find_violations(tmp_path)

    assert len(violations) == 2


def test_flags_doc_over_150_lines(tmp_path: Path) -> None:
    """Flag a Markdown file exceeding the limit in docs."""
    path = tmp_path / "docs" / "x.md"
    path.parent.mkdir()
    path.write_text("line\n" * 151, encoding="utf-8")

    violations = find_violations(tmp_path)

    assert len(violations) == 1
    assert "docs/x.md" in violations[0]


def test_flags_root_readme_over_150_lines(tmp_path: Path) -> None:
    """Flag the root README if it exceeds the documentation limit."""
    (tmp_path / "README.md").write_text("line\n" * 151, encoding="utf-8")

    violations = find_violations(tmp_path)

    assert len(violations) == 1
    assert "README.md" in violations[0]


def test_accepts_files_at_limit(tmp_path: Path) -> None:
    """Accept files at the exact limit in each checked location."""
    for directory in ("src", "scripts", "tests"):
        path = tmp_path / directory / "exact.py"
        path.parent.mkdir()
        path.write_text("# line\n" * 500, encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "exact.md").write_text("line\n" * 150, encoding="utf-8")
    (tmp_path / "README.md").write_text("line\n" * 150, encoding="utf-8")

    assert find_violations(tmp_path) == []
