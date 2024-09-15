"""Record factories: listers, getters, and the transaction decorator.

Split from store.py at the persistence/factory seam: Store owns
the connection and its rules; these builders turn each domain
module's table spec into its list/get functions so the shape is
declared once per entity instead of hand-copied per module.
store.py re-exports them, so existing imports keep working.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, NoReturn, ParamSpec, TypeVar, cast, overload

from sementa import declarations
from sementa.records import RecordT
from sementa.validation import optional_choice, optional_country

if TYPE_CHECKING:
    from sementa.store import Store


def _filter_choices(
    spec: str | dict[str, tuple[str, ...] | str | None],
) -> dict[str, tuple[str, ...] | str | None]:
    """Filter choices from a spec string or the older dict form.

    Spec rows are ``name`` (free filter), ``name@VOCABULARY``
    (choice filter resolved eagerly from declarations, so a typo
    fails at import), and ``name:country`` / ``name:int`` for the
    typed free filters. Order is filter order, preserved exactly.
    """
    if isinstance(spec, dict):
        return spec
    choices: dict[str, tuple[str, ...] | str | None] = {}
    for row in spec.split():
        name, _, kind = row.partition(":")
        if "@" in name:
            name, _, vocabulary = name.partition("@")
            choices[name] = getattr(declarations, vocabulary)
        else:
            choices[name] = kind or None
    return choices


def make_lister(
    table: str,
    record_type: type[RecordT],
    order_by: str,
    filter_spec: str | dict[str, tuple[str, ...] | str | None],
) -> Callable[..., list[RecordT]]:
    """Build a domain module's list function from its filter spec.

    Every registry listing is the same shape: optional equality
    filters (choice filters validated against their vocabulary),
    a fixed ordering, and pagination. Declaring that shape as data
    per entity replaces a hand-copied wrapper per module; callers
    pass filters positionally in spec order or by name, and
    limit/offset by name only, so a positional value can never be
    mistaken for pagination.
    """
    filter_choices = _filter_choices(filter_spec)
    names = list(filter_choices)

    def list_records(
        store: Store, *values: object, limit: int = 500, offset: int = 0, **named: object
    ) -> list[RecordT]:
        positional = list(values)
        if len(positional) > len(names):
            raise TypeError(f"too many filter values for {table}: {positional!r}")
        supplied = dict(zip(names, positional, strict=False))
        unknown = set(named) - set(names)
        if unknown:
            raise TypeError(f"unknown filters for {table}: {sorted(unknown)}")
        supplied.update(named)
        filters: dict[str, object | None] = {}
        for name, choices in filter_choices.items():
            value = supplied.get(name)
            if choices == "country":
                value = (
                    optional_country(name, value) or None
                    if value is None or isinstance(value, str)
                    else _bad_choice(name, value)
                )
            elif isinstance(choices, tuple):
                value = (
                    optional_choice(name, value if isinstance(value, str) else None, choices)
                    if value is None or isinstance(value, str)
                    else _bad_choice(name, value)
                )
            filters[name] = value
        return store.list_records(table, record_type, filters, order_by, limit, offset)

    return list_records


def _bad_choice(name: str, value: object) -> NoReturn:
    raise TypeError(f"filter {name} must be a string or None, got {type(value).__name__}")


def make_getter(
    table: str, entity: str, record_type: type[RecordT]
) -> Callable[[Store, int], RecordT]:
    """Build a domain module's by-id getter from its table spec."""

    def get_record(store: Store, record_id: int) -> RecordT:
        return store.record(table, entity, record_type, record_id)

    return get_record


def make_code_getter(
    table: str, entity: str, record_type: type[RecordT]
) -> Callable[[Store, str], RecordT]:
    """Build a domain module's by-code getter from its table spec."""

    def get_record_by_code(store: Store, code: str) -> RecordT:
        return store.record_by_code(table, entity, record_type, code)

    return get_record_by_code


def make_child_lister(
    table: str,
    record_type: type[RecordT],
    parent_table: str,
    parent_entity: str,
    parent_field: str,
    order_by: str,
) -> Callable[[Store, int], list[RecordT]]:
    """Build a child-collection listing (items, plots, payments...).

    The parent must exist -- listing children of a missing parent is
    a not-found answer, not an empty list -- and children come back
    in their natural order, bounded by the pagination ceiling.
    """

    def list_children(store: Store, parent_id: int) -> list[RecordT]:
        store.require_row(parent_entity, parent_table, parent_id)
        return store.list_records(
            table, record_type, {parent_field: parent_id}, order_by, limit=10000, offset=0
        )

    return list_children


_P = ParamSpec("_P")
_R = TypeVar("_R")


def transactional(func: Callable[_P, _R]) -> Callable[_P, _R]:
    """Run a domain operation inside the store transaction.

    The first argument is the store. Validation inside the boundary
    is safe: a refusal rolls back, and nested operations join the
    outer transaction instead of committing early.
    """

    @functools.wraps(func)
    def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        store = cast("Store", args[0])
        with store.transaction():
            return func(*args, **kwargs)

    return wrapper


@overload
def make_transition(
    table: str,
    transitions: dict[str, tuple[str, ...]],
    label: str,
    entity: str,
    getter: Callable[[Store, int], RecordT],
    *,
    action: str | None = None,
    detail_style: str = "given",
) -> Callable[..., RecordT]: ...


@overload
def make_transition(
    table: str,
    transitions: dict[str, tuple[str, ...]],
    label: str,
    entity: str,
    getter: None = None,
    *,
    action: str | None = None,
    detail_style: str = "given",
) -> Callable[..., None]: ...


def make_transition(
    table: str,
    transitions: dict[str, tuple[str, ...]],
    label: str,
    entity: str,
    getter: Callable[[Store, int], RecordT] | None = None,
    *,
    action: str | None = None,
    detail_style: str = "given",
) -> Callable[..., RecordT | None]:
    """Build one entity's lifecycle mover from its transition table.

    Every domain restated the same wrapper around
    ``store.transition_record``: table, vocabulary, label, entity,
    audit action, re-read. Declaring those once per entity keeps
    the audit strings identical while the wrapper disappears.
    ``action`` is a template (``"crossing.{target}"``); omit it
    where callers name each action explicitly. ``detail_style``
    is ``given`` (detail as passed, arrow default in the store),
    or ``arrow_suffix`` (``old -> new: detail``). The mover
    accepts a record or, with a getter, its id, and returns the
    re-read record -- or None where no getter is given.
    """

    def move(
        store: Store,
        record: RecordT | int,
        target: str,
        detail: str = "",
        extra: dict[str, object] | None = None,
        *,
        action: str | None = None,
        **extra_fields: object,
    ) -> RecordT | None:
        row = cast(
            "RecordT", getter(store, record) if isinstance(record, int) and getter else record
        )
        resolved_action = action or (action_template or "").format(target=target)
        if detail_style == "arrow_suffix":
            resolved_detail = f"{cast('Any', row).status} -> {target}" + (
                f": {detail}" if detail else ""
            )
        else:
            resolved_detail = detail
        merged = {**(extra or {}), **extra_fields}
        store.transition_record(
            table,
            row,
            target,
            transitions,
            label=label,
            action=resolved_action,
            entity=entity,
            detail=resolved_detail,
            extra=merged or None,
        )
        return getter(store, cast("Any", row).id) if getter else None

    action_template = action
    return move
