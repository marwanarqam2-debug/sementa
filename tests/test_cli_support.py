"""The declarative CLI spec: grammar, parsing, dispatch, exit flags."""

import argparse

import pytest

from sementa.cli_support import add_commands, add_group, cmd, dispatch, flagged, pick
from sementa.store import Store

COMMANDS = (
    cmd(
        "make",
        "make a thing",
        "--code! --count!:int --ratio=0.5:float --kind=annual@LIFE_FORMS"
        " --type>thing_type --force+ ...notes",
    ),
    cmd("show", "show a thing", "thing_id:int mode@x|y"),
    cmd("list", "list things", "--status@CHAMBER_STATUSES ...page"),
)


def build() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="group", required=True)
    add_group(subparsers, "thing", "manage things", "thing_command", COMMANDS)
    add_commands(subparsers, (cmd("ping", "ping", "--loud+"),))
    return parser


def test_spec_parses_required_optional_flag_and_dest() -> None:
    args = build().parse_args(["thing", "make", "--code", "T-1", "--count", "3"])
    assert (args.code, args.count, args.ratio, args.kind) == ("T-1", 3, 0.5, "annual")
    assert args.thing_type is None and args.force is False and args.notes == ""
    args = build().parse_args(
        ["thing", "make", "--code", "T-1", "--count", "3", "--type", "z", "--force"]
    )
    assert args.thing_type == "z" and args.force is True


def test_spec_positionals_page_and_top_level_commands() -> None:
    args = build().parse_args(["thing", "show", "7", "x"])
    assert (args.thing_id, args.mode) == (7, "x")
    args = build().parse_args(["thing", "list"])
    assert (args.status, args.limit, args.offset) == (None, 500, 0)
    assert build().parse_args(["ping", "--loud"]).loud is True
    assert build().parse_args(["ping"]).loud is False


def test_spec_rejects_missing_required_and_bad_choice() -> None:
    with pytest.raises(SystemExit):
        build().parse_args(["thing", "make", "--code", "T-1"])
    with pytest.raises(SystemExit):
        build().parse_args(["thing", "show", "7", "z"])


@pytest.mark.parametrize(
    "spec",
    [
        "--code!!",
        "--code!=x",
        "thing_id!",
        "thing_id=x",
        "--force!+",
        "--kind@NO_SUCH_VOCABULARY",
        "...nope",
        "--count=abc:int",
    ],
)
def test_malformed_spec_fails_at_declaration(spec: str) -> None:
    with pytest.raises(ValueError):
        cmd("bad", "bad spec", spec)


def test_pick_dispatch_and_flagged(store: Store) -> None:
    args = argparse.Namespace(code="T-1", count=3, other="ignored")
    assert pick(args, "code count") == {"code": "T-1", "count": 3}
    table = {"make": lambda _store, ns: (ns.code, 0)}
    assert dispatch("make", table, store, args) == ("T-1", 0)
    assert flagged([]) == ([], 0)
    assert flagged([1]) == ([1], 1)
    assert flagged({"healthy": True}, when=False) == ({"healthy": True}, 0)
    assert flagged({"healthy": False}, when=True) == ({"healthy": False}, 1)
