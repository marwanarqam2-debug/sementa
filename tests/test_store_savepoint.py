"""Savepoint scopes: nesting, rehearsal rollback, name validation.

The importer wraps each row in a savepoint so one bad row never
sinks the file, and dry runs rehearse under ``rollback=True``.
These tests pin the scope semantics those callers rely on, using
donor rows with codes no sibling test plants.
"""

import pytest

from sementa.errors import ConflictError, StoreError
from sementa.store import Store


def _plant(store: Store, code: str, country: str) -> None:
    store.insert(
        "donors",
        {
            "code": code,
            "name": f"Expedition office {country}",
            "donor_type": "expedition",
            "country": country,
            "agreement_status": "pending",
            "created_at": "2026-03-14T09:26:53Z",
        },
    )


def _planted(store: Store) -> tuple[str, ...]:
    rows = store.query_dicts("SELECT code FROM donors ORDER BY code")
    return tuple(str(row["code"]) for row in rows)


def test_inner_failure_keeps_outer_writes_and_later_rows_land(store: Store) -> None:
    with store.transaction():
        _plant(store, "SP-731-OUTER", "ML")
        with pytest.raises(RuntimeError, match="row exploded"), store.savepoint("row_scope"):
            _plant(store, "SP-732-DOOMED", "NE")
            raise RuntimeError("row exploded")
        # Release-after-rollback: the outer transaction is still
        # writable, which is the whole importer contract.
        _plant(store, "SP-733-AFTER", "BF")
    assert _planted(store) == ("SP-731-OUTER", "SP-733-AFTER")


def test_nested_savepoints_unwind_one_level_at_a_time(store: Store) -> None:
    with store.transaction(), store.savepoint("level_one"):
        _plant(store, "SP-741-KEPT", "TD")
        with pytest.raises(ValueError, match="deep"), store.savepoint("level_two"):
            _plant(store, "SP-742-LOST", "MR")
            raise ValueError("deep")
        _plant(store, "SP-743-KEPT", "SN")
    assert _planted(store) == ("SP-741-KEPT", "SP-743-KEPT")


def test_same_name_nesting_shadows_the_outer_scope(store: Store) -> None:
    # SQLite resolves ROLLBACK TO / RELEASE against the most recent
    # savepoint of that name; sequential importer rows reuse
    # "import_row", so pin that shadowing stays level-local.
    with store.transaction():
        _plant(store, "SP-751-BASE", "GN")
        with pytest.raises(RuntimeError, match="middle"), store.savepoint("import_row"):
            _plant(store, "SP-752-MIDDLE", "CI")
            with pytest.raises(RuntimeError, match="inner"), store.savepoint("import_row"):
                _plant(store, "SP-753-INNER", "LR")
                raise RuntimeError("inner")
            assert _planted(store) == ("SP-751-BASE", "SP-752-MIDDLE")
            raise RuntimeError("middle")
    assert _planted(store) == ("SP-751-BASE",)


def test_rehearsal_rollback_discards_only_the_rehearsed_rows(store: Store) -> None:
    with store.transaction():
        _plant(store, "SP-761-BEFORE", "KE")
        with store.savepoint("dry_run_scope", rollback=True):
            _plant(store, "SP-762-REHEARSED", "TZ")
            assert "SP-762-REHEARSED" in _planted(store)
        _plant(store, "SP-763-AFTER", "UG")
    assert _planted(store) == ("SP-761-BEFORE", "SP-763-AFTER")


def test_rehearsal_failure_propagates_the_original_error(store: Store) -> None:
    # rollback=True plus an exception must not mask the failure
    # with a second rollback error, nor leave a transaction open.
    with store.transaction():
        _plant(store, "SP-771-ANCHOR", "ET")
        with (
            pytest.raises(KeyError, match="missing lot"),
            store.savepoint("rehearsal_scope", rollback=True),
        ):
            _plant(store, "SP-772-VANISHED", "ER")
            raise KeyError("missing lot")
    assert _planted(store) == ("SP-771-ANCHOR",)
    assert store.connection.in_transaction is False


@pytest.mark.parametrize(
    "bad_name",
    ["", "9lives", "row-7", "two words", "semi;colon", "dot.name", "call()", "a/b"],
)
def test_invalid_savepoint_names_are_refused_cleanly(store: Store, bad_name: str) -> None:
    with pytest.raises(StoreError, match="invalid savepoint name"), store.savepoint(bad_name):
        _plant(store, "SP-781-NEVER", "SO")
    assert store.connection.in_transaction is False
    assert _planted(store) == ()


