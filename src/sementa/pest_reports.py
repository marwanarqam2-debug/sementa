"""Pest reports: overdue readings, hotspots, risk, and the dashboard.

The core module records what traps caught and what chambers
underwent; these reports turn those rows into the questions a
store manager actually asks on a Monday. Which traps have gone
unread past their interval, so their silence means nothing?
Which lures die soon, taking a trap's evidence with them?
Where is the catch concentrating, and is it rising month over
month or was one bad week? Which chambers carry the most risk
right now, counting unread traps and dead lures alongside the
insects themselves, because an unmonitored chamber is not a
safe chamber -- it is an unexamined one.

Reading the numbers honestly:

- A blank check from a trap with an expired lure is not a clear
  reading. Overdue and lure queues exist so blanks can be
  trusted only where the device was alive and attended.
- Hotspots sum catches over a window, so a chamber with many
  traps out-catches a chamber with one. Mean catch per check
  rides beside the total to keep trap density from masquerading
  as infestation.
- Species tallies only count checks where somebody identified
  the catch. Unidentified insects are reported as their own
  line, never quietly assigned to the nearest named species.
- Escalation reads each active trap's latest check. A high
  catch followed by blanks drops off the list; a high catch
  nobody has followed up stays on it, however old, because the
  follow-up is the point.
- Risk ranking scores monitoring failure as well as insects.
  A chamber with no active traps scores for blindness, which
  puts installing traps on the same list as treating chambers.
- Treatments in progress are named, not hidden: seed cannot
  return to that airspace until clearance, and anyone planning
  movements needs the chamber named before they plan around it.
"""

import datetime
import typing

from sementa import declarations, pest, validation
from sementa.chambers import get_chamber, list_chambers
from sementa.store import Store


def _trap_rows(store: Store) -> list[dict[str, object]]:
    """Active traps joined to chamber and latest reading, one query."""
    return store.query_dicts(
        "SELECT trap.id AS trap_id, trap.code AS trap_code,"
        " trap.trap_type AS trap_type, trap.target_pest AS target_pest,"
        " trap.position_label AS position_label,"
        " trap.installed_date AS installed_date,"
        " trap.lure_expires_date AS lure_expires_date,"
        " chamber.code AS chamber_code, chamber.id AS chamber_id,"
        " latest.last_date AS last_checked_date,"
        " (SELECT chk.catch_count FROM trap_checks AS chk"
        "   WHERE chk.trap_id = trap.id"
        "   ORDER BY chk.checked_date DESC, chk.id DESC LIMIT 1)"
        "   AS latest_catch,"
        " (SELECT chk.species_identified FROM trap_checks AS chk"
        "   WHERE chk.trap_id = trap.id"
        "   ORDER BY chk.checked_date DESC, chk.id DESC LIMIT 1)"
        "   AS latest_species"
        " FROM pest_traps AS trap"
        " JOIN chambers AS chamber ON chamber.id = trap.chamber_id"
        " LEFT JOIN (SELECT trap_id, MAX(checked_date) AS last_date"
        " FROM trap_checks GROUP BY trap_id) AS latest ON latest.trap_id = trap.id"
        " WHERE trap.status = 'active'"
        " ORDER BY chamber.code, trap.code",
        (),
    )


def overdue_checks(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active traps unread past the interval, longest silence first.

    The clock starts at installation for a trap never read, so a
    device hung and forgotten surfaces on the same list as one
    whose checker stopped coming.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for row in _trap_rows(store):
        anchor = row["last_checked_date"] or row["installed_date"]
        due = datetime.date.fromisoformat(str(anchor)) + datetime.timedelta(
            days=declarations.PEST_CHECK_INTERVAL_DAYS
        )
        if as_of <= due:
            continue
        rows.append(
            {
                **row,
                "never_checked": row["last_checked_date"] is None,
                "due_date": due.isoformat(),
                "days_overdue": (as_of - due).days,
            }
        )
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["trap_code"])))
    return rows


def lure_expiry_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.PEST_LURE_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Active traps whose lure dies inside the warning window.

    Already-expired lures stay listed, flagged, because those
    traps are still being read and their blanks are still being
    believed by somebody.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=window)
    rows: list[dict[str, object]] = []
    for row in _trap_rows(store):
        expiry = row["lure_expires_date"]
        if expiry is None:
            continue
        expires = datetime.date.fromisoformat(str(expiry))
        if expires > horizon:
            continue
        rows.append(
            {
                **row,
                "days_to_expiry": (expires - as_of).days,
                "already_expired": expires < as_of,
            }
        )
    rows.sort(key=lambda row: (str(row["lure_expires_date"]), str(row["trap_code"])))
    return rows


