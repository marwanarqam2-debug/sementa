"""Operators, roles, and segregation of duties.

An operator is a named actor the collection recognises: ``--actor``
must equal the operator's code exactly. Roles are ``viewer`` (read
only), ``technician`` (day-to-day mutation), ``curator`` (mutation
plus privileged decisions: approving distribution, clearing or
condemning quarantine, discarding lots, voiding invoices), and
``admin`` (curator plus operator administration).

Enforcement lives in :class:`sementa.store.Store`, the one choke
point every mutation passes through; this module owns the operator
registry and the strict-actor policy switch. Strict mode is off by
default, so a single-operator collection keeps working exactly as
before (the local owner, actor ``local``). Once an admin enables it,
the policy is stored in the database and applies to every later
invocation: unknown or suspended actors cannot read through the CLI
or mutate at all, and privileged decisions additionally require a
second pair of eyes (approver is not the request creator, clearer
is not the case opener; the creator is read from the audit trail).

None of this is authentication. Anyone who can write the database
file can claim any operator code; see SECURITY.md. Roles stop
honest mistakes and casual misuse inside the CLI, and make the
audit trail mean something when an OS account or service layer
supplies the actor.
"""

from __future__ import annotations

import dataclasses

from sementa import declarations, validation
from sementa.errors import ConflictError, PermissionDeniedError, RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister, utc_now

CHECK_ACTIONS = ("read", "mutate", "privileged", "admin")


@dataclasses.dataclass(frozen=True)
class Operator(TimestampedRecord):
    code: str
    name: str
    role: str
    status: str


def _operator_count(store: Store) -> int:
    row = store.fetch_one("SELECT COUNT(*) AS n FROM operators")
    return int(row["n"]) if row is not None else 0


def _require_operator_admin(store: Store) -> None:
    """Operator administration: bootstrap once, then admins only.

    The very first operator may be created by the local owner (there
    is nobody to authorise it yet); after that, only an active admin
    may add or suspend operators, even before strict mode is on.
    Without this, a technician could simply enrol themselves as an
    admin, and the registry would be decoration.
    """
    if _operator_count(store) == 0:
        return
    row = store.current_operator()
    if row is not None and row["role"] == "admin" and row["status"] == "active":
        return
    raise PermissionDeniedError(
        f"actor {store.actor!r} may not administer operators; an active admin is required"
    )


def create_operator(store: Store, *, code: str, name: str, role: str) -> Operator:
    values = {
        "name": validation.require_text("name", name, max_length=160),
        "role": validation.require_choice("role", role, declarations.OPERATOR_ROLES),
        "status": "active",
    }
    with store.transaction():
        _require_operator_admin(store)
        if _operator_count(store) == 0 and values["role"] != "admin":
            # A registry whose first member cannot administer it is
            # a lockout with extra steps; refuse it at the door.
            raise RuleRefusedError("the first operator must be an admin")
        operator_id = store.create_coded_record(
            "operators", code, values, "operator", "operator.create"
        )
    return get_operator(store, operator_id)


get_operator = make_getter("operators", "operator", Operator)


get_operator_by_code = make_code_getter("operators", "operator", Operator)


list_operators = make_lister(
    "operators",
    Operator,
    "code, id",
    {"role": declarations.OPERATOR_ROLES, "status": declarations.OPERATOR_STATUSES},
)


def set_operator_status(
    store: Store, operator_id: int, status: str, *, reason: str = ""
) -> Operator:
    """Suspend or reactivate an operator; suspension needs a reason."""
    target = validation.require_choice("status", status, declarations.OPERATOR_STATUSES)
    note = (
        validation.require_reason(reason)
        if target == "suspended"
        else validation.optional_text("reason", reason, max_length=300)
    )
    with store.transaction():
        _require_operator_admin(store)
        operator = get_operator(store, operator_id)
        if operator.status == target:
            raise ConflictError(f"operator {operator.code} is already {target}")
        if target == "suspended" and operator.code == store.actor:
            # Also the last-admin guard: the suspender is an active
            # admin distinct from the target, so at least one active
            # admin (the suspender) always remains.
            raise RuleRefusedError("an admin cannot suspend themselves")
        detail = f"{operator.status} -> {target}"
        if note:
            detail = f"{detail}: {note}"
        store.audited_update(
            "operators", "status", target, operator_id, "operator.status", "operator", detail
        )
    return get_operator(store, operator_id)


