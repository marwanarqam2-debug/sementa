"""Verification reports: coverage, overdue rounds, discrepancy load.

The core module records shelf evidence; these reports turn it into
the questions a curator actually asks each quarter. Which partner
sites have had their deposits genuinely looked at lately, and which
are coasting on a signature from years ago? Which rounds were
scheduled and then quietly forgotten? Where do discrepancies cluster
-- by site, by method, by condition -- and how long do cases sit
open before somebody owns them? Nothing here writes: a report that
could mutate the register it describes would not be safe to run
from cron against a copied database.

Reading the numbers honestly:

- Coverage counts deposits confirmed inside the interval, not rounds
  completed; a finished round that sampled three of ninety deposits
  is activity, not assurance.
- A confirmation recorded in a round later cancelled still counts,
  because the packet was seen even if the visit was cut short.
- Never-confirmed and stale are different problems: the first is a
  deposit nobody has checked since arrival, the second a checking
  rhythm that has slipped, and they need different conversations.
- Discrepancy rates by method compare unlike instruments; count
  rounds find shortfalls visual rounds cannot see, so a higher rate
  may mean a better method, not a worse partner.
- Mean days to close flatters teams that write cases off quickly;
  read it beside the written-off share, never alone.
Reports answer four questions in order. What did this round find,
item by item and case by case, while correction is still cheap.
What share of each site's live deposits has actually been
confirmed inside the interval, which is the assurance figure
management should quote. Which cases are ageing, because delay
converts findings into habits and critical cases into silent
losses. And what needs attention now, severity ranked, so a
quarterly review starts with the missing packet rather than the
tidy coverage percentage. Coverage denominators count only
deposits the partner could produce today; including returned or
lost seed would punish sites for history they no longer hold.
Never-confirmed and stale deposits are listed separately because
their searches differ: one may never have arrived properly, the
other was seen once and then forgotten. Cancelled rounds keep
their confirmations as evidence, since a cut-short visit still
saw shelves, but their pending items promise nothing.
Discrepancy rates include written-off cases because excluding them
would reward sites for losing packets thoroughly. Severity is
graded at observation and never re-graded by later argument, so
trend lines compare like with like across years. Site coverage
uses distinct deposits because confirming the same tidy packet in
every round while neighbours go unseen is activity masquerading
as assurance. Portfolio views rank sites by coverage and ageing
critical cases together, since either alone can hide the site
that needs the next visit most. Round summaries keep pending,
confirmed, and discrepant counts beside blockers so completion
decisions read from one page without opening item tables.
Attention ordering reflects recoverability. A critical case opened
yesterday can still be searched; one ageing past a month has
usually become a write-off conversation, and the report says so
by ranking age beside severity. Overdue rounds rank below open
critical cases because a late visit is process, while a missing
packet is cover already in doubt. Dashboard health is unforgiving
for the same reason: any critical attention item makes the ledger
unhealthy, because a green dashboard tolerating a missing packet
teaches everyone to ignore it.
"""

import datetime

from sementa import declarations, safety, validation
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa.store import Store


def _interval_cutoff(interval_years: int, today: datetime.date | None) -> datetime.date:
    """The oldest confirmation date that still counts as current."""
    years = validation.require_int("interval_years", interval_years, minimum=1, maximum=50)
    as_of = validation.resolve_today(today)
    try:
        return as_of.replace(year=as_of.year - years)
    except ValueError:  # 29 February has no anniversary in a common year
        return as_of.replace(year=as_of.year - years, day=28)


def round_summary(store: Store, round_id: int) -> dict[str, object]:
    """One round's evidence tally: verdicts, cases, seed arithmetic."""
    round_row = verify.get_round(store, round_id)
    items = verify.list_items(store, round_id)
    verdicts = {verdict: 0 for verdict in declarations.SAFETY_VERIFICATION_VERDICTS}
    for item in items:
        verdicts[item.verdict] += 1
    cases = [case for item in items if (case := cases.case_for_item(store, item.id)) is not None]
    observed = [item for item in items if item.observed_seeds is not None]
    return {
        **round_row.as_dict(),
        "site_code": safety.get_site(store, round_row.partner_site_id).code,
        "items": len(items),
        "items_by_verdict": verdicts,
        "observed_percent": validation.percent(len(items) - verdicts["pending"], len(items)),
        "expected_seeds": sum(item.expected_seeds for item in items),
        "observed_seeds": sum(item.observed_seeds or 0 for item in observed),
        "counted_items": len(observed),
        "cases": len(cases),
        "cases_by_severity": {
            severity: sum(1 for case in cases if case.severity == severity)
            for severity in declarations.SAFETY_VERIFICATION_SEVERITIES
        },
        "unresolved_cases": sum(1 for case in cases if case.unresolved),
        "blockers": verify.round_blockers(store, round_id),
    }


