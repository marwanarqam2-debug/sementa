"""Collecting missions: field expeditions that bring accessions in.

A mission moves planned -> active -> completed, or is cancelled from
planned/active. Terminal states accept no further transitions, and a
mission cannot complete before it starts: the state machine and the
date window are both enforced here, not left to callers.
"""

from __future__ import annotations

import dataclasses
import datetime
import sqlite3

from sementa import declarations
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_country,
    optional_text,
    parse_date,
    require_choice,
    require_code,
    require_text,
)


@dataclasses.dataclass(frozen=True)
class Mission:
    id: int
    code: str
    title: str
    lead_collector: str
    region: str
    country: str
    start_date: datetime.date
    end_date: datetime.date
    permit_reference: str
    status: str
    created_at: str

    @property
    def duration_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["start_date"] = self.start_date.isoformat()
        data["end_date"] = self.end_date.isoformat()
        data["duration_days"] = self.duration_days
        return data


def _from_row(row: sqlite3.Row) -> Mission:
    return Mission(
        id=int(row["id"]),
        code=str(row["code"]),
        title=str(row["title"]),
        lead_collector=str(row["lead_collector"]),
        region=str(row["region"]),
        country=str(row["country"]),
        start_date=datetime.date.fromisoformat(str(row["start_date"])),
        end_date=datetime.date.fromisoformat(str(row["end_date"])),
        permit_reference=str(row["permit_reference"]),
        status=str(row["status"]),
        created_at=str(row["created_at"]),
    )


def create_mission(
    store: Store,
    *,
    code: str,
    title: str,
    lead_collector: str,
    start_date: str,
    end_date: str,
    region: str = "",
    country: str = "",
    permit_reference: str = "",
) -> Mission:
    start = parse_date("start_date", start_date)
    end = parse_date("end_date", end_date)
    if end < start:
        raise ValidationError(f"end_date {end} is before start_date {start}")
    values = {
        "code": require_code("code", code),
        "title": require_text("title", title, max_length=200),
        "lead_collector": require_text("lead_collector", lead_collector, max_length=120),
        "region": optional_text("region", region, max_length=160),
        "country": optional_country("country", country),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "permit_reference": optional_text("permit_reference", permit_reference, max_length=120),
        "status": "planned",
        "created_at": utc_now(),
    }
    with store.transaction():
        duplicate = store.fetch_one("SELECT id FROM missions WHERE code = ?", (values["code"],))
        if duplicate is not None:
            raise ConflictError(f"mission code already exists: {values['code']}")
        mission_id = store.insert("missions", values)
        store.audit("mission.create", "mission", mission_id, f"code={values['code']}")
    return get_mission(store, mission_id)


def get_mission(store: Store, mission_id: int) -> Mission:
    return _from_row(store.require_row("mission", "missions", mission_id))


def get_mission_by_code(store: Store, code: str) -> Mission:
    row = store.fetch_one("SELECT * FROM missions WHERE code = ?", (require_code("code", code),))
    if row is None:
        raise NotFoundError("mission", code)
    return _from_row(row)


def list_missions(
    store: Store, *, status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Mission]:
    wanted = (
        require_choice("status", status, declarations.MISSION_STATUSES)
        if status is not None
        else None
    )
    rows = store.fetch_all(
        "SELECT * FROM missions WHERE (? IS NULL OR status = ?)"
        " ORDER BY start_date, code, id LIMIT ? OFFSET ?",
        (wanted, wanted, limit, offset),
    )
    return [_from_row(row) for row in rows]


def transition_mission(
    store: Store, mission_id: int, new_status: str, *, today: datetime.date | None = None
) -> Mission:
    """Move a mission through its state machine, refusing illegal jumps.

    ``today`` is injectable so date rules are testable without
    depending on the wall clock; production callers omit it.
    """
    target = require_choice("status", new_status, declarations.MISSION_STATUSES)
    effective_today = today if today is not None else datetime.date.today()
    with store.transaction():
        mission = get_mission(store, mission_id)
        allowed = declarations.MISSION_TRANSITIONS[mission.status]
        if target not in allowed:
            raise RuleRefusedError(
                f"mission {mission.code} cannot move from {mission.status} to {target}"
            )
        if target == "completed" and effective_today < mission.start_date:
            raise RuleRefusedError(
                f"mission {mission.code} cannot complete before its start date"
                f" {mission.start_date.isoformat()}"
            )
        if target == "active" and not mission.permit_reference:
            raise RuleRefusedError(
                f"mission {mission.code} has no permit reference and cannot start"
            )
        store.execute("UPDATE missions SET status = ? WHERE id = ?", (target, mission_id))
        store.audit("mission.transition", "mission", mission_id, f"{mission.status} -> {target}")
    return get_mission(store, mission_id)


def mission_accession_count(store: Store, mission_id: int) -> int:
    get_mission(store, mission_id)
    row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM accessions WHERE mission_id = ?", (mission_id,)
    )
    return int(row["n"]) if row is not None else 0
