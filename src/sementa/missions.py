"""Collecting missions: field expeditions that bring accessions in.

A mission moves planned -> active -> completed, or is cancelled from
planned/active. Terminal states accept no further transitions, and a
mission cannot complete before it starts: the state machine and the
date window are both enforced here, not left to callers.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister


@dataclasses.dataclass(frozen=True)
class Mission(TimestampedRecord):
    code: str
    title: str
    lead_collector: str
    region: str
    country: str
    start_date: datetime.date
    end_date: datetime.date
    permit_reference: str
    status: str

    @property
    def duration_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    def derived_fields(self) -> dict[str, object]:
        return {"duration_days": self.duration_days}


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
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    if end < start:
        raise ValidationError(f"end_date {end} is before start_date {start}")
    values = {
        "title": validation.require_text("title", title, max_length=200),
        "lead_collector": validation.require_text("lead_collector", lead_collector, max_length=120),
        "region": validation.optional_text("region", region, max_length=160),
        "country": validation.optional_country("country", country),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "permit_reference": validation.optional_text(
            "permit_reference", permit_reference, max_length=120
        ),
        "status": "planned",
    }
    with store.transaction():
        mission_id = store.create_coded_record(
            "missions", code, values, "mission", "mission.create"
        )
    return get_mission(store, mission_id)


get_mission = make_getter("missions", "mission", Mission)


get_mission_by_code = make_code_getter("missions", "mission", Mission)


list_missions = make_lister(
    "missions", Mission, "start_date, code, id", {"status": declarations.MISSION_STATUSES}
)


def valid_collecting_permit(
    store: Store, mission_id: int, day: datetime.date
) -> tuple[str, datetime.date] | None:
    """The collecting permit authorising a mission on ``day``, if any.

    Returns (code, expiry_date) of the longest-lived valid permit.
    The permits table is queried directly: permits.py imports
    get_mission from here, so importing it back would cycle. Shared
    by activation and readiness so the rule has one home.
    """
    row = store.fetch_one(
        "SELECT code, expiry_date FROM permits WHERE permit_type = 'collecting'"
        " AND mission_id = ? AND status = 'active'"
        " AND issued_date <= ? AND expiry_date >= ?"
        " ORDER BY expiry_date DESC, id LIMIT 1",
        (mission_id, day.isoformat(), day.isoformat()),
    )
    if row is None:
        return None
    return str(row["code"]), datetime.date.fromisoformat(str(row["expiry_date"]))


def transition_mission(
    store: Store, mission_id: int, new_status: str, *, today: datetime.date | None = None
) -> Mission:
    """Move a mission through its state machine, refusing illegal jumps.

    ``today`` is injectable so date rules are testable without
    depending on the wall clock; production callers omit it.
    """
    target = validation.require_choice("status", new_status, declarations.MISSION_STATUSES)
    effective_today = validation.resolve_today(today)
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
        if (
            target == "active"
            and not mission.permit_reference
            and valid_collecting_permit(store, mission_id, effective_today) is None
        ):
            raise RuleRefusedError(
                f"mission {mission.code} has no permit reference or valid"
                " collecting permit and cannot start"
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