def site_coverage(
    store: Store,
    partner_site_id: int,
    *,
    interval_years: int = 5,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Share of one site's live deposits confirmed inside the interval.

    The denominator is deposits currently stored or verified at the
    site -- seed the partner could be asked to produce today. The
    numerator is distinct deposits with a confirmed observation on
    or after the cutoff, so re-checking one favourite packet every
    year cannot inflate the percentage.
    """
    site = safety.get_site(store, partner_site_id)
    cutoff = _interval_cutoff(interval_years, today)
    eligible = [
        deposit
        for deposit in safety.deposits_at_site(store, partner_site_id)
        if deposit.status in verify.ELIGIBLE_DEPOSIT_STATUSES
    ]
    confirmed_rows = store.query_dicts(
        "SELECT item.safety_deposit_id AS deposit_id,"
        " MAX(item.observed_date) AS last_confirmed"
        " FROM verification_items AS item"
        " JOIN safety_deposits AS dep ON dep.id = item.safety_deposit_id"
        " WHERE dep.site_id = ? AND item.verdict = 'confirmed'"
        " GROUP BY item.safety_deposit_id",
        (partner_site_id,),
    )
    last_confirmed = {
        int(str(row["deposit_id"])): str(row["last_confirmed"]) for row in confirmed_rows
    }
    current = [
        deposit for deposit in eligible if last_confirmed.get(deposit.id, "") >= cutoff.isoformat()
    ]
    return {
        "partner_site_id": partner_site_id,
        "site_code": site.code,
        "agreement_status": site.agreement_status,
        "interval_years": interval_years,
        "cutoff_date": cutoff.isoformat(),
        "eligible_deposits": len(eligible),
        "confirmed_within_interval": len(current),
        "coverage_percent": validation.percent(len(current), len(eligible)),
        "never_confirmed": [d.code for d in eligible if d.id not in last_confirmed],
        "stale_confirmations": [
            d.code
            for d in eligible
            if d.id in last_confirmed and last_confirmed[d.id] < cutoff.isoformat()
        ],
    }


def coverage_by_site(
    store: Store, *, interval_years: int = 5, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every partner site's verification coverage, weakest first.

    Sites holding no eligible deposits sort last with a null
    percentage: they are not failing verification, they are simply
    not yet part of the safety network in any physical sense.
    """
    rows = [
        site_coverage(store, site.id, interval_years=interval_years, today=today)
        for site in safety.list_sites(store, limit=10000)
    ]
    return sorted(
        rows,
        key=lambda row: (
            row["coverage_percent"] is None,
            float(str(row["coverage_percent"] or 0.0)),
            str(row["site_code"]),
        ),
    )


def overdue_rounds(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open rounds whose scheduled date has passed, longest first.

    A round is overdue the morning after its scheduled date; there
    is no grace window, because the schedule was the home bank's own
    promise to itself and slipping it silently is how verification
    programmes die. Pending items ride along so a nearly-finished
    round reads differently from one never dispatched.
    """
    as_of = validation.resolve_today(today)
    return store.query_dicts(
        "SELECT rnd.id AS round_id, rnd.code AS round_code,"
        " site.code AS site_code, rnd.status AS status,"
        " rnd.method AS method, rnd.verifier AS verifier,"
        " rnd.scheduled_date AS scheduled_date,"
        " CAST(julianday(?) - julianday(rnd.scheduled_date) AS INTEGER)"
        "   AS days_overdue,"
        " (SELECT COUNT(*) FROM verification_items AS item"
        "   WHERE item.round_id = rnd.id AND item.verdict = 'pending')"
        "   AS pending_items"
        " FROM verification_rounds AS rnd"
        " JOIN partner_sites AS site ON site.id = rnd.partner_site_id"
        " WHERE rnd.status IN ('planned','dispatched','in_progress')"
        " AND rnd.scheduled_date < ?"
        " ORDER BY days_overdue DESC, rnd.code",
        (as_of.isoformat(), as_of.isoformat()),
    )


def open_discrepancies(
    store: Store,
    *,
    severity: str | None = None,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Unresolved cases with the deposit and site they accuse.

    Critical cases sort first regardless of age: a missing packet
    found yesterday outranks a damaged seal from last spring, and a
    list ordered purely by date would bury exactly that signal.
    """
    wanted = validation.optional_choice(
        "severity", severity, declarations.SAFETY_VERIFICATION_SEVERITIES
    )
    as_of = validation.resolve_today(today)
    parameters: tuple[object, ...] = (as_of.isoformat(), wanted, wanted)
    return store.query_dicts(
        "SELECT dc.id AS case_id, dc.severity AS severity,"
        " dc.status AS status, dc.opened_date AS opened_date,"
        " CAST(julianday(?) - julianday(dc.opened_date) AS INTEGER) AS age_days,"
        " item.condition AS condition, item.expected_seeds AS expected_seeds,"
        " item.observed_seeds AS observed_seeds,"
        " dep.code AS deposit_code, acc.number AS accession_number,"
        " site.code AS site_code, rnd.code AS round_code"
        " FROM discrepancy_cases AS dc"
        " JOIN verification_items AS item ON item.id = dc.item_id"
        " JOIN safety_deposits AS dep ON dep.id = item.safety_deposit_id"
        " JOIN accessions AS acc ON acc.id = dep.accession_id"
        " JOIN partner_sites AS site ON site.id = dep.site_id"
        " JOIN verification_rounds AS rnd ON rnd.id = item.round_id"
        " WHERE dc.status IN ('open','investigating')"
        " AND (? IS NULL OR dc.severity = ?)"
        " ORDER BY CASE dc.severity WHEN 'critical' THEN 0"
        "   WHEN 'major' THEN 1 ELSE 2 END, dc.opened_date, dc.id",
        parameters,
    )


def discrepancy_summary(store: Store) -> dict[str, object]:
    """Case load by severity, status, and condition, with closure pace."""
    by_condition = {
        str(row["condition"]): int(str(row["cases"]))
        for row in store.query_dicts(
            "SELECT item.condition AS condition, COUNT(*) AS cases"
            " FROM discrepancy_cases AS dc"
            " JOIN verification_items AS item ON item.id = dc.item_id"
            " GROUP BY item.condition ORDER BY item.condition"
        )
    }
    pace = store.query_dicts(
        "SELECT AVG(julianday(resolved_date) - julianday(opened_date))"
        "   AS mean_days, MIN(opened_date) AS oldest_open"
        " FROM discrepancy_cases"
        " WHERE status IN ('resolved','written_off')"
    )[0]
    oldest = store.query_dicts(
        "SELECT MIN(opened_date) AS oldest_open FROM discrepancy_cases"
        " WHERE status IN ('open','investigating')"
    )[0]
    total = store.count("discrepancy_cases")
    closed = store.count("discrepancy_cases", "status IN ('resolved','written_off')")
    mean_days = pace["mean_days"]
    return {
        "cases": total,
        "by_severity": store.grouped_counts("discrepancy_cases", "severity"),
        "by_status": store.grouped_counts("discrepancy_cases", "status"),
        "by_condition": by_condition,
        "closed": closed,
        "closed_percent": validation.percent(closed, total),
        "mean_days_to_close": round(float(str(mean_days)), 1) if mean_days is not None else None,
        "oldest_open_case": oldest["oldest_open"],
    }


def deposit_history(store: Store, safety_deposit_id: int) -> dict[str, object]:
    """Every round that ever sampled one deposit, oldest visit first.

    This is the deposit's verification biography: confirmations,
    discrepancies, and the cases they opened, in the order a curator
    investigating a shortfall would want to replay them.
    """
    deposit = safety.get_deposit(store, safety_deposit_id)
    visits = store.query_dicts(
        "SELECT rnd.code AS round_code, rnd.status AS round_status,"
        " rnd.method AS method, item.id AS item_id,"
        " item.expected_seeds AS expected_seeds,"
        " item.observed_seeds AS observed_seeds,"
        " item.condition AS condition, item.verdict AS verdict,"
        " item.observed_date AS observed_date,"
        " dc.severity AS case_severity, dc.status AS case_status,"
        " dc.resolution_reason AS resolution_reason"
        " FROM verification_items AS item"
        " JOIN verification_rounds AS rnd ON rnd.id = item.round_id"
        " LEFT JOIN discrepancy_cases AS dc ON dc.item_id = item.id"
        " WHERE item.safety_deposit_id = ?"
        " ORDER BY COALESCE(item.observed_date, rnd.scheduled_date), item.id",
        (safety_deposit_id,),
    )
    confirmed_dates = [
        str(visit["observed_date"])
        for visit in visits
        if visit["verdict"] == "confirmed" and visit["observed_date"]
    ]
    return {
        "deposit": safety.deposit_summary(store, safety_deposit_id),
        "deposit_code": deposit.code,
        "visits": visits,
        "times_sampled": len(visits),
        "times_confirmed": len(confirmed_dates),
        "last_confirmed_date": max(confirmed_dates) if confirmed_dates else None,
        "unresolved_cases": sum(
            1 for visit in visits if visit["case_status"] in ("open", "investigating")
        ),
    }


def method_outcomes(store: Store) -> list[dict[str, object]]:
    """Observed verdicts per method, for judging the instruments.

    Pending items are excluded from the rate denominator: a method
    whose rounds are still on shelves has not yet had its say, and
    counting its silence as success would reward slow partners.
    """
    rows = store.query_dicts(
        "SELECT rnd.method AS method, COUNT(DISTINCT rnd.id) AS rounds,"
        " COUNT(item.id) AS items,"
        " SUM(item.verdict = 'confirmed') AS confirmed,"
        " SUM(item.verdict = 'discrepancy') AS discrepancies"
        " FROM verification_rounds AS rnd"
        " LEFT JOIN verification_items AS item ON item.round_id = rnd.id"
        " GROUP BY rnd.method ORDER BY rnd.method"
    )
    outcomes = []
    for row in rows:
        confirmed = int(str(row["confirmed"] or 0))
        discrepancies = int(str(row["discrepancies"] or 0))
        outcomes.append(
            {
                "method": row["method"],
                "rounds": int(str(row["rounds"])),
                "items": int(str(row["items"])),
                "confirmed": confirmed,
                "discrepancies": discrepancies,
                "discrepancy_percent": validation.percent(discrepancies, confirmed + discrepancies),
            }
        )
    return outcomes


def condition_census(store: Store) -> dict[str, object]:
    """Shelf conditions across every observed item, pending included."""
    counts = {
        str(row["condition"]): int(str(row["items"]))
        for row in store.query_dicts(
            "SELECT COALESCE(condition, 'pending') AS condition,"
            " COUNT(*) AS items FROM verification_items"
            " GROUP BY COALESCE(condition, 'pending')"
        )
    }
    return {
        "items": sum(counts.values()),
        "by_condition": {
            condition: counts.get(condition, 0)
            for condition in (*declarations.SAFETY_VERIFICATION_CONDITIONS, "pending")
        },
    }


def verification_dashboard(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Verification health: overdue rounds, critical cases, coverage.

    Attention lines name only what needs a curator today -- rounds
    past schedule, critical cases unresolved, sites whose coverage
    has fallen under half -- so a healthy dashboard stays quiet
    enough that its warnings are believed when they appear.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_rounds(store, today=as_of)
    critical = open_discrepancies(store, severity="critical", today=as_of)
    coverage = coverage_by_site(store, today=as_of)
    weak_sites = [
        row
        for row in coverage
        if row["coverage_percent"] is not None and float(str(row["coverage_percent"])) < 50.0
    ]
    eligible = sum(int(str(row["eligible_deposits"])) for row in coverage)
    confirmed = sum(int(str(row["confirmed_within_interval"])) for row in coverage)
    return validation.checked_dashboard(
        (len(overdue), "{n} verification round(s) overdue"),
        (len(critical), "{n} critical discrepancy case(s) unresolved"),
        (len(weak_sites), "{n} partner site(s) under 50% verification coverage"),
        as_of=as_of.isoformat(),
        rounds=store.count("verification_rounds"),
        rounds_by_status=store.grouped_counts("verification_rounds", "status"),
        items=store.count("verification_items"),
        items_by_verdict=store.grouped_counts("verification_items", "verdict"),
        discrepancies=discrepancy_summary(store),
        eligible_deposits=eligible,
        confirmed_within_interval=confirmed,
        coverage_percent=validation.percent(confirmed, eligible),
        overdue_rounds=overdue,
        critical_cases=critical,
        coverage_by_site=coverage,
    )


__all__ = [
    "condition_census",
    "coverage_by_site",
    "deposit_history",
    "discrepancy_summary",
    "method_outcomes",
    "open_discrepancies",
    "overdue_rounds",
    "round_summary",
    "site_coverage",
    "verification_dashboard",
]
