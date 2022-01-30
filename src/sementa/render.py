"""Output rendering: format only, never derive.

Handlers pass plain dicts/lists built by the domain layer. JSON mode
emits them verbatim; text mode renders records as key/value lines
and lists as aligned tables with a header row.
"""

from __future__ import annotations

import json


def render_json(payload: object) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)


def _cell(value: object) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def render_record(record: dict[str, object]) -> str:
    width = max((len(key) for key in record), default=0)
    return "\n".join(f"{key:<{width}}  {_cell(value)}" for key, value in record.items())


def render_table(rows: list[dict[str, object]]) -> str:
    if not rows:
        return "(none)"
    columns = list(rows[0])
    widths = {
        column: max(len(column), *(len(_cell(row.get(column))) for row in rows))
        for column in columns
    }
    header = "  ".join(column.ljust(widths[column]) for column in columns)
    divider = "  ".join("-" * widths[column] for column in columns)
    body = [
        "  ".join(_cell(row.get(column)).ljust(widths[column]) for column in columns)
        for row in rows
    ]
    return "\n".join([header, divider, *body])


def render_payload(payload: object) -> str:
    """Text rendering for handler payloads: record, table, or summary."""
    if isinstance(payload, str):
        return payload
    if isinstance(payload, list):
        rows = [row for row in payload if isinstance(row, dict)]
        return render_table(rows)
    if isinstance(payload, dict):
        lines: list[str] = []
        scalars = {k: v for k, v in payload.items() if not isinstance(v, dict | list)}
        if scalars:
            lines.append(render_record(scalars))
        for key, value in payload.items():
            if isinstance(value, dict):
                lines.append(f"\n{key}:")
                lines.append(render_record(value) if value else "(none)")
            elif isinstance(value, list):
                lines.append(f"\n{key}:")
                lines.append(render_payload(value))
        return "\n".join(lines)
    return _cell(payload)
