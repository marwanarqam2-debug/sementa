"""Typed errors with stable codes and a documented exit-status contract.

Exit statuses, applied by every CLI handler:
- 0: the command answered the question asked.
- 1: a negative or partial answer (not found, conflict, rule refusal,
  or a report that could only cover part of the data).
- 2: unusable input or environment (validation failure, unreadable
  database, malformed file). Nothing was written.
"""

from __future__ import annotations

import enum


class ErrorCode(enum.Enum):
    """Stable machine-readable codes; renaming one is a breaking change."""

    VALIDATION = "validation"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    RULE_REFUSED = "rule_refused"
    PERMISSION_DENIED = "permission_denied"
    STORE = "store"
    IMPORT_ROW = "import_row"


class SementaError(Exception):
    """Base error carrying a stable code and the CLI exit status."""

    exit_status = 2

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"error": self.code.value, "message": self.message}


class ValidationError(SementaError):
    """Input that can never be accepted as given; nothing was written."""

    exit_status = 2

    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.VALIDATION, message)


class NotFoundError(SementaError):
    """A referenced record does not exist: a negative answer, not a crash."""

    exit_status = 1

    def __init__(self, entity: str, key: object) -> None:
        super().__init__(ErrorCode.NOT_FOUND, f"{entity} not found: {key}")
        self.entity = entity
        self.key = key


class ConflictError(SementaError):
    """The request collides with existing state (duplicate, capacity, state)."""

    exit_status = 1

    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.CONFLICT, message)


class RuleRefusedError(SementaError):
    """A domain rule refuses the operation in the record's current state."""

    exit_status = 1

    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.RULE_REFUSED, message)


class PermissionDeniedError(SementaError):
    """The actor's role (or segregation of duties) refuses this."""

    exit_status = 1

    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.PERMISSION_DENIED, message)


class StoreError(SementaError):
    """The database environment is unusable; the write did not happen."""

    exit_status = 2

    def __init__(self, message: str) -> None:
        super().__init__(ErrorCode.STORE, message)