def access_policy(store: Store) -> dict[str, object]:
    row = store.fetch_one("SELECT * FROM access_policy WHERE id = 1")
    if row is None:  # pragma: no cover - migration seeds the singleton
        return {"strict_actor": store.strict_actor, "updated_by": "", "updated_at": None}
    return {
        "strict_actor": bool(row["strict_actor"]),
        "updated_by": str(row["updated_by"]),
        "updated_at": row["updated_at"],
    }


def set_strict_actor(store: Store, enabled: bool) -> dict[str, object]:
    """Turn strict-actor mode on or off; active admins only.

    Enabling requires the actor to already be an active admin, so
    nobody can lock the collection (including themselves) out by
    flipping the switch as an unknown actor. The switch is stored,
    not a per-invocation flag, so omitting a CLI flag cannot bypass
    it; ``Store(strict_actor=True)`` can only add strictness for one
    process, never remove the stored policy.
    """
    with store.transaction():
        _require_operator_admin(store)
        if _operator_count(store) == 0:
            raise RuleRefusedError("enrol an admin operator before enabling strict mode")
        current = bool(access_policy(store)["strict_actor"])
        if current == enabled:
            raise ConflictError(f"strict-actor mode is already {'on' if enabled else 'off'}")
        store.execute(
            "UPDATE access_policy SET strict_actor = ?, updated_by = ?,"
            " updated_at = ? WHERE id = 1",
            (1 if enabled else 0, store.actor, utc_now()),
        )
        store.audit(
            "access.strict_enable" if enabled else "access.strict_disable",
            "access_policy",
            1,
            f"strict_actor {'off -> on' if enabled else 'on -> off'}",
        )
    return access_policy(store)


def require_known_actor(store: Store) -> None:
    """CLI read gate; the store owns the rule, this is the import point."""
    store.require_known_actor()


def _allowed(store: Store, action: str) -> tuple[bool, str]:
    try:
        if action == "read":
            store.require_known_actor()
        elif action == "mutate":
            store.require_mutation("mutate")
        elif action == "privileged":
            store.require_privileged("privileged action")
        else:
            _require_operator_admin(store)
    except PermissionDeniedError as exc:
        return False, exc.message
    return True, ""


def whoami(store: Store) -> dict[str, object]:
    """Who the store thinks the actor is, and what they may do.

    Never raises for an unknown actor: explaining that the actor is
    unknown is the point of the command, especially in strict mode.
    """
    row = store.current_operator()
    return {
        "actor": store.actor,
        "known": row is not None,
        "operator": (
            {"code": row["code"], "name": row["name"], "role": row["role"], "status": row["status"]}
            if row is not None
            else None
        ),
        "strict_actor": store.strict_actor,
        "can_read": _allowed(store, "read")[0],
        "can_mutate": _allowed(store, "mutate")[0],
        "can_privileged": _allowed(store, "privileged")[0],
        "can_administer_operators": _allowed(store, "admin")[0],
    }


def check_permission(store: Store, action: str) -> dict[str, object]:
    """Answer one permission question without attempting the action."""
    checked = validation.require_choice("action", action, CHECK_ACTIONS)
    allowed, reason = _allowed(store, checked)
    row = store.current_operator()
    return {
        "actor": store.actor,
        "action": checked,
        "allowed": allowed,
        "reason": reason,
        "role": str(row["role"]) if row is not None else None,
        "status": str(row["status"]) if row is not None else None,
        "strict_actor": store.strict_actor,
    }


def operator_summary(store: Store) -> dict[str, object]:
    """Registry health: coverage by role, suspensions, strict mode.

    A collection that enrolled operators but never enabled strict
    mode still lets unknown local actors mutate; the summary says
    so plainly instead of implying the registry alone protects it.
    ``never_acted`` names enrolled operators with no audit entry,
    usually a sign enrolment ran ahead of rollout.
    """
    operators = list_operators(store, limit=10_000)
    by_role: dict[str, int] = {}
    for operator in operators:
        by_role[operator.role] = by_role.get(operator.role, 0) + 1
    acted = {str(row["actor"]) for row in store.fetch_all("SELECT DISTINCT actor FROM audit_log")}
    suspended = [operator.code for operator in operators if operator.status != "active"]
    return {
        "operators": len(operators),
        "by_role": by_role,
        "active_admins": sum(
            1 for operator in operators if operator.role == "admin" and operator.status == "active"
        ),
        "suspended": suspended,
        "strict_actor": store.strict_actor,
        "unknown_actors_can_mutate": not store.strict_actor,
        "never_acted": [operator.code for operator in operators if operator.code not in acted],
    }
