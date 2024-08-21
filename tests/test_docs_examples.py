import pathlib
import re
import shlex

from sementa.cli import main

REPO = pathlib.Path(__file__).resolve().parent.parent


def readme_commands() -> list[list[str]]:
    """Every `sementa ...` line in the README quick-start block."""
    text = (REPO / "README.md").read_text()
    commands: list[list[str]] = []
    in_bash = False
    pending = ""
    for line in text.splitlines():
        if line.strip() == "```bash":
            in_bash = True
            continue
        if in_bash and line.strip() == "```":
            in_bash = False
            continue
        if not in_bash:
            continue
        stripped = line.strip()
        if pending:
            stripped = pending + " " + stripped
            pending = ""
        if stripped.endswith("\\"):
            pending = stripped[:-1].strip()
            continue
        if stripped.startswith("sementa "):
            commands.append(shlex.split(stripped)[1:])
    return commands


def test_readme_quick_start_commands_run(tmp_path: pathlib.Path) -> None:
    commands = readme_commands()
    assert len(commands) >= 4, "README quick start should document real commands"
    for argv in commands:
        # Redirect the documented database into the test sandbox.
        argv = [
            str(tmp_path / "collection.db") if word == "collection.db" else word for word in argv
        ]
        assert main(argv) == 0, argv


def parser_flags() -> set[str]:
    """Every long flag anywhere in the parser tree."""
    import argparse

    from sementa.cli import build_parser

    flags: set[str] = set()
    stack = [build_parser()]
    while stack:
        parser = stack.pop()
        for action in parser._actions:
            flags.update(option for option in action.option_strings if option.startswith("--"))
            if isinstance(action, argparse._SubParsersAction):
                stack.extend(action.choices.values())
    return flags


def test_documented_flags_exist_in_parser() -> None:
    flags = parser_flags()
    for flag in ("--db", "--actor", "--json", "--version"):
        assert flag in flags
    for document in ("README.md", "docs/operations.md"):
        text = (REPO / document).read_text()
        for flag in re.findall(r"--[a-z][a-z0-9-]+", text):
            assert flag in flags, f"{document} documents unknown flag {flag}"


def test_version_single_source() -> None:
    import sementa

    pyproject = (REPO / "pyproject.toml").read_text()
    match = re.search(r'^version = "([^"]+)"', pyproject, re.MULTILINE)
    assert match is not None
    assert match.group(1) == sementa.__version__
    changelog = (REPO / "CHANGELOG.md").read_text()
    assert f"[{sementa.__version__}]" in changelog
