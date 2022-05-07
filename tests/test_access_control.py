import json
import pathlib

import pytest

from conftest import TODAY, make_invoice, make_request, make_viability_test
from sementa import access_control
from sementa.cli import main
from sementa.distribution import transition_request
from sementa.errors import (
    ConflictError,
    ErrorCode,
    PermissionDeniedError,
    RuleRefusedError,
    ValidationError,
)
from sementa.invoices import void_invoice
from sementa.lots import discard_lot, get_lot
from sementa.parties import create_recipient
from sementa.quarantine import clear_case, condemn_case, open_case, record_inspection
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
    fields: dict[str, object] = {
        "code": "QC-1",
        "accession_id": seeded_ids["accession"],
        "reason": "pest",
        "inspector": "Ivy",
        "opened_date": "2026-05-01",
        "today": TODAY,
    }
    return open_case(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def seeded_request(store: Store, seeded_ids: dict[str, int]) -> int:
    make_viability_test(store, seeded_ids["lot"])
    recipient = create_recipient(
        store, code="RCP-1", name="University", recipient_type="institution", country="KE"
    )
    return recipient.id


def test_approver_must_not_be_request_creator(store: Store, seeded_ids: dict[str, int]) -> None:
    recipient_id = seeded_request(store, seeded_ids)
    enrol_strict(store)
    with as_actor(store, "CUR-1") as creator:
        request_id = make_request(creator, recipient_id, seeded_ids["lot"])
        transition_request(creator, request_id, "submitted")
        with pytest.raises(PermissionDeniedError, match="segregation of duties"):
            transition_request(creator, request_id, "approved")
    with as_actor(store, "TECH-1") as technician, pytest.raises(PermissionDeniedError):
        transition_request(technician, request_id, "approved")
    with as_actor(store, "CUR-2") as approver:
        assert transition_request(approver, request_id, "approved").status == "approved"
        invoice_id = make_invoice(approver, request_id)
    with as_actor(store, "TECH-1") as technician, pytest.raises(PermissionDeniedError):
        void_invoice(technician, invoice_id, reason="wrong total")
    with as_actor(store, "CUR-1") as curator:
        assert void_invoice(curator, invoice_id, reason="wrong total").status == "void"


def test_clearer_must_not_be_case_opener(store: Store, seeded_ids: dict[str, int]) -> None:
    enrol_strict(store)
    with as_actor(store, "CUR-1") as opener:
        case_id = open_pest_case(opener, seeded_ids)
    with as_actor(store, "TECH-1") as technician:
        record_inspection(
            technician,
            case_id,
            inspection_date="2026-05-10",
            inspector="Ivy",
            method="visual",
            result="negative",
            today=TODAY,
        )
        with pytest.raises(PermissionDeniedError, match="privileged"):
            clear_case(technician, case_id, cleared_date="2026-05-11", today=TODAY)
    with (
        as_actor(store, "CUR-1") as opener,
        pytest.raises(PermissionDeniedError, match="segregation of duties"),
    ):
        clear_case(opener, case_id, cleared_date="2026-05-11", today=TODAY)
    with as_actor(store, "CUR-2") as clearer:
        cleared = clear_case(clearer, case_id, cleared_date="2026-05-11", today=TODAY)
        assert cleared.status == "cleared"


def test_condemn_is_privileged(store: Store, seeded_ids: dict[str, int]) -> None:
    enrol_strict(store)
    with as_actor(store, "CUR-1") as opener:
        case_id = open_pest_case(opener, seeded_ids, reason="disease", lot_id=seeded_ids["lot"])
    with as_actor(store, "TECH-1") as technician, pytest.raises(PermissionDeniedError):
        condemn_case(technician, case_id, reason="confirmed", closed_date="2026-05-11", today=TODAY)
    with as_actor(store, "CUR-2") as curator:
        condemned = condemn_case(
            curator, case_id, reason="confirmed", closed_date="2026-05-11", today=TODAY
        )
        assert condemned.status == "condemned"
    assert get_lot(store, seeded_ids["lot"]).status == "discarded"


def test_segregation_fails_closed_without_creation_audit(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    recipient_id = seeded_request(store, seeded_ids)
    enrol_strict(store)
    with as_actor(store, "CUR-1") as creator:
        request_id = make_request(creator, recipient_id, seeded_ids["lot"])
        transition_request(creator, request_id, "submitted")
    store.execute(
        "DELETE FROM audit_log WHERE action = 'distribution.create' AND entity_id = ?",
        (request_id,),
    )
    store.connection.commit()
    with (
        as_actor(store, "CUR-2") as approver,
        pytest.raises(PermissionDeniedError, match="cannot verify segregation"),
    ):
        transition_request(approver, request_id, "approved")


def test_segregation_only_in_strict_mode(store: Store, seeded_ids: dict[str, int]) -> None:
    # Legacy single-operator flow: creator approves their own request
    # while strict mode is off, exactly as before this feature.
    recipient_id = seeded_request(store, seeded_ids)
    request_id = make_request(store, recipient_id, seeded_ids["lot"])
    transition_request(store, request_id, "submitted")
    assert transition_request(store, request_id, "approved").status == "approved"


# -- CLI ---------------------------------------------------------------------


def run_cli(
    db: str, capsys: pytest.CaptureFixture[str], actor: str, *args: str
) -> tuple[int, object, str]:
    capsys.readouterr()
    code = main(["--db", db, "--actor", actor, "--json", *args])
    captured = capsys.readouterr()
    payload = json.loads(captured.out) if captured.out.strip() else None
    return code, payload, captured.err


def test_operator_cli_and_strict_gate(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(tmp_path / "cli.db")
    code, payload, _ = run_cli(
        db,
        capsys,
        "local",
        "operator",
        "add",
        "--code",
        "ADMIN-1",
        "--name",
        "Ada Admin",
        "--role",
        "admin",
    )
    assert code == 0 and isinstance(payload, dict) and payload["role"] == "admin"
    code, _, _ = run_cli(
        db,
        capsys,
        "ADMIN-1",
        "operator",
        "add",
        "--code",
        "VIEW-1",
        "--name",
        "Vic Viewer",
        "--role",
        "viewer",
    )
    assert code == 0
    code, payload, _ = run_cli(db, capsys, "ADMIN-1", "operator", "enable-strict")
    assert code == 0 and isinstance(payload, dict) and payload["strict_actor"] is True

    # whoami/check stay reachable so a locked-out actor can diagnose.
    code, payload, _ = run_cli(db, capsys, "local", "operator", "whoami")
    assert code == 0 and isinstance(payload, dict) and payload["known"] is False
    code, payload, _ = run_cli(db, capsys, "local", "operator", "check", "--action", "read")
    assert code == 1 and isinstance(payload, dict) and payload["allowed"] is False
    # Every other command is gated for unknown actors in strict mode.
    code, _, err = run_cli(db, capsys, "local", "operator", "list")
    assert code == 1 and "permission_denied" in err
    # A known viewer may list but may not enrol operators.
    code, payload, _ = run_cli(db, capsys, "VIEW-1", "operator", "list")
    assert code == 0 and isinstance(payload, list) and len(payload) == 2
    code, _, err = run_cli(
        db,
        capsys,
        "VIEW-1",
        "operator",
        "add",
        "--code",
        "X-1",
        "--name",
        "X",
        "--role",
        "viewer",
    )
    assert code == 1 and "permission_denied" in err

    code, payload, _ = run_cli(db, capsys, "ADMIN-1", "operator", "show", "VIEW-1")
    assert code == 0 and isinstance(payload, dict) and payload["code"] == "VIEW-1"
    code, payload, _ = run_cli(
        db,
        capsys,
        "ADMIN-1",
        "operator",
        "status",
        "VIEW-1",
        "--status",
        "suspended",
        "--reason",
        "rotation",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "suspended"
    code, payload, _ = run_cli(db, capsys, "ADMIN-1", "operator", "disable-strict")
    assert code == 0 and isinstance(payload, dict) and payload["strict_actor"] is False


def test_migration_seeds_policy_and_checks(store: Store) -> None:
    assert access_control.access_policy(store)["strict_actor"] is False
    tables = {
        row[0] for row in store.fetch_all("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    assert {"operators", "access_policy"} <= tables
    with pytest.raises(ConflictError, match="integrity conflict"), store.transaction():
        store.insert(
            "operators",
            {"code": "BAD-1", "name": "Bad", "role": "superuser", "status": "active"},
        )


def test_operator_summary_reports_rollout_state(store: Store) -> None:
    empty = access_control.operator_summary(store)
    assert empty["operators"] == 0 and empty["unknown_actors_can_mutate"] is True
    enrol(store)
    summary = access_control.operator_summary(store)
    assert summary["operators"] == 5
    assert summary["by_role"] == {"admin": 1, "curator": 2, "technician": 1, "viewer": 1}
    assert summary["active_admins"] == 1
    assert summary["never_acted"] == ["CUR-1", "CUR-2", "TECH-1", "VIEW-1"]
    with as_actor(store, "ADMIN-1") as admin:
        access_control.set_operator_status(
            admin,
            access_control.get_operator_by_code(admin, "VIEW-1").id,
            "suspended",
            reason="left the institute",
        )
        access_control.set_strict_actor(admin, True)
    summary = access_control.operator_summary(store)
    assert summary["suspended"] == ["VIEW-1"]
    assert summary["strict_actor"] is True
    assert summary["unknown_actors_can_mutate"] is False