def test_sql_keyword_names_work_as_plain_identifiers(store: Store) -> None:
    # "select"/"where" are Python identifiers but SQL keywords; the
    # name is quoted before interpolation, so they behave like any
    # other caller-chosen scope name instead of a syntax error.
    with store.transaction():
        with store.savepoint("select"):
            _plant(store, "SP-791-KEYWORD", "DJ")
        with store.savepoint("where", rollback=True):
            _plant(store, "SP-792-DISCARDED", "KM")
    assert _planted(store) == ("SP-791-KEYWORD",)


def test_outer_transaction_rollback_discards_released_savepoint_rows(store: Store) -> None:
    with pytest.raises(RuntimeError, match="whole file"), store.transaction():
        with store.savepoint("row_scope"):
            _plant(store, "SP-801-RELEASED", "MG")
        raise RuntimeError("whole file")
    assert _planted(store) == ()


def test_savepoint_outside_a_transaction_commits_on_release(store: Store) -> None:
    # No surrounding transaction(): RELEASE of the outermost
    # savepoint is the commit, and a failure leaves nothing open.
    with store.savepoint("solo_scope"):
        _plant(store, "SP-811-SOLO", "MZ")
    assert store.connection.in_transaction is False
    with pytest.raises(RuntimeError, match="solo"), store.savepoint("solo_retry"):
        _plant(store, "SP-812-GONE", "AO")
        raise RuntimeError("solo")
    assert _planted(store) == ("SP-811-SOLO",)
    assert store.connection.in_transaction is False


def test_integrity_conflict_inside_savepoint_lets_outer_continue(store: Store) -> None:
    with store.transaction():
        _plant(store, "SP-821-ORIGINAL", "ZM")
        with pytest.raises(ConflictError, match="UNIQUE"), store.savepoint("dup_row"):
            _plant(store, "SP-821-ORIGINAL", "ZW")
        _plant(store, "SP-822-NEXT", "BW")
    assert _planted(store) == ("SP-821-ORIGINAL", "SP-822-NEXT")


def test_keyboard_interrupt_rolls_back_to_the_savepoint(store: Store) -> None:
    with store.transaction():
        _plant(store, "SP-831-BEFORE", "NA")
        with pytest.raises(KeyboardInterrupt), store.savepoint("interrupt_scope"):
            _plant(store, "SP-832-INTERRUPTED", "SZ")
            raise KeyboardInterrupt
        _plant(store, "SP-833-RESUMED", "LS")
    assert _planted(store) == ("SP-831-BEFORE", "SP-833-RESUMED")


def test_sequential_reuse_of_one_name_after_release(store: Store) -> None:
    countries = ["GH", "NG", "CM", "GA"]
    with store.transaction():
        for index, country in enumerate(countries):
            with store.savepoint("import_row"):
                _plant(store, f"SP-84{index}-SEQ", country)
    assert _planted(store) == tuple(f"SP-84{index}-SEQ" for index in range(len(countries)))


def test_count_filter_clause_seam_is_checked(store: Store) -> None:
    assert store.count("accessions", "status = ?", ("active",)) == 0
    assert store.grouped_counts("accessions", "status", "status != 'gone'") == {}
    for clause in (
        "status = 'active'; DROP TABLE accessions",
        "status = 'active' -- comment",
        "id IN (SELECT id FROM seed_lots)",
        "status = 'a' UNION SELECT 1",
    ):
        with pytest.raises(StoreError, match="filter clause"):
            store.count("accessions", clause)
        with pytest.raises(StoreError, match="filter clause"):
            store.grouped_counts("accessions", "status", clause)


def test_count_query_states_whole_subquery_count(store: Store) -> None:
    assert (
        store.count_query(
            "SELECT COUNT(*) FROM accessions" " WHERE id IN (SELECT accession_id FROM seed_lots)"
        )
        == 0
    )
    for sql in (
        "DELETE FROM accessions",
        "SELECT COUNT(*) FROM accessions; DROP TABLE accessions",
        "SELECT COUNT(*) FROM accessions -- comment",
    ):
        with pytest.raises(StoreError, match="count query"):
            store.count_query(sql)
