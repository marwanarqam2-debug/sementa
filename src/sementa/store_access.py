"""Store access control: actor roles, strict mode, segregation.

Split from store at the permission seam: Store owns the database
and transactions; this mixin owns who may do what -- suspended
and viewer refusals, privileged actions, and segregation of
duties -- reading operator and policy rows through the store.
"""

import sqlite3
from collections.abc import Sequence
from typing import Any

from sementa import declarations
from sementa.errors import PermissionDeniedError


class AccessMixin:
    """Permission gates mixed into Store; attributes set by Store."""

    actor: str
    _strict_requested: bool
    _migrating: bool

    def fetch_one(
        self, sql: str, parameters: Sequence[Any] = ()
    ) -> sqlite3.Row | None:  # pragma: no cover - provided by Store
        raise NotImplementedError

    @property
    def strict_actor(self) -> bool:
        """Stored policy, or this process asked for strictness."""
        if self._strict_requested:
            return True
        if self._migrating:
            return False
        row = self.fetch_one("SELECT strict_actor FROM access_policy WHERE id = 1")
        return bool(row["strict_actor"]) if row is not None else False

    def current_operator(self) -> sqlite3.Row | None:
        """The enrolled operator whose code is the actor, if any."""
        if self._migrating:
            return None
        return self.fetch_one("SELECT * FROM operators WHERE code = ?", (self.actor,))

    def require_known_actor(self) -> None:
        """Read gate: suspended always refused, unknown in strict mode."""
        row = self.current_operator()
        if row is not None and row["status"] != "active":
            raise PermissionDeniedError(f"operator {self.actor} is suspended")
        if row is None and self.strict_actor:
            raise PermissionDeniedError(
                f"unknown operator {self.actor!r}: strict-actor mode requires"
                " an enrolled operator code as --actor"
            )

    def require_mutation(self, action: str = "mutate") -> None:
        """Write gate, checked inside every outermost transaction.

        A known viewer's or suspended operator's role binds even
        before strict mode; an unknown actor keeps local-owner
        rights until an admin enables strict mode.
        """
        if self._migrating:
            return
        row = self.current_operator()
        if row is not None and row["status"] != "active":
            raise PermissionDeniedError(f"operator {self.actor} is suspended")
        if row is not None and row["role"] == "viewer":
            raise PermissionDeniedError(f"operator {self.actor} is a viewer and cannot {action}")
        if row is None and self.strict_actor:
            raise PermissionDeniedError(
                f"unknown operator {self.actor!r}: strict-actor mode requires"
                " an enrolled operator code as --actor"
            )

    def require_privileged(self, action: str) -> None:
        """Privileged decisions need a curator or admin."""
        self.require_mutation(action)
        row = self.current_operator()
        if row is not None and row["role"] not in declarations.OPERATOR_PRIVILEGED_ROLES:
            raise PermissionDeniedError(
                f"operator {self.actor} ({row['role']}) may not {action};"
                " privileged actions require a curator or admin"
            )

    def require_segregated(self, action: str, entity_id: int, creation_action: str) -> None:
        """Segregation of duties, strict mode only, failing closed.

        The creator/opener is the actor on the creation audit row,
        read inside the caller's transaction so the check and the
        decision commit or roll back together.
        """
        if not self.strict_actor:
            return
        row = self.fetch_one(
            "SELECT actor FROM audit_log WHERE action = ? AND entity_id = ?" " ORDER BY id LIMIT 1",
            (creation_action, entity_id),
        )
        if row is None:
            raise PermissionDeniedError(
                f"cannot verify segregation of duties for {action}:"
                f" no {creation_action} audit entry for id {entity_id}"
            )
        if str(row["actor"]) == self.actor:
            raise PermissionDeniedError(
                f"segregation of duties: {self.actor} created this record"
                f" and cannot also {action} it"
            )
