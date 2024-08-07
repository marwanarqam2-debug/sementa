"""Segregation of duties and the operator CLI surface.

Split from test_access_control so enrolment/policy rules and
segregation/CLI behaviour each fit in one file.
"""

import pathlib

import pytest

from conftest import make_invoice, make_request
from sementa import access_control
from sementa.distribution import transition_request
from sementa.errors import (
    ConflictError,
    PermissionDeniedError,
)
from sementa.invoices import void_invoice
from sementa.lots import get_lot
from sementa.quarantine import clear_case, condemn_case, record_inspection
from sementa.store import Store
from test_access_control import (
    as_actor,
    enrol,
    enrol_strict,
    open_pest_case,
    run_cli,
    seeded_request,
)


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
        )
        with pytest.raises(PermissionDeniedError, match="privileged"):
            clear_case(technician, case_id, cleared_date="2026-05-11")
    with (
        as_actor(store, "CUR-1") as opener,
        pytest.raises(PermissionDeniedError, match="segregation of duties"),
    ):
        clear_case(opener, case_id, cleared_date="2026-05-11")
    with as_actor(store, "CUR-2") as clearer:
        cleared = clear_case(clearer, case_id, cleared_date="2026-05-11")
        assert cleared.status == "cleared"


def test_condemn_is_privileged(store: Store, seeded_ids: dict[str, int]) -> None:
    enrol_strict(store)
    with as_actor(store, "CUR-1") as opener:
        case_id = open_pest_case(opener, seeded_ids, reason="disease", lot_id=seeded_ids["lot"])
    with as_actor(store, "TECH-1") as technician, pytest.raises(PermissionDeniedError):
        condemn_case(technician, case_id, reason="confirmed", closed_date="2026-05-11")
    with as_actor(store, "CUR-2") as curator:
        condemned = condemn_case(curator, case_id, reason="confirmed", closed_date="2026-05-11")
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
        db, capsys, "VIEW-1", "operator", "add", "--code", "X-1", "--name", "X", "--role", "viewer"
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
            "operators", {"code": "BAD-1", "name": "Bad", "role": "superuser", "status": "active"}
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
