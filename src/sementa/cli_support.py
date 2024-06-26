"""Shared CLI plumbing: declarative command specs and handler results.

Every command group declares its parser as data -- a tuple of
:class:`Command` rows, each holding :class:`Arg` rows -- and its
handler as a dispatch table from subcommand name to a one-line call
into the domain. Parsing, formatting, pagination, and the exit-code
conventions therefore live here once; a group module states only
what is specific to it (names, help, arguments, which domain
function answers), so groups cannot drift from the contract the
others follow and a new command is a row, not a copied block.
"""

import argparse
import dataclasses
import re
import typing

from sementa import declarations
from sementa.store import Store

HandlerResult = tuple[object, int]
Subparsers: typing.TypeAlias = "argparse._SubParsersAction[argparse.ArgumentParser]"
Handler = typing.Callable[[Store, argparse.Namespace], HandlerResult]

_KINDS: dict[str, type[object]] = {"str": str, "int": int, "float": float}


class RecordLike(typing.Protocol):
    def as_dict(self) -> dict[str, object]: ...


@dataclasses.dataclass(frozen=True)
class Arg:
    """One parser argument, declared as data.

    ``name`` is the flag (``--lot-id``) or, without dashes, the
    positional. ``kind`` names the value type; ``choices`` closes
    the vocabulary; ``dest`` overrides the attribute argparse would
    derive (needed when the flag is a Python keyword or a domain
    field name differs, e.g. ``--type`` landing in ``donor_type``).
    """

    name: str
    kind: str = "str"
    required: bool = False
    default: object = None
    choices: tuple[str, ...] | None = None
    dest: str | None = None
    action: str | None = None
    help_text: str = ""


def req(
    name: str, kind: str = "str", *, choices: tuple[str, ...] | None = None, dest: str | None = None
) -> Arg:
    """A required option: the command is unusable without it."""
    return Arg(name, kind, required=True, choices=choices, dest=dest)


def opt(
    name: str,
    default: object = None,
    kind: str = "str",
    *,
    choices: tuple[str, ...] | None = None,
    dest: str | None = None,
) -> Arg:
    """An optional option carrying its default in the declaration."""
    return Arg(name, kind, default=default, choices=choices, dest=dest)


def flag(name: str) -> Arg:
    """A boolean switch, off unless present."""
    return Arg(name, action="store_true", default=False)


def pos(name: str, kind: str = "str", *, choices: tuple[str, ...] | None = None) -> Arg:
    """A positional argument, always required by argparse."""
    return Arg(name, kind, choices=choices)


# Arguments several groups share, declared once so their defaults
# and spellings cannot drift between commands.
NOTES = opt("--notes", "")
REASON = opt("--reason", "")
LIMIT = opt("--limit", 500, "int")
PAGE = (LIMIT, opt("--offset", 0, "int"))
SAMPLE_TEST = (
    req("--lot-id", "int"),
    req("--test-date"),
    req("--seeds-tested", "int"),
    req("--analyst"),
    NOTES,
)


@dataclasses.dataclass(frozen=True)
class Command:
    """One subcommand: name, help line, and its arguments."""

    name: str
    help: str
    args: tuple[Arg, ...] = ()


# -- Spec strings -----------------------------------------------------
#
# A command's arguments are usually a flat list of simple options, so
# groups declare them as one spec string per command and cmd() parses
# it into Arg rows. Grammar, one whitespace-separated token per
# argument:
#
#   name            positional          name:int   typed positional
#   name@VOCAB      positional choices  name@a|b   literal choices
#   --flag!         required option     --flag!:int  required, typed
#   --flag          optional, default None
#   --flag=         optional, default ""   --flag=unknown  default value
#   --flag=0.85:float / --flag=500:int     typed default, converted here
#   --flag@VOCAB    choices from declarations (the single vocabulary home)
#   --flag=unknown@VOCAB                   default plus choices
#   --type!@DONOR_TYPES>donor_type         dest override after ">"
#   --force+        boolean switch
#   --fee=0~usd     help text by key from HELP_TEXTS below
#   ...page ...notes ...reason ...limit ...sample-test
#                   shared argument sets, expanded in place
#
# Anything outside the grammar raises ValueError at import time, so a
# malformed spec fails the test suite, never a curator's invocation.

_EXPANSIONS: dict[str, tuple[Arg, ...]] = {}

