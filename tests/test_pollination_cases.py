"""Pollination lifecycle cases."""

import datetime

import pytest

import test_pollination as _helpers
from sementa import pollination
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

make_active_assignment = _helpers.make_active_assignment
make_active_colony = _helpers.make_active_colony
make_assignment = _helpers.make_assignment
make_colony = _helpers.make_colony
make_installed = _helpers.make_installed


def test_overlapping_windows_refused_endpoints_included(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    colony_id = make_installed(store)
    accession_id = seeded_ids["accession"]
    make_assignment(store, colony_id, accession_id)  # 05-25 to 06-10
    with pytest.raises(RuleRefusedError, match="ASN-1"):
        make_assignment(
            store,
            colony_id,
            accession_id,
            code="ASN-2",
            flowering_start="2026-06-01",
            flowering_end="2026-06-20",
        )
    with pytest.raises(RuleRefusedError, match="already holds"):
        make_assignment(
            store,
            colony_id,
            accession_id,
            code="ASN-3",
            flowering_start="2026-06-10",  # touching endpoint still clashes
            flowering_end="2026-06-25",
        )
    following = make_assignment(
        store,
        colony_id,
        accession_id,
        code="ASN-4",
        flowering_start="2026-06-11",
        flowering_end="2026-06-25",
    )
    assert pollination.get_assignment(store, following).status == "planned"


def test_overlap_only_same_colony_and_open(store: Store, seeded_ids: dict[str, int]) -> None:
    first = make_active_colony(store)
    second = make_active_colony(store, code="COL-2", species="honey_bee")
    accession_id = seeded_ids["accession"]
    done = make_active_assignment(store, first, accession_id)
    # Same window, different colony: fine.
    make_assignment(store, second, accession_id, code="ASN-2")
    pollination.complete_assignment(store, done, visits_observed=40, seed_set_percent=72.0)
    # Completed window is history and blocks nothing.
    make_assignment(store, first, accession_id, code="ASN-3")
    cancelled = make_assignment(
        store,
        first,
        accession_id,
        code="ASN-4",
        flowering_start="2026-07-01",
        flowering_end="2026-07-15",
    )
    pollination.cancel_assignment(store, cancelled, reason="crop failed")
    make_assignment(
        store,
        first,
        accession_id,
        code="ASN-5",
        flowering_start="2026-07-01",
        flowering_end="2026-07-15",
    )


def test_activate_assignment_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    ordered = make_colony(store)
    planned = make_assignment(store, ordered, accession_id)
    with pytest.raises(RuleRefusedError, match="not installed or active"):
        pollination.activate_assignment(store, planned)
    pollination.install_colony(store, ordered, installed_date="2026-05-20")
    active = pollination.activate_assignment(store, planned)
    assert active.status == "active"  # installed colony suffices
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.activate_assignment(store, planned)


def test_activate_assignment_too_late_and_early_ok(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    colony_id = make_installed(store)
    accession_id = seeded_ids["accession"]
    early = make_assignment(
        store,
        colony_id,
        accession_id,
        flowering_start="2026-06-20",
        flowering_end="2026-07-05",
    )
    assert pollination.activate_assignment(store, early).status == "active"
    late_colony = make_installed(store, code="COL-2")
    late = make_assignment(
        store,
        late_colony,
        accession_id,
        code="ASN-2",
        flowering_start="2026-05-01",
        flowering_end="2026-05-20",
    )
    with pytest.raises(RuleRefusedError, match="too late"):
        pollination.activate_assignment(store, late)
    # On the final day itself activation still lands.
    on_day = pollination.activate_assignment(store, late, today=datetime.date(2026, 5, 20))
    assert on_day.status == "active"


def test_activate_assignment_colony_removed(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    planned = make_assignment(store, colony_id, seeded_ids["accession"])
    pollination.remove_colony(store, colony_id, reason="supplier recall")
    with pytest.raises(RuleRefusedError, match="not installed or active"):
        pollination.activate_assignment(store, planned)


def test_complete_requires_both_numbers(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store)
    assignment_id = make_active_assignment(store, colony_id, seeded_ids["accession"])
    with pytest.raises(ValidationError, match="visits_observed"):
        pollination.complete_assignment(
            store, assignment_id, visits_observed=None, seed_set_percent=50.0
        )
    with pytest.raises(ValidationError, match="seed_set_percent"):
        pollination.complete_assignment(
            store, assignment_id, visits_observed=10, seed_set_percent=None
        )
    with pytest.raises(ValidationError, match="visits_observed"):
        pollination.complete_assignment(
            store, assignment_id, visits_observed=-1, seed_set_percent=50.0
        )
    with pytest.raises(ValidationError, match="seed_set_percent"):
        pollination.complete_assignment(
            store, assignment_id, visits_observed=10, seed_set_percent=100.5
        )
    done = pollination.complete_assignment(
        store,
        assignment_id,
        visits_observed=0,
        seed_set_percent=0.0,
        notes="nothing visited; cage shaded all week",
    )
    assert done.status == "completed" and not done.open
    assert done.visits_observed == 0 and done.seed_set_percent == 0.0
    assert "nothing visited" in done.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.complete_assignment(
            store, assignment_id, visits_observed=1, seed_set_percent=1.0
        )


def test_complete_only_from_active(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    planned = make_assignment(store, colony_id, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="cannot move from planned to completed"):
        pollination.complete_assignment(store, planned, visits_observed=10, seed_set_percent=50.0)


def test_cancel_assignment_reason_kept(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    planned = make_assignment(store, colony_id, seeded_ids["accession"])
    with pytest.raises(ValidationError, match="reason"):
        pollination.cancel_assignment(store, planned, reason="")
    cancelled = pollination.cancel_assignment(store, planned, reason="accession failed to flower")
    assert cancelled.status == "cancelled"
    assert "cancelled: accession failed" in cancelled.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.cancel_assignment(store, planned, reason="again")


def test_listing_filters_and_helpers(store: Store, seeded_ids: dict[str, int]) -> None:
    first = make_active_colony(store)
    second = make_installed(store, code="COL-2", species="hoverfly", strength="weak")
    accession_id = seeded_ids["accession"]
    make_active_assignment(store, first, accession_id)
    make_assignment(
        store,
        first,
        accession_id,
        code="ASN-2",
        flowering_start="2026-06-20",
        flowering_end="2026-07-05",
    )
    make_assignment(store, second, accession_id, code="ASN-3", cage_code="CAGE-9")
    assert [c.code for c in pollination.list_colonies(store, species="hoverfly")] == ["COL-2"]
    assert len(pollination.list_colonies(store, strength="weak")) == 1
    assert len(pollination.list_assignments(store, cage_code="CAGE-9")) == 1
    assert len(pollination.colony_assignments(store, first)) == 2
    assert len(pollination.accession_assignments(store, accession_id)) == 3
    assert pollination.assignments_by_status(store, first) == {
        "planned": 1,
        "active": 1,
        "completed": 0,
        "cancelled": 0,
    }
    with pytest.raises(ValidationError, match="species"):
        pollination.list_colonies(store, species="wasp")
    with pytest.raises(NotFoundError):
        pollination.colony_assignments(store, 9999)


def test_blockers_shared_wording(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    make_assignment(store, colony_id, seeded_ids["accession"])
    blockers = pollination.assignment_blockers(
        store, colony_id, datetime.date(2026, 6, 1), datetime.date(2026, 6, 20)
    )
    assert len(blockers) == 1 and "ASN-1" in blockers[0]
    assert "CAGE-3" in blockers[0]
    assert (
        pollination.assignment_blockers(
            store, colony_id, datetime.date(2026, 7, 1), datetime.date(2026, 7, 15)
        )
        == []
    )


def test_records_render_derived(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store)
    assignment_id = make_active_assignment(store, colony_id, seeded_ids["accession"])
    colony_row = pollination.get_colony(store, colony_id).as_dict()
    assert colony_row["installed_date"] == "2026-05-20"
    assert colony_row["live"] is True and colony_row["service_days"] is None
    assignment_row = pollination.get_assignment(store, assignment_id).as_dict()
    assert assignment_row["open"] is True and assignment_row["flowering_days"] == 17
    assert assignment_row["seed_set_percent"] is None