def escalated_traps(store: Store) -> list[dict[str, object]]:
    """Active traps whose latest reading hit the escalation catch."""
    rows = [
        row
        for row in _trap_rows(store)
        if row["latest_catch"] is not None
        and int(str(row["latest_catch"])) >= declarations.PEST_ESCALATION_CATCH
    ]
    rows.sort(key=lambda row: (-int(str(row["latest_catch"])), str(row["trap_code"])))
    return rows


def catch_hotspots(
    store: Store, *, today: datetime.date | None = None, within_days: int = 90
) -> list[dict[str, object]]:
    """Catch concentration by chamber over a recent window.

    Totals answer "where are the insects"; mean per check keeps
    a well-trapped chamber from looking worse than a neglected
    one purely because more devices were listening.
    """
    window = validation.require_int("within_days", within_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    since = (as_of - datetime.timedelta(days=window)).isoformat()
    rows = store.query_dicts(
        "SELECT chamber.id AS chamber_id, chamber.code AS chamber_code,"
        " COUNT(DISTINCT trap.id) AS traps_checked, COUNT(*) AS checks,"
        " SUM(chk.catch_count) AS total_catch, MAX(chk.catch_count) AS worst_catch,"
        " SUM(chk.catch_count >= ?) AS escalated_checks,"
        " MAX(chk.checked_date) AS last_checked_date"
        " FROM trap_checks AS chk"
        " JOIN pest_traps AS trap ON trap.id = chk.trap_id"
        " JOIN chambers AS chamber ON chamber.id = trap.chamber_id"
        " WHERE chk.checked_date >= ? AND chk.checked_date <= ?"
        " GROUP BY chamber.id, chamber.code",
        (declarations.PEST_ESCALATION_CATCH, since, as_of.isoformat()),
    )
    for row in rows:
        row["window_days"] = window
        row["mean_catch_per_check"] = round(
            int(str(row["total_catch"])) / int(str(row["checks"])), 2
        )
    rows.sort(
        key=lambda row: (
            -float(str(row["mean_catch_per_check"])),
            -int(str(row["total_catch"])),
            str(row["chamber_code"]),
        )
    )
    return rows


def catch_trend(store: Store) -> list[dict[str, object]]:
    """Monthly catch across every trap: rising, falling, or flat."""
    rows = store.query_dicts(
        "SELECT substr(checked_date, 1, 7) AS month, COUNT(*) AS checks,"
        " SUM(catch_count) AS total_catch, MAX(catch_count) AS worst_catch,"
        " SUM(catch_count >= ?) AS escalated_checks,"
        " SUM(catch_count = 0) AS blank_checks"
        " FROM trap_checks GROUP BY month ORDER BY month",
        (declarations.PEST_ESCALATION_CATCH,),
    )
    for row in rows:
        row["mean_catch_per_check"] = round(
            int(str(row["total_catch"])) / int(str(row["checks"])), 2
        )
    return rows


def species_tally(store: Store) -> list[dict[str, object]]:
    """Identified species by attributed catch, unidentified kept apart.

    A check's whole catch is attributed to the species named on
    it; mixed catches identified to one species will overstate
    that species, which is why checks and chambers ride along
    as the denominators a reader can sanity-check against.
    """
    rows = store.query_dicts(
        "SELECT chk.species_identified AS species, COUNT(*) AS checks,"
        " SUM(chk.catch_count) AS attributed_catch,"
        " COUNT(DISTINCT trap.chamber_id) AS chambers,"
        " MAX(chk.checked_date) AS last_seen_date"
        " FROM trap_checks AS chk JOIN pest_traps AS trap ON trap.id = chk.trap_id"
        " WHERE chk.species_identified != ''"
        " GROUP BY chk.species_identified",
        (),
    )
    rows.sort(key=lambda row: (-int(str(row["attributed_catch"])), str(row["species"])))
    unnamed = store.query_dicts(
        "SELECT COUNT(*) AS checks, COALESCE(SUM(catch_count), 0) AS attributed_catch"
        " FROM trap_checks WHERE species_identified = '' AND catch_count > 0",
        (),
    )[0]
    if int(str(unnamed["checks"])):
        rows.append(
            {
                "species": "(unidentified)",
                "checks": unnamed["checks"],
                "attributed_catch": unnamed["attributed_catch"],
                "chambers": None,
                "last_seen_date": None,
            }
        )
    return rows


def treatment_history(
    store: Store, chamber_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One chamber's intervention record, clearance state included."""
    chamber = get_chamber(store, chamber_id)
    as_of = validation.resolve_today(today)
    treatments = pest.list_treatments(store, chamber_id=chamber_id, limit=10000)
    completed = [row for row in treatments if row.status == "completed"]
    last = max(completed, key=lambda row: row.completed_date or row.planned_date, default=None)
    running = pest.running_treatment(store, chamber_id)
    return {
        "chamber_id": chamber.id,
        "chamber_code": chamber.code,
        "chamber_status": chamber.status,
        "as_of": as_of.isoformat(),
        "treatments": [row.as_dict() for row in treatments],
        "by_status": {
            status: sum(1 for row in treatments if row.status == status)
            for status in declarations.PEST_TREATMENT_STATUSES
        },
        "running_treatment": running.code if running is not None else None,
        "last_completed": last.code if last is not None else None,
        "seed_may_return": running is None
        and (last is None or (last.clearance_date is not None and as_of >= last.clearance_date)),
        "clearance_pending_until": (
            last.clearance_date.isoformat()
            if last is not None and last.clearance_date is not None and as_of < last.clearance_date
            else None
        ),
    }


def chamber_risk_ranking(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live chamber scored on insects and on blindness alike.

    Points: an escalated latest reading outweighs everything,
    watch readings and overdue checks add up, dead lures and a
    chamber with no active trap at all score for the evidence
    nobody is collecting. The score orders work; the findings
    say what the work is.
    """
    as_of = validation.resolve_today(today)
    overdue = {int(str(row["trap_id"])) for row in overdue_checks(store, today=as_of)}
    dead_lures = {
        int(str(row["trap_id"]))
        for row in lure_expiry_queue(store, today=as_of)
        if row["already_expired"]
    }
    rows: list[dict[str, object]] = []
    for chamber in list_chambers(store, limit=10000):
        if chamber.status == "decommissioned":
            continue
        level = pest.chamber_infestation_level(store, chamber.id, today=as_of)
        traps = pest.list_traps(store, chamber_id=chamber.id, status="active", limit=10000)
        findings: list[str] = []
        score = 0
        worst = int(str(level["worst_latest_catch"]))
        if level["level"] == "escalated":
            score += 50
            findings.append(f"latest catch {worst} at or above escalation")
        elif level["level"] == "watch":
            score += 25
            findings.append(f"latest catch {worst} in the watch band")
        elif level["level"] == "low":
            score += 10
            findings.append(f"latest catch {worst}; insects present")
        if not traps:
            score += 20
            findings.append("no active trap; chamber is unexamined")
        elif level["level"] == "unmonitored":
            score += 15
            findings.append("traps installed but never read")
        stale = [trap.code for trap in traps if trap.id in overdue]
        if stale:
            score += 5 * len(stale)
            findings.append(f"overdue checks: {', '.join(stale)}")
        deaf = [trap.code for trap in traps if trap.id in dead_lures]
        if deaf:
            score += 5 * len(deaf)
            findings.append(f"expired lures: {', '.join(deaf)}")
        if level["running_treatment"]:
            findings.append(f"treatment {level['running_treatment']} in progress")
        rows.append(
            {
                "chamber_id": chamber.id,
                "chamber_code": chamber.code,
                "chamber_status": chamber.status,
                "level": level["level"],
                "risk_score": score,
                "active_traps": len(traps),
                "worst_latest_catch": worst,
                "running_treatment": level["running_treatment"],
                "findings": findings or ["monitored and reading clear"],
            }
        )
    rows.sort(key=lambda row: (-int(str(row["risk_score"])), str(row["chamber_code"])))
    return rows


def pest_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The store reading: unread traps, dead lures, chambers occupied."""
    as_of = validation.resolve_today(today)
    overdue = overdue_checks(store, today=as_of)
    lures = lure_expiry_queue(store, today=as_of)
    escalated = escalated_traps(store)
    occupied = [
        {
            "treatment_code": row.code,
            "chamber_code": get_chamber(store, row.chamber_id).code,
            "treatment_type": row.treatment_type,
            "target_pest": row.target_pest,
            "started_date": row.started_date.isoformat() if row.started_date else None,
            "operator": row.operator,
        }
        for row in pest.list_treatments(store, status="in_progress", limit=10000)
    ]
    late_plans = [
        row
        for row in pest.list_treatments(store, status="planned", limit=10000)
        if row.planned_date < as_of
    ]
    return validation.checked_dashboard(
        (len(escalated), "{n} trap(s) whose latest catch reached escalation"),
        (len(overdue), "{n} active trap(s) overdue for a check"),
        (
            sum(1 for row in lures if row["already_expired"]),
            "{n} trap(s) reading through an expired lure",
        ),
        (len(occupied), "{n} chamber(s) under treatment; seed stays out until clearance"),
        (len(late_plans), "{n} planned treatment(s) past their planned date unstarted"),
        as_of=as_of.isoformat(),
        traps_by_status=store.grouped_counts("pest_traps", "status"),
        treatments_by_status=store.grouped_counts("pest_treatments", "status"),
        escalated_traps=escalated,
        overdue_checks=overdue,
        lure_expiry_queue=lures,
        chambers_under_treatment=occupied,
        risk_head=chamber_risk_ranking(store, today=as_of)[:5],
    )


def coverage_by_chamber_type(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Monitoring density per chamber type: where watching is thin.

    A chamber counts as monitored only when an active trap in it
    has been read inside the check interval; a trap installed and
    forgotten is furniture, not surveillance. Grouping by chamber
    type shows whether blindness concentrates where seed sleeps
    longest (base vaults) or where it merely passes through
    (drying rooms), which decides where the next traps are bought
    and which storekeeper round gets lengthened first.
    """
    as_of = validation.resolve_today(today)
    horizon = as_of - datetime.timedelta(days=declarations.PEST_CHECK_INTERVAL_DAYS)
    fresh = {
        int(str(row["chamber_id"]))
        for row in _trap_rows(store)
        if row["last_checked_date"] is not None
        and str(row["last_checked_date"]) >= horizon.isoformat()
    }
    active = pest.list_traps(store, status="active", limit=10000)
    traps_per_chamber: dict[int, int] = {}
    for trap in active:
        traps_per_chamber[trap.chamber_id] = traps_per_chamber.get(trap.chamber_id, 0) + 1
    by_type: dict[str, dict[str, object]] = {}
    for chamber in list_chambers(store, limit=10000):
        if chamber.status == "decommissioned":
            continue
        bucket = by_type.setdefault(
            chamber.chamber_type,
            {
                "chamber_type": chamber.chamber_type,
                "chambers": 0,
                "monitored_chambers": 0,
                "active_traps": 0,
                "unmonitored_codes": [],
            },
        )
        bucket["chambers"] = int(str(bucket["chambers"])) + 1
        bucket["active_traps"] = int(str(bucket["active_traps"])) + traps_per_chamber.get(
            chamber.id, 0
        )
        if chamber.id in fresh:
            bucket["monitored_chambers"] = int(str(bucket["monitored_chambers"])) + 1
        else:
            typing.cast(list[str], bucket["unmonitored_codes"]).append(chamber.code)
    rows: list[dict[str, object]] = []
    for bucket in by_type.values():
        chambers = int(str(bucket["chambers"]))
        monitored = int(str(bucket["monitored_chambers"]))
        bucket["monitored_share_percent"] = (
            round(100.0 * monitored / chambers, 1) if chambers else 0.0
        )
        bucket["traps_per_chamber"] = (
            round(int(str(bucket["active_traps"])) / chambers, 2) if chambers else 0.0
        )
        rows.append(bucket)
    rows.sort(
        key=lambda row: (float(str(row["monitored_share_percent"])), str(row["chamber_type"]))
    )
    return rows


def trap_age_profile(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Active traps by installed age, with reading discipline.

    Trap hardware ages out: sticky cards dust over, light tubes
    dim, pitfall rims warp. Age bands show whether the estate is
    freshly equipped or coasting on devices installed years ago,
    and the never-read share per band separates new traps awaiting
    a first round from old traps nobody visits any more.
    """
    as_of = validation.resolve_today(today)
    rows = _trap_rows(store)
    bands: dict[str, dict[str, object]] = {
        name: {"traps": 0, "never_read": 0, "escalated_latest": 0}
        for name in ("under_90_days", "90_to_365_days", "one_to_three_years", "over_three_years")
    }
    for row in rows:
        installed = datetime.date.fromisoformat(str(row["installed_date"]))
        age = (as_of - installed).days
        if age < 90:
            band = bands["under_90_days"]
        elif age < 365:
            band = bands["90_to_365_days"]
        elif age < 1095:
            band = bands["one_to_three_years"]
        else:
            band = bands["over_three_years"]
        band["traps"] = int(str(band["traps"])) + 1
        if row["last_checked_date"] is None:
            band["never_read"] = int(str(band["never_read"])) + 1
        latest = row["latest_catch"]
        if latest is not None and int(str(latest)) >= declarations.PEST_ESCALATION_CATCH:
            band["escalated_latest"] = int(str(band["escalated_latest"])) + 1
    for band in bands.values():
        traps = int(str(band["traps"]))
        band["never_read_share_percent"] = (
            round(100.0 * int(str(band["never_read"])) / traps, 1) if traps else 0.0
        )
    return {"as_of": as_of.isoformat(), "active_traps": len(rows), "bands": bands}


__all__ = [
    "catch_hotspots",
    "catch_trend",
    "chamber_risk_ranking",
    "coverage_by_chamber_type",
    "escalated_traps",
    "lure_expiry_queue",
    "overdue_checks",
    "pest_dashboard",
    "species_tally",
    "trap_age_profile",
    "treatment_history",
]
