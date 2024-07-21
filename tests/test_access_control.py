import json

import pytest

from conftest import make_viability_test
from sementa import access_control
from sementa.cli import main
from sementa.errors import (
    ConflictError,
    ErrorCode,
    PermissionDeniedError,
    RuleRefusedError,
    ValidationError,
)
from sementa.lots import discard_lot, get_lot
from sementa.parties import create_recipient
from sementa.quarantine import open_case
from sementa.store import Store
from sementa.taxa import create_taxon


def as_actor(store: Store, actor: str, *, strict: bool = False) -> Store:
    """A second connection to the same database as another actor."""
    return Store(store.path, actor=actor, strict_actor=strict)


def enrol(store: Store) -> None:
    """Bootstrap ADMIN-1 as the local owner, then enrol the cast."""
    access_control.create_operator(store, code="ADMIN-1", name="Ada Admin", role="admin")
    with as_actor(store, "ADMIN-1") as admin:
        for code, role in (
            ("CUR-1", "curator"),
            ("CUR-2", "curator"),
            ("TECH-1", "technician"),
            ("VIEW-1", "viewer"),
        ):
            access_control.create_operator(admin, code=code, name=code.title(), role=role)


def enrol_strict(store: Store) -> None:
    enrol(store)
    with as_actor(store, "ADMIN-1") as admin:
        access_control.set_strict_actor(admin, True)


def make_taxon_as(store: Store, genus: str = "Hordeum") -> int:
    return create_taxon(
        store,
        genus=genus,
        species="vulgare",
        family="Poaceae",
        storage_behaviour="orthodox",
    ).id


# -- backward compatibility and bootstrap -----------------------------------


def test_local_owner_unchanged_without_operators(store: Store) -> None:
    assert store.strict_actor is False
    assert access_control.whoami(store)["known"] is False
    assert access_control.check_permission(store, "mutate")["allowed"] is True
    assert make_taxon_as(store) > 0


def test_first_operator_must_be_admin(store: Store) -> None:
    with pytest.raises(RuleRefusedError, match="first operator must be an admin"):
        access_control.create_operator(store, code="VIEW-1", name="Vic", role="viewer")
    assert access_control.list_operators(store) == []


def test_operator_validation_and_duplicate_code(store: Store) -> None:
    enrol(store)
    with as_actor(store, "ADMIN-1") as admin:
        with pytest.raises(ValidationError, match="role"):
            access_control.create_operator(admin, code="X-1", name="X", role="superuser")
        with pytest.raises(ValidationError, match="code"):
            access_control.create_operator(admin, code="lower", name="X", role="viewer")
        with pytest.raises(ConflictError, match="already exists"):
            access_control.create_operator(admin, code="CUR-1", name="Copy", role="viewer")
    operators = access_control.list_operators(store, role="curator")
    assert [operator.code for operator in operators] == ["CUR-1", "CUR-2"]


def test_only_admin_administers_operators(store: Store) -> None:
    enrol(store)
    # A technician cannot enrol themselves as admin, and neither can
    # an unknown local actor once the registry exists.
    for actor in ("TECH-1", "CUR-1", "local"):
        with as_actor(store, actor) as other, pytest.raises(PermissionDeniedError):
            access_control.create_operator(other, code="EVIL-1", name="Eve", role="admin")


# -- role enforcement --------------------------------------------------------


def test_viewer_cannot_mutate_but_can_read(store: Store) -> None:
    enrol(store)
    with as_actor(store, "VIEW-1") as viewer:
        assert access_control.check_permission(viewer, "read")["allowed"] is True
        assert access_control.check_permission(viewer, "mutate")["allowed"] is False
        with pytest.raises(PermissionDeniedError, match="viewer") as denied:
            make_taxon_as(viewer)
        assert denied.value.code is ErrorCode.PERMISSION_DENIED
        assert denied.value.exit_status == 1


def test_technician_mutates_but_not_privileged(store: Store, seeded_ids: dict[str, int]) -> None:
    enrol(store)
    with as_actor(store, "TECH-1") as technician:
        assert make_taxon_as(technician) > 0
        with pytest.raises(PermissionDeniedError, match="privileged"):
            discard_lot(technician, seeded_ids["lot"], reason="mould")
    assert get_lot(store, seeded_ids["lot"]).status == "available"
    with as_actor(store, "CUR-1") as curator:
        assert discard_lot(curator, seeded_ids["lot"], reason="mould").status == "discarded"


