"""Check the repository's Python and Markdown file size limits."""

from pathlib import Path


def find_violations(root: Path) -> list[str]:
    """Find files that exceed their line count limit.

    Args:
        root: Directory containing the repository files.

    Returns:
        One message per oversized file, with its repository-relative path.
    """
    limits = {
        "src/**/*.py": 500,
        "src/**/*.js": 500,
        "src/**/*.css": 500,
        "site/**/*.js": 500,
        "site/**/*.css": 500,
        "scripts/**/*.py": 500,
        "tests/**/*.py": 500,
        "docs/*.md": 150,
        "README.md": 150,
    }
    violations: list[str] = []
    for pattern, limit in limits.items():
        for path in sorted(root.glob(pattern)):
            if path.is_file():
                with path.open(encoding="utf-8") as source:
                    line_count = sum(1 for _ in source)
                if line_count > limit:
                    relative_path = path.relative_to(root).as_posix()
                    violations.append(f"{relative_path}: {line_count} lines (limit {limit})")
    return violations


def main() -> int:
    """Print violations and return a failing exit status when any exist."""
    violations = find_violations(Path(__file__).resolve().parents[1])
    for violation in violations:
        print(violation)
    return int(bool(violations))


if __name__ == "__main__":
    raise SystemExit(main())
