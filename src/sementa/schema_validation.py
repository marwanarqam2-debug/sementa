"""Declarative schema validation for tabular import rows.

Domain functions validate one record at a time and raise on the
first problem, which is right for interactive commands. Bulk
imports need the opposite: every problem in a row reported at
once, with line numbers, so a curator fixing a spreadsheet sees
the whole list in one pass instead of one error per attempt.

A schema is data: field specs naming a type (text, integer,
number, date, boolean), whether the field is required, allowed
choices, a numeric range, a length ceiling, or a pattern. The
validator coerces values to the declared type and aggregates
``FieldError`` rows; it never touches the database, so the same
schema can dry-run a file before any row is written.
"""

import datetime
import re
import typing

FieldType = typing.Literal["text", "integer", "number", "date", "boolean"]


class FieldSpec(typing.NamedTuple):
    """One column of an import schema."""

    name: str
    kind: FieldType = "text"
    required: bool = False
    choices: tuple[str, ...] = ()
    minimum: float | None = None
    maximum: float | None = None
    max_length: int | None = None
    pattern: str = ""


class FieldError(typing.NamedTuple):
    """One validation problem, located by line and field."""

    line: int
    field: str
    message: str

    def as_dict(self) -> dict[str, object]:
        return {"line": self.line, "field": self.field, "message": self.message}

    def __str__(self) -> str:
        return f"line {self.line}: {self.field}: {self.message}"


class RowResult(typing.NamedTuple):
    """Coerced values for one row plus every problem found."""

    line: int
    values: dict[str, object]
    errors: tuple[FieldError, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


def _coerce(spec: FieldSpec, raw: str) -> tuple[object, str]:
    """Coerce one cell; returns (value, error message)."""
    text = raw.strip()
    if not text:
        if spec.required:
            return None, "is required but blank"
        return None, ""
    if spec.choices and text not in spec.choices:
        return None, f"must be one of {', '.join(spec.choices)}: {text!r}"
    if spec.max_length is not None and len(text) > spec.max_length:
        return None, f"is longer than {spec.max_length} characters"
    if spec.pattern and re.fullmatch(spec.pattern, text) is None:
        return None, f"does not match the expected shape: {text!r}"
    value: object
    if spec.kind == "integer":
        try:
            value = int(text)
        except ValueError:
            return None, f"must be a whole number: {text!r}"
    elif spec.kind == "number":
        try:
            value = float(text)
        except ValueError:
            return None, f"must be a number: {text!r}"
    elif spec.kind == "date":
        try:
            value = datetime.date.fromisoformat(text)
        except ValueError:
            return None, f"must be an ISO date (YYYY-MM-DD): {text!r}"
    elif spec.kind == "boolean":
        lowered = text.lower()
        if lowered in ("true", "yes", "1"):
            value = True
        elif lowered in ("false", "no", "0"):
            value = False
        else:
            return None, f"must be true or false: {text!r}"
    else:
        value = text
    if isinstance(value, int | float) and not isinstance(value, bool):
        if spec.minimum is not None and value < spec.minimum:
            return None, f"must be at least {spec.minimum:g}: {text!r}"
        if spec.maximum is not None and value > spec.maximum:
            return None, f"must be at most {spec.maximum:g}: {text!r}"
    return value, ""


def validate_row(
    schema: tuple[FieldSpec, ...], row: typing.Mapping[str, str | None], *, line: int
) -> RowResult:
    """Validate one row against the schema, collecting all errors."""
    values: dict[str, object] = {}
    errors: list[FieldError] = []
    known = {spec.name for spec in schema}
    for name in row:
        if name not in known:
            errors.append(FieldError(line, name, "is not a known column"))
    for spec in schema:
        value, message = _coerce(spec, row.get(spec.name) or "")
        if message:
            errors.append(FieldError(line, spec.name, message))
        else:
            values[spec.name] = value
    return RowResult(line=line, values=values, errors=tuple(errors))


def validate_rows(
    schema: tuple[FieldSpec, ...],
    rows: typing.Iterable[typing.Mapping[str, str | None]],
    *,
    first_line: int = 2,
) -> list[RowResult]:
    """Validate a whole file; line numbers match the spreadsheet."""
    return [validate_row(schema, row, line=first_line + offset) for offset, row in enumerate(rows)]


def error_summary(results: typing.Iterable[RowResult]) -> dict[str, object]:
    """Counts by field plus the flat error list, JSON-ready."""
    errors = [error for result in results for error in result.errors]
    by_field: dict[str, int] = {}
    for error in errors:
        by_field[error.field] = by_field.get(error.field, 0) + 1
    return {
        "errors": len(errors),
        "by_field": [
            {"field": field, "count": count}
            for field, count in sorted(by_field.items(), key=lambda item: (-item[1], item[0]))
        ],
        "details": [error.as_dict() for error in errors],
    }


# The accession CSV import schema: the same columns transfer
# accepts, with the ranges a passport record must satisfy before
# any database work happens (coordinates on Earth, ISO dates).
ACCESSION_IMPORT_SCHEMA: tuple[FieldSpec, ...] = (
    FieldSpec("number", required=True, max_length=64),
    FieldSpec("genus", required=True, max_length=128),
    FieldSpec("species", required=True, max_length=128),
    FieldSpec("acquisition_date", kind="date", required=True),
    FieldSpec("acquisition_source", max_length=64),
    FieldSpec("origin_country", max_length=128),
    FieldSpec("biological_status", max_length=64),
    FieldSpec("collecting_number", max_length=64),
    FieldSpec("latitude", kind="number", minimum=-90.0, maximum=90.0),
    FieldSpec("longitude", kind="number", minimum=-180.0, maximum=180.0),
)

__all__ = [
    "ACCESSION_IMPORT_SCHEMA",
    "FieldError",
    "FieldSpec",
    "FieldType",
    "RowResult",
    "error_summary",
    "validate_row",
    "validate_rows",
]
