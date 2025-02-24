"""Pollinator colonies and assignments: lifecycle, gates, overlap."""

import datetime

import pytest

from sementa import pollination
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_colony(store: Store, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="COL-1",
        species="bumble_bee",
        supplier="Hive & Co",
        strength="strong",
        location="CAGE-3",
        notes="ordered for brassica flush",
    )
    return pollination.order_colony(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_installed(store: Store, **kw: object) -> int:
    colony_id = make_colony(store, **kw)
    pollination.install_colony(store, colony_id, installed_date="2026-05-20")
    return colony_id


def make_active_colony(store: Store, **kw: object) -> int:
    colony_id = make_installed(store, **kw)
    pollination.activate_colony(store, colony_id)
    return colony_id


def make_assignment(store: Store, colony_id: int, accession_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="ASN-1",
        colony_id=colony_id,
        accession_id=accession_id,
        crop_name="Brassica oleracea",
        cage_code="CAGE-3",
        flowering_start="2026-05-25",
        flowering_end="2026-06-10",
    )
    return pollination.create_assignment(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_active_assignment(store: Store, colony_id: int, accession_id: int, **kw: object) -> int:
    # activate_on backdates activation into the flowering window,
    # for fixtures whose window has already ended by TODAY.
    activate_on = kw.pop("activate_on", None)
    assignment_id = make_assignment(store, colony_id, accession_id, **kw)
    pollination.activate_assignment(
        store,
        assignment_id,
        today=activate_on if isinstance(activate_on, datetime.date) else None,
    )
    return assignment_id


def test_order_install_activate(store: Store) -> None:
    colony_id = make_colony(store)
    ordered = pollination.get_colony_by_code(store, "COL-1")
    assert ordered.status == "ordered" and ordered.installed_date is None
    assert ordered.live and not ordered.terminal and ordered.service_days is None
    installed = pollination.install_colony(
        store, colony_id, installed_date="2026-05-20", location="CAGE-4"
    )
    assert installed.status == "installed" and installed.location == "CAGE-4"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.install_colony(store, colony_id)
    active = pollination.activate_colony(store, colony_id)
    assert active.status == "active" and active.strength_rank == 2
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.activate_colony(store, colony_id)


def test_order_validation_and_defaults(store: Store) -> None:
    with pytest.raises(ValidationError, match="species"):
        make_colony(store, species="wasp")
    with pytest.raises(ValidationError, match="strength"):
        make_colony(store, strength="mighty")
    with pytest.raises(ValidationError, match="supplier"):
        make_colony(store, supplier="  ")
    defaulted = pollination.order_colony(
        store, code="COL-DEF", species="hoverfly", supplier="Fly Farm"
    )
    assert defaulted.strength == "moderate" and defaulted.location == ""
    make_colony(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_colony(store)


def test_install_refuses_future_and_defaults_today(store: Store) -> None:
    colony_id = make_colony(store)
    with pytest.raises(ValidationError, match="in the future"):
        pollination.install_colony(store, colony_id, installed_date="2026-06-02")
    installed = pollination.install_colony(store, colony_id)
    assert installed.installed_date == TODAY


def test_activate_colony_only_from_installed(store: Store) -> None:
    colony_id = make_colony(store)
    with pytest.raises(RuleRefusedError, match="cannot move from ordered to active"):
        pollination.activate_colony(store, colony_id)
    pollination.install_colony(store, colony_id, installed_date="2026-05-20")
    pollination.remove_colony(store, colony_id, reason="wrong species delivered")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.activate_colony(store, colony_id)


def test_inspect_updates_strength_with_notes(store: Store) -> None:
    colony_id = make_installed(store)
    inspected = pollination.inspect_colony(
        store, colony_id, strength="weak", notes="few workers, queen not seen"
    )
    assert inspected.strength == "weak" and inspected.strength_rank == 0
    assert "inspection: few workers" in inspected.notes
    assert "ordered for brassica flush" in inspected.notes  # narrative kept
    pollination.activate_colony(store, colony_id)
    again = pollination.inspect_colony(store, colony_id, strength="moderate")
    assert again.strength == "moderate"
    with pytest.raises(ValidationError, match="strength"):
        pollination.inspect_colony(store, colony_id, strength="mighty")


def test_inspect_refuses_ordered_and_terminal(store: Store) -> None:
    ordered = make_colony(store)
    with pytest.raises(RuleRefusedError, match="only an installed or active"):
        pollination.inspect_colony(store, ordered, strength="weak")
    installed = make_installed(store, code="COL-2")
    pollination.mark_colony_dead(store, installed, dead_date="2026-05-28")
    with pytest.raises(RuleRefusedError, match="only an installed or active"):
        pollination.inspect_colony(store, installed, strength="strong")


def test_remove_requires_reason_and_date_order(store: Store) -> None:
    colony_id = make_active_colony(store)
    with pytest.raises(ValidationError, match="reason"):
        pollination.remove_colony(store, colony_id, reason=" ")
    with pytest.raises(ValidationError, match="predates"):
        pollination.remove_colony(store, colony_id, reason="resting", removed_date="2026-05-19")
    with pytest.raises(ValidationError, match="in the future"):
        pollination.remove_colony(store, colony_id, reason="resting", removed_date="2026-06-02")
    removed = pollination.remove_colony(
        store, colony_id, reason="flowering finished, colony resting"
    )
    assert removed.status == "removed" and removed.removed_date == TODAY
    assert removed.service_days == 12 and removed.terminal
    assert "removed: flowering finished" in removed.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pollination.remove_colony(store, colony_id, reason="again")


def test_remove_from_installed_but_not_ordered(store: Store) -> None:
    ordered = make_colony(store)
    with pytest.raises(RuleRefusedError, match="cannot move from ordered to removed"):
        pollination.remove_colony(store, ordered, reason="cancelled order")
    installed = make_installed(store, code="COL-2")
    removed = pollination.remove_colony(
        store, installed, reason="pulled before flowering", removed_date="2026-05-20"
    )
    assert removed.service_days == 0  # same-day removal is honest


def test_mark_dead_anchors_to_installation(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    with pytest.raises(ValidationError, match="predates"):
        pollination.mark_colony_dead(store, colony_id, dead_date="2026-05-01")
    dead = pollination.mark_colony_dead(
        store, colony_id, dead_date="2026-05-30", reason="heat in cage"
    )
    assert dead.status == "dead" and dead.removed_date == datetime.date(2026, 5, 30)
    assert "dead: heat in cage" in dead.notes and dead.terminal
    with pytest.raises(RuleRefusedError, match="removed and dead colonies"):
        make_assignment(store, colony_id, seeded_ids["accession"])


def test_assignment_planned_against_ordered_colony(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    colony_id = make_colony(store)  # still ordered: planning is allowed
    assignment_id = make_assignment(store, colony_id, seeded_ids["accession"])
    planned = pollination.get_assignment_by_code(store, "ASN-1")
    assert planned.id == assignment_id and planned.status == "planned"
    assert planned.open and planned.flowering_days == 17
    assert planned.flowering_on(datetime.date(2026, 6, 1))
    assert not planned.flowering_on(datetime.date(2026, 6, 11))
    assert planned.visits_observed is None and planned.seed_set_percent is None


def test_assignment_refuses_removed_colony(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    pollination.remove_colony(store, colony_id, reason="resting")
    with pytest.raises(RuleRefusedError, match="removed and dead colonies"):
        make_assignment(store, colony_id, seeded_ids["accession"])


def test_assignment_validation(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    accession_id = seeded_ids["accession"]
    with pytest.raises(ValidationError, match="must follow"):
        make_assignment(store, colony_id, accession_id, flowering_end="2026-05-25")
    with pytest.raises(ValidationError, match="must follow"):
        make_assignment(
            store,
            colony_id,
            accession_id,
            flowering_start="2026-06-10",
            flowering_end="2026-06-01",
        )
    with pytest.raises(ValidationError, match="crop_name"):
        make_assignment(store, colony_id, accession_id, crop_name=" ")
    with pytest.raises(ValidationError, match="cage_code"):
        make_assignment(store, colony_id, accession_id, cage_code="")
    with pytest.raises(NotFoundError):
        make_assignment(store, colony_id, 9999)
    with pytest.raises(NotFoundError):
        make_assignment(store, 9999, accession_id)
    make_assignment(store, colony_id, accession_id)
    with pytest.raises(ConflictError, match="already exists"):
        make_assignment(
            store,
            colony_id,
            accession_id,
            flowering_start="2026-07-01",
            flowering_end="2026-07-15",
        )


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