# Per-argument help that more than one command needs, keyed for the
# ~key spec suffix so the wording stays identical everywhere.
HELP_TEXTS: dict[str, str] = {
    "usd": "USD amount, exact cents",
    "request-ref": "request id or code",
    "operator-code": "operator code; used as --actor",
    "suspend-reason": "required when suspending",
    "scale-values": "comma-separated qualitative states",
    "core-trait": "core trait for completeness checks",
    "organism": "pathogen or pest name",
    "only-open": "exit 1 if any open",
    "output-file": "write to this file instead of stdout",
    "input-file": "input file path, or - for stdin",
    "export-file": "export file path",
    "manifest-file": "manifest JSON file path",
    "by-actor": "only entries by this actor",
    "tested-only": "exclude never-tested lots",
    "health-result": "derived from the counts; assert only inconclusive",
    "follow-up-test": "follow-up viability test, if already run",
    "export-format": "csv (default), mcpd, json, lots, viability, or dwc",
    "manifest-output": "write the sha256/row-count manifest to this file",
    "donor-fallback": "donor for donation rows without a donor code",
    "dry-run": "validate against this database, write nothing",
}


def _register_expansions() -> None:
    _EXPANSIONS.update(
        {
            "page": PAGE,
            "notes": (NOTES,),
            "reason": (REASON,),
            "limit": (LIMIT,),
            "sample-test": SAMPLE_TEST,
        }
    )


_TOKEN = re.compile(
    r"^(?P<name>--[a-z][a-z0-9-]*|[a-z][a-z0-9_]*)"
    r"(?P<required>!)?"
    r"(?:=(?P<default>[^:@>+~]*))?"
    r"(?::(?P<kind>int|float))?"
    r"(?:@(?P<choices>[A-Z][A-Z_]*|[a-z0-9_]+(?:\|[a-z0-9_]+)+))?"
    r"(?:>(?P<dest>[a-z][a-z0-9_]*))?"
    r"(?P<switch>\+)?"
    r"(?:~(?P<help>[a-z][a-z-]*))?$"
)


def _choices(spec: str | None, token: str) -> tuple[str, ...] | None:
    if spec is None:
        return None
    if "|" in spec:
        return tuple(spec.split("|"))
    vocabulary = getattr(declarations, spec, None)
    if not isinstance(vocabulary, tuple):
        raise ValueError(f"unknown vocabulary in CLI spec token {token!r}: {spec}")
    return typing.cast(tuple[str, ...], vocabulary)


def _default(raw: str | None, kind: str, token: str) -> object:
    if raw is None:
        return None
    if kind == "int":
        return int(raw)
    if kind == "float":
        return float(raw)
    return raw


def _parse_token(token: str) -> tuple[Arg, ...]:
    if token.startswith("..."):
        expansion = _EXPANSIONS.get(token[3:])
        if expansion is None:
            raise ValueError(f"unknown CLI spec expansion: {token!r}")
        return expansion
    match = _TOKEN.match(token)
    if match is None:
        raise ValueError(f"malformed CLI spec token: {token!r}")
    parts = match.groupdict()
    kind = parts["kind"] or "str"
    help_text = ""
    if parts["help"]:
        if parts["help"] not in HELP_TEXTS:
            raise ValueError(f"unknown help key in CLI spec token {token!r}: {parts['help']}")
        help_text = HELP_TEXTS[parts["help"]]
    if parts["switch"]:
        if not parts["name"].startswith("--") or parts["required"] or parts["default"] is not None:
            raise ValueError(f"switch token takes no other marks: {token!r}")
        return (dataclasses.replace(flag(parts["name"]), help_text=help_text),)
    if not parts["name"].startswith("--"):
        if parts["required"] or parts["default"] is not None or parts["dest"]:
            raise ValueError(f"positional token takes no !, =, or > marks: {token!r}")
        arg = Arg(
            parts["name"], kind, choices=_choices(parts["choices"], token), help_text=help_text
        )
        return (arg,)
    if parts["required"] and parts["default"] is not None:
        raise ValueError(f"required option cannot carry a default: {token!r}")
    arg = Arg(
        parts["name"],
        kind,
        required=bool(parts["required"]),
        default=_default(parts["default"], kind, token),
        choices=_choices(parts["choices"], token),
        dest=parts["dest"],
        help_text=help_text,
    )
    return (arg,)


