import pathlib
import subprocess

REPO = pathlib.Path(__file__).resolve().parent.parent
FORBIDDEN_NAMES = {"STATE.md", "TODO.md", "PLAN.md", "NOTES.md", "SCRATCH.md", ".env", ".coverage"}
FORBIDDEN_SUFFIXES = {".log", ".db", ".pyc", ".swp", ".swo"}
FORBIDDEN_PARTS = {"__pycache__", ".venv", "htmlcov", "node_modules", ".pytest_cache"}


def tracked_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True
    )
    return result.stdout.splitlines()


def test_tracked_tree_has_no_internal_or_private_files() -> None:
    offenders = []
    for name in tracked_files():
        path = pathlib.Path(name)
        if path.name in FORBIDDEN_NAMES:
            offenders.append(name)
        if path.suffix in FORBIDDEN_SUFFIXES:
            offenders.append(name)
        if FORBIDDEN_PARTS & set(path.parts):
            offenders.append(name)
        if path.name.startswith(".env.") and path.name != ".env.example":
            offenders.append(name)
    assert offenders == []


def test_gitignore_covers_required_patterns() -> None:
    gitignore = (REPO / ".gitignore").read_text()
    for pattern in (
        ".env",
        "*.log",
        "__pycache__/",
        ".pytest_cache/",
        ".ruff_cache/",
        ".mypy_cache/",
        ".coverage",
        "htmlcov/",
        "dist/",
        "build/",
        "*.egg-info/",
        ".venv/",
        "node_modules/",
        ".DS_Store",
        "STATE.md",
        "TODO.md",
        "PLAN.md",
        "NOTES.md",
        "SCRATCH.md",
    ):
        assert pattern in gitignore, pattern


def test_no_todo_or_debug_markers_in_source() -> None:
    offenders = []
    for path in (REPO / "src").rglob("*.py"):
        text = path.read_text()
        for marker in (
            "TODO",
            "FIXME",
            "breakpoint(",
            "pdb.set_trace",
            "INTEGRATION:",
            "Integration notes",
            "Add to __all__",
        ):
            if marker in text:
                offenders.append(f"{path.name}: {marker}")
    assert offenders == []
