"""The declarative CLI spec: grammar, parsing, dispatch, exit flags."""

import argparse

import pytest

from sementa import cli_support as cli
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
        "--fee=0~nope",
    ],
)
def test_malformed_spec_fails_at_declaration(spec: str) -> None:
    with pytest.raises(ValueError):
        cmd("bad", "bad spec", spec)


def test_spec_help_text_by_key() -> None:
    command = cmd("pay", "pay", "--amount!~usd request~request-ref --force+~only-open")
    assert [arg.help_text for arg in command.args] == [
        "USD amount, exact cents",
        "request id or code",
        "exit 1 if any open",
    ]


def test_pick_dispatch_and_flagged(store: Store) -> None:
    args = argparse.Namespace(code="T-1", count=3, other="ignored")
    assert pick(args, "code count") == {"code": "T-1", "count": 3}
    table = {"make": lambda _store, ns: (ns.code, 0)}
    assert dispatch("make", table, store, args) == ("T-1", 0)
    assert flagged([]) == ([], 0)
    assert flagged([1]) == ([1], 1)
    assert flagged({"healthy": True}, when=False) == ({"healthy": True}, 0)
    assert flagged({"healthy": False}, when=True) == ({"healthy": False}, 1)


class _Row:
    def __init__(self, value: int) -> None:
        self.value = value

    def as_dict(self) -> dict[str, object]:
        return {"value": self.value}


def test_handler_row_factories(store: Store) -> None:
    args = argparse.Namespace(code="T-1", count=3, thing_id=7)
    record = cli.record(lambda _s, **kw: _Row(kw["count"]), "code count")
    assert record(store, args) == ({"value": 3}, 0)
    by_id = cli.record(lambda _s, thing_id, **kw: _Row(thing_id), by="thing_id")
    assert by_id(store, args) == ({"value": 7}, 0)
    positional = cli.listing(
        lambda _s, thing_id, count: [_Row(thing_id + count)], by="thing_id", pos="count"
    )
    assert positional(store, args) == ([{"value": 10}], 0)
    assert cli.answer(lambda _s: {"ok": True})(store, args) == ({"ok": True}, 0)
    assert cli.flagged_answer(lambda _s: [])(store, args) == ([], 0)
    assert cli.flagged_answer(lambda _s: [1])(store, args) == ([1], 1)


def test_group_binds_spec_rows_and_dispatch(store: Store) -> None:
    group = cli.Group(
        "seed-health",
        "health",
        (("show", "show one", "thing_id:int"), ("ping", "ping")),
        {
            "show": cli.answer(lambda _s, thing_id: {"id": thing_id}, by="thing_id"),
            "ping": cli.answer(lambda _s: "pong"),
        },
    )
    assert group.dest == "seed_health_command"
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="group", required=True)
    group.register(subparsers)
    args = parser.parse_args(["seed-health", "show", "4"])
    assert group.handle(store, args) == ({"id": 4}, 0)


def test_dashboard_factory_exit_codes(store: Store) -> None:
    import argparse

    from sementa import cli_support as cli

    healthy = cli.dashboard(lambda store: {"healthy": True})
    assert healthy(store, argparse.Namespace()) == ({"healthy": True}, 0)
    unhealthy = cli.dashboard(lambda store: {"compliant": False}, key="compliant")
    assert unhealthy(store, argparse.Namespace())[1] == 1


def test_group_rejects_duplicate_or_unmatched_commands() -> None:
    handler = cli.answer(lambda _s: "pong")
    with pytest.raises(ValueError, match="duplicate commands"):
        cli.Group("dup", "duplicates", (("ping", "ping"), ("ping", "again")), {"ping": handler})
    with pytest.raises(ValueError, match="do not match"):
        cli.Group("dead", "dead handler", (("ping", "ping"),), {"ping": handler, "pong": handler})


def test_group_derives_handler_fields_from_spec(store: Store) -> None:
    """Omitted field lists come from the spec, positionals excluded.

    The spec already names every argument once; the handler row
    restating the same names as a field list only drifted. Binding
    derives keyword fields from the command's arguments, drops the
    ``by``/``pos`` positionals (passed positionally instead), and
    honours dest overrides and shared expansions like ``...page``.
    """
    seen: dict[str, object] = {}

    def capture(_store: Store, thing_id: int, **kwargs: object) -> dict[str, object]:
        seen.update(kwargs)
        return {"id": thing_id}

    group = cli.Group(
        "derive",
        "derivation",
        (
            ("make", "make one", "thing_id:int --code! --type>thing_type --force+ ...notes"),
            ("list", "list them", "--status@CHAMBER_STATUSES ...page"),
        ),
        {
            "make": cli.answer(capture, by="thing_id"),
            "list": cli.answer(lambda _s, **kw: seen.update(kw) or []),
        },
    )
    parser = argparse.ArgumentParser()
    group.register(parser.add_subparsers(dest="group", required=True))
    args = parser.parse_args(
        ["derive", "make", "9", "--code", "T-9", "--type", "z", "--force", "--notes", "hi"]
    )
    assert group.handle(store, args) == ({"id": 9}, 0)
    assert seen == {"code": "T-9", "thing_type": "z", "force": True, "notes": "hi"}
    seen.clear()
    args = parser.parse_args(["derive", "list", "--status", "operational", "--limit", "5"])
    assert group.handle(store, args) == ([], 0)
    assert seen == {"status": "operational", "limit": 5, "offset": 0}


def test_explicit_handler_fields_still_win(store: Store) -> None:
    """A stated field list forwards exactly that subset, unbound too."""
    group = cli.Group(
        "subset",
        "subset forwarding",
        (("make", "make one", "--code! --count!:int"),),
        {"make": cli.answer(lambda _s, **kw: kw, "code")},
    )
    parser = argparse.ArgumentParser()
    group.register(parser.add_subparsers(dest="group", required=True))
    args = parser.parse_args(["subset", "make", "--code", "T-1", "--count", "3"])
    assert group.handle(store, args) == ({"code": "T-1"}, 0)
    unbound = cli.answer(lambda _s, **kw: kw, "code")
    assert unbound(store, argparse.Namespace(code="T-2", count=4)) == ({"code": "T-2"}, 0)
    bare = cli.answer(lambda _s: "pong")
    assert bare(store, argparse.Namespace()) == ("pong", 0)