def cmd(name: str, help_text: str, spec: str = "") -> Command:
    """One subcommand declared as a spec string (grammar above)."""
    args: list[Arg] = []
    for token in spec.split():
        args.extend(_parse_token(token))
    return Command(name, help_text, tuple(args))


_register_expansions()


def _add_argument(parser: argparse.ArgumentParser, arg: Arg) -> None:
    if arg.action is not None:
        parser.add_argument(
            arg.name, action=arg.action, default=arg.default, help=arg.help_text or None
        )
        return
    kwargs: dict[str, object] = {"type": _KINDS[arg.kind]}
    if arg.help_text:
        kwargs["help"] = arg.help_text
    if arg.choices is not None:
        kwargs["choices"] = arg.choices
    if arg.dest is not None:
        kwargs["dest"] = arg.dest
    if arg.name.startswith("--"):
        kwargs["required"] = arg.required
        kwargs["default"] = arg.default
    parser.add_argument(arg.name, **kwargs)  # type: ignore[arg-type]


def add_group(
    subparsers: Subparsers, name: str, help_text: str, dest: str, commands: tuple[Command, ...]
) -> None:
    """Register one command group from its declarative spec."""
    group = subparsers.add_parser(name, help=help_text)
    sub = group.add_subparsers(dest=dest, required=True)
    for command in commands:
        parser = sub.add_parser(command.name, help=command.help)
        for arg in command.args:
            _add_argument(parser, arg)


def add_commands(
    subparsers: Subparsers, commands: tuple[Command | tuple[str, str] | tuple[str, str, str], ...]
) -> None:
    """Register top-level commands (no enclosing group) from a spec."""
    for row in commands:
        command = row if isinstance(row, Command) else cmd(*row)
        parser = subparsers.add_parser(command.name, help=command.help)
        for arg in command.args:
            _add_argument(parser, arg)


def pick(args: argparse.Namespace, names: str) -> dict[str, typing.Any]:
    """The named namespace fields as keyword arguments.

    Handler rows forward exactly the fields the domain function
    takes, named once as a space-separated list, instead of
    restating ``field=args.field`` for every parameter.
    """
    return {name: getattr(args, name) for name in names.split()}


class Group:
    """One command group: spec plus dispatch table, self-registering.

    A group module declares its commands as ``(name, help, spec)``
    rows and its handlers as a dispatch table, and binds them here;
    registration and dispatch (including the ``<name>_command``
    namespace attribute) are derived, not restated per group.
    """

    def __init__(
        self,
        name: str,
        help_text: str,
        commands: tuple[Command | tuple[str, str] | tuple[str, str, str], ...],
        handlers: dict[str, Handler],
    ) -> None:
        self.name = name
        self.help = help_text
        self.commands = tuple(
            command if isinstance(command, Command) else cmd(*command) for command in commands
        )
        self.handlers = {
            command.name: (handler.bind(command) if isinstance(handler, _RowHandler) else handler)
            for command in self.commands
            for handler in [handlers[command.name]]
            if command.name in handlers
        }
        # Handlers with no command stay visible for the mismatch
        # check below instead of being silently dropped.
        self.handlers.update(
            {name: handler for name, handler in handlers.items() if name not in self.handlers}
        )
        names = [command.name for command in self.commands]
        if len(names) != len(set(names)):
            raise ValueError(f"duplicate commands in group {name}: {names}")
        if set(names) != set(handlers):
            raise ValueError(
                f"group {name} handlers {sorted(handlers)}"
                f" do not match commands {sorted(names)}"
            )

    @property
    def dest(self) -> str:
        return f"{self.name.replace('-', '_')}_command"

    def register(self, subparsers: Subparsers) -> None:
        add_group(subparsers, self.name, self.help, self.dest, self.commands)

    def handle(self, store: Store, args: argparse.Namespace) -> HandlerResult:
        return dispatch(getattr(args, self.dest), self.handlers, store, args)


def dispatch(
    command: str, table: dict[str, Handler], store: Store, args: argparse.Namespace
) -> HandlerResult:
    """Answer ``command`` through its group's dispatch table."""
    return table[command](store, args)


def record_result(record: RecordLike) -> HandlerResult:
    """Uniform single-record answer: the record as a dict, exit 0."""
    return record.as_dict(), 0