def test_suspended_operator_cannot_mutate_or_read(store: Store) -> None:
    enrol(store)
    with as_actor(store, "ADMIN-1") as admin:
        tech = access_control.get_operator_by_code(admin, "TECH-1")
        with pytest.raises(ValidationError, match="reason"):
            access_control.set_operator_status(admin, tech.id, "suspended")
        access_control.set_operator_status(admin, tech.id, "suspended", reason="left the institute")
        with pytest.raises(ConflictError, match="already suspended"):
            access_control.set_operator_status(admin, tech.id, "suspended", reason="again")
    with as_actor(store, "ADMIN-1") as admin:
        reactivated = access_control.set_operator_status(admin, tech.id, "active")
        assert reactivated.status == "active"
        access_control.set_operator_status(admin, tech.id, "suspended", reason="left the institute")
    with as_actor(store, "TECH-1") as technician:
        assert access_control.whoami(technician)["can_read"] is False
        with pytest.raises(PermissionDeniedError, match="suspended"):
            make_taxon_as(technician)


def test_admin_cannot_suspend_themselves(store: Store) -> None:
    enrol(store)
    with as_actor(store, "ADMIN-1") as admin:
        me = access_control.get_operator_by_code(admin, "ADMIN-1")
        with pytest.raises(RuleRefusedError, match="themselves"):
            access_control.set_operator_status(admin, me.id, "suspended", reason="oops")


# -- strict mode -------------------------------------------------------------


def test_strict_mode_requires_known_operator(store: Store) -> None:
    enrol_strict(store)
    # The stored policy applies even without the constructor flag,
    # and the flag cannot switch it back off for one process.
    for strict in (False, True):
        with as_actor(store, "local", strict=strict) as unknown:
            assert unknown.strict_actor is True
            assert access_control.whoami(unknown)["known"] is False
            with pytest.raises(PermissionDeniedError, match="unknown operator"):
                make_taxon_as(unknown)
            with pytest.raises(PermissionDeniedError, match="unknown operator"):
                unknown.require_known_actor()
    with as_actor(store, "VIEW-1") as viewer:
        viewer.require_known_actor()  # known viewers may still read


def test_strict_flag_forces_strictness_for_one_process(store: Store) -> None:
    enrol(store)
    with (
        as_actor(store, "local", strict=True) as unknown,
        pytest.raises(PermissionDeniedError, match="unknown operator"),
    ):
        make_taxon_as(unknown)
    with as_actor(store, "local") as local:  # policy itself still off
        assert make_taxon_as(local) > 0


def test_only_admin_toggles_strict_mode(store: Store) -> None:
    with pytest.raises(RuleRefusedError, match="enrol an admin"):
        access_control.set_strict_actor(store, True)
    enrol(store)
    with as_actor(store, "CUR-1") as curator, pytest.raises(PermissionDeniedError):
        access_control.set_strict_actor(curator, True)
    with as_actor(store, "ADMIN-1") as admin:
        assert access_control.set_strict_actor(admin, True)["strict_actor"] is True
        with pytest.raises(ConflictError, match="already on"):
            access_control.set_strict_actor(admin, True)
        assert access_control.set_strict_actor(admin, False)["strict_actor"] is False
    actions = [
        row["action"]
        for row in store.fetch_all(
            "SELECT action FROM audit_log WHERE entity = 'access_policy' ORDER BY id"
        )
    ]
    assert actions == ["access.strict_enable", "access.strict_disable"]


# -- segregation of duties ---------------------------------------------------


def open_pest_case(store: Store, seeded_ids: dict[str, int], **overrides: object) -> int:
    defaults = dict(
        code="QC-1",
        accession_id=seeded_ids["accession"],
        reason="pest",
        inspector="Ivy",
        opened_date="2026-05-01",
    )
    return open_case(store, **{**defaults, **overrides}).id  # type: ignore[arg-type]


def seeded_request(store: Store, seeded_ids: dict[str, int]) -> int:
    make_viability_test(store, seeded_ids["lot"])
    recipient = create_recipient(
        store, code="RCP-1", name="University", recipient_type="institution", country="KE"
    )
    return recipient.id


# -- CLI ---------------------------------------------------------------------


def run_cli(
    db: str, capsys: pytest.CaptureFixture[str], actor: str, *args: str
) -> tuple[int, object, str]:
    capsys.readouterr()
    code = main(["--db", db, "--actor", actor, "--json", *args])
    captured = capsys.readouterr()
    payload = json.loads(captured.out) if captured.out.strip() else None
    return code, payload, captured.err