def listing_payload(rows: typing.Sequence[RecordLike]) -> HandlerResult:
    """Uniform list answer: records as dicts, exit 0."""
    return [row.as_dict() for row in rows], 0


def flagged(rows: object, *, when: bool | None = None) -> HandlerResult:
    """Report answer: exit 1 when the report flags anything.

    The default reads a sequence's emptiness; pass ``when`` for
    payloads whose flag is a derived condition (a dashboard dict,
    any-of several queues).
    """
    condition = bool(rows) if when is None else when
    return rows, 1 if condition else 0


# Handler-row factories: most rows are "call the domain function with
# these namespace fields, format the answer this way". Declaring the
# row as data (function, optional positional id field) replaces a
# copied lambda per command. ``by`` names a positional id argument;
# ``pos`` names further positional fields in order. The keyword
# fields are derived from the command spec when the group binds the
# row -- every argument the spec declares, minus the positional
# ones -- because the spec already names them once and a restated
# list only ever drifted from it. Pass ``fields`` explicitly only
# when a handler forwards a subset or a renamed field.


class _RowHandler:
    """A handler row awaiting its command spec for field derivation."""

    def __init__(
        self,
        func: typing.Callable[..., object],
        fields: str | None,
        by: str,
        pos: str,
        wrap: typing.Callable[[typing.Any], HandlerResult],
    ) -> None:
        self.func = func
        self.fields = fields
        self.by = by
        self.pos = pos
        self.wrap = wrap

    def bind(self, command: Command) -> Handler:
        """The handler with fields derived from ``command``'s spec."""
        positional = [name for name in (self.by, *self.pos.split()) if name]
        if self.fields is None:
            derived = [
                arg.dest or arg.name.lstrip("-").replace("-", "_")
                for arg in command.args
                if (arg.dest or arg.name.lstrip("-").replace("-", "_")) not in positional
            ]
            fields = " ".join(derived)
        else:
            fields = self.fields
        func, wrap = self.func, self.wrap

        def handle(store: Store, args: argparse.Namespace) -> HandlerResult:
            values = [getattr(args, name) for name in positional]
            return wrap(func(store, *values, **pick(args, fields)))

        return handle

    def __call__(self, store: Store, args: argparse.Namespace) -> HandlerResult:
        # Unbound (no group spec): only the explicit fields, if any.
        return self.bind(Command("", ""))(store, args)


def _row(
    func: typing.Callable[..., object],
    fields: str | None,
    by: str,
    pos: str,
    wrap: typing.Callable[[typing.Any], HandlerResult],
) -> Handler:
    return typing.cast(Handler, _RowHandler(func, fields, by, pos, wrap))


def record(
    func: typing.Callable[..., RecordLike],
    fields: str | None = None,
    *,
    by: str = "",
    pos: str = "",
) -> Handler:
    """Row answering with one record."""
    return _row(func, fields, by, pos, record_result)


def listing(
    func: typing.Callable[..., typing.Sequence[RecordLike]],
    fields: str | None = None,
    *,
    by: str = "",
    pos: str = "",
) -> Handler:
    """Row answering with a list of records."""
    return _row(func, fields, by, pos, listing_payload)


def answer(
    func: typing.Callable[..., object], fields: str | None = None, *, by: str = "", pos: str = ""
) -> Handler:
    """Row answering with a report payload, exit 0."""
    return _row(func, fields, by, pos, lambda payload: (payload, 0))


def dashboard(
    func: typing.Callable[..., dict[str, object]],
    fields: str | None = None,
    *,
    key: str = "healthy",
) -> Handler:
    """Row answering with a dashboard dict, exit 1 while unhealthy."""
    return _row(func, fields, "", "", lambda payload: flagged(payload, when=not payload[key]))


def flagged_answer(
    func: typing.Callable[..., object], fields: str | None = None, *, by: str = "", pos: str = ""
) -> Handler:
    """Row answering with a report payload, exit 1 when it flags."""
    return _row(func, fields, by, pos, flagged)


def page_arguments(parser: argparse.ArgumentParser) -> None:
    """Shared listing bounds; domain validation rejects bad values."""
    for arg in PAGE:
        _add_argument(parser, arg)


def sample_test_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments every sampled lot test shares (viability, health)."""
    for arg in SAMPLE_TEST:
        _add_argument(parser, arg)
