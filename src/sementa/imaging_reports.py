"""Imaging reports: coverage, damage, uniformity, and throughput.

The core module records sittings and trait summaries; these
reports read them back as collection evidence. Coverage asks
which live lots have never faced a camera and which have pictures
but no accepted verdict yet, because those are different jobs:
one needs a sitting booked, the other needs a decision made.
Trait means by accession ask what the accepted evidence says the
seed looks like, weighted by how many seeds each summary read.
The damage queue and uniformity flags are the two readings that
demand a human look -- damage because it predicts cleaning and
distribution trouble, wide variation because it hints the packet
may hold two size classes wearing one label.

Reading the numbers honestly:

- Accession trait means use accepted sessions only. Captured or
  analysed numbers are still moving (re-measurement replaces
  them), and rejected ones were judged untrustworthy; quoting
  either beside accepted evidence would blur exactly the line
  acceptance exists to draw.
- Weighting is by sample count. A mean over 190 seeds and a mean
  over 25 are not equal witnesses, and a plain average of means
  would let the thinner sitting shout as loud as the thicker.
- Coverage counts live lots (available or reserved). Depleted
  and discarded lots cannot be sampled, so leaving them in the
  denominator would make coverage look permanently unfinished
  no matter how much camera work the bank does.
- A lot with sessions but no acceptance is not "imaged" for
  coverage purposes. Pictures nobody has judged are work in
  progress, and the awaiting list names them separately so the
  verdict backlog cannot hide inside the coverage percentage.
- Uniformity flags exclude rejected sessions -- their variation
  may be the blur that got them rejected -- but include accepted
  ones, because an accepted wide spread is a property of the
  accession that sowing and cleaning plans should know about.
- Throughput counts seeds imaged beside sessions, since a device
  running ten 20-seed identification sittings and one running
  two 500-seed sizing batches have done different amounts of
  work however the session counts compare.
"""

import datetime

from sementa import declarations, imaging, validation
from sementa.accessions import get_accession
from sementa.lots import get_lot
from sementa.store import Store

_SESSION_JOIN = (
    " FROM imaging_sessions AS ses"
    " JOIN seed_lots AS lot ON lot.id = ses.lot_id"
    " JOIN accessions AS acc ON acc.id = lot.accession_id"
)


def coverage_summary(coverage: dict[str, object]) -> dict[str, object]:
    """The four coverage figures briefings and dashboards headline."""
    keys = "live_lots lots_with_sessions lots_with_accepted_session accepted_coverage_percent"
    return {key: coverage[key] for key in keys.split()}


def lot_imaging_coverage(store: Store, *, limit: int = 500) -> dict[str, object]:
    """Live lots by imaging standing: accepted, awaiting, never seen.

    The never-imaged list is ordered by lot code so a curator
    working through it meets packets in shelf order; the
    awaiting list carries each lot's oldest open session date,
    because that is the verdict that has waited longest.
    """
    window, _start = validation.require_pagination(limit, 0)
    totals = store.query_dicts(
        "SELECT COUNT(*) AS lots,"
        " SUM(EXISTS (SELECT 1 FROM imaging_sessions AS ses"
        "   WHERE ses.lot_id = lot.id)) AS with_sessions,"
        " SUM(EXISTS (SELECT 1 FROM imaging_sessions AS ses"
        "   WHERE ses.lot_id = lot.id AND ses.status = 'accepted'))"
        "   AS with_accepted"
        " FROM seed_lots AS lot WHERE lot.status IN ('available','reserved')",
        (),
    )[0]
    never = store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code,"
        " acc.number AS accession_number, lot.quantity_seeds AS quantity_seeds,"
        " lot.status AS lot_status"
        " FROM seed_lots AS lot JOIN accessions AS acc ON acc.id = lot.accession_id"
        " WHERE lot.status IN ('available','reserved')"
        " AND NOT EXISTS (SELECT 1 FROM imaging_sessions AS ses"
        "   WHERE ses.lot_id = lot.id)"
        " ORDER BY lot.code LIMIT ?",
        (window,),
    )
    awaiting = store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code,"
        " acc.number AS accession_number, COUNT(ses.id) AS sessions,"
        " MIN(ses.session_date) AS oldest_session_date"
        " FROM seed_lots AS lot JOIN accessions AS acc ON acc.id = lot.accession_id"
        " JOIN imaging_sessions AS ses ON ses.lot_id = lot.id"
        " WHERE lot.status IN ('available','reserved')"
        " AND NOT EXISTS (SELECT 1 FROM imaging_sessions AS ok"
        "   WHERE ok.lot_id = lot.id AND ok.status = 'accepted')"
        " GROUP BY lot.id, lot.code, acc.number"
        " ORDER BY oldest_session_date, lot.code LIMIT ?",
        (window,),
    )
    lots = int(str(totals["lots"]))
    with_accepted = int(str(totals["with_accepted"] or 0))
    return {
        "live_lots": lots,
        "lots_with_sessions": int(str(totals["with_sessions"] or 0)),
        "lots_with_accepted_session": with_accepted,
        "accepted_coverage_percent": validation.percent(with_accepted, lots),
        "never_imaged": never,
        "awaiting_acceptance": awaiting,
    }


def trait_means_by_accession(store: Store) -> list[dict[str, object]]:
    """Accepted trait evidence per accession, sample-count weighted.

    One row per accession and trait, in accession then bench
    trait order, carrying the session and seed counts behind the
    mean so a reader can judge how much evidence the number
    rests on before quoting it in a catalogue or a trial plan.
    """
    rows = store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " mea.trait AS trait, COUNT(DISTINCT ses.id) AS sessions,"
        " SUM(mea.sample_count) AS seeds_measured,"
        " SUM(mea.mean_value * mea.sample_count) / SUM(mea.sample_count)"
        "   AS weighted_mean,"
        " MIN(mea.min_value) AS smallest_seen, MAX(mea.max_value) AS largest_seen"
        + _SESSION_JOIN
        + " JOIN seed_measurements AS mea ON mea.session_id = ses.id"
        " WHERE ses.status = 'accepted'"
        " GROUP BY acc.id, acc.number, mea.trait"
        " ORDER BY acc.number",
        (),
    )
    rank = {trait: index for index, trait in enumerate(declarations.IMAGING_TRAITS)}
    for row in rows:
        row["unit"] = declarations.IMAGING_TRAIT_UNITS[str(row["trait"])]
        row["weighted_mean"] = round(float(str(row["weighted_mean"])), 4)
    rows.sort(key=lambda row: (str(row["accession_number"]), rank[str(row["trait"])]))
    return rows


def damage_queue(store: Store) -> list[dict[str, object]]:
    """Open sessions whose damage mean sits over the ceiling.

    Captured sessions appear beside analysed ones: the damage
    reading is known before the formal analysis step, and a
    heavily bored sample should reach the cleaning bench queue
    without waiting for somebody to press analyse. Worst first,
    because the top of this list is where distribution promises
    go to be renegotiated.
    """
    rows = store.query_dicts(
        "SELECT ses.id AS session_id, ses.code AS code, ses.status AS status,"
        " ses.purpose AS purpose, ses.session_date AS session_date,"
        " lot.code AS lot_code, acc.number AS accession_number,"
        " mea.mean_value AS damage_mean_percent,"
        " mea.sample_count AS sample_count, ses.seeds_imaged AS seeds_imaged"
        + _SESSION_JOIN
        + " JOIN seed_measurements AS mea ON mea.session_id = ses.id"
        " WHERE mea.trait = 'damage_percent'"
        " AND ses.status IN ('captured','analysed') AND mea.mean_value > ?"
        " ORDER BY mea.mean_value DESC, ses.session_date, ses.code",
        (declarations.IMAGING_DAMAGE_CEILING_PERCENT,),
    )
    for row in rows:
        row["ceiling_percent"] = declarations.IMAGING_DAMAGE_CEILING_PERCENT
        row["needs_waiver_to_accept"] = row["status"] == "analysed"
    return rows


def uniformity_flags(store: Store) -> list[dict[str, object]]:
    """Trait summaries varying wider than the uniformity threshold.

    A flagged trait is a question, not a verdict: landraces vary,
    harvests mix maturity classes, and segmentation struggles
    with touching seed. The row carries mean, stddev, and the
    coefficient of variation together so the reader can tell a
    genuinely bimodal packet from a small mean inflating the
    ratio before anyone re-images anything.
    """
    rows = store.query_dicts(
        "SELECT ses.id AS session_id, ses.code AS code, ses.status AS status,"
        " lot.code AS lot_code, acc.number AS accession_number,"
        " mea.trait AS trait, mea.sample_count AS sample_count,"
        " mea.mean_value AS mean_value, mea.stddev AS stddev,"
        " mea.min_value AS min_value, mea.max_value AS max_value"
        + _SESSION_JOIN
        + " JOIN seed_measurements AS mea ON mea.session_id = ses.id"
        " WHERE ses.status IN ('captured','analysed','accepted')"
        " AND mea.mean_value > 0 AND 100.0 * mea.stddev / mea.mean_value > ?"
        " ORDER BY 100.0 * mea.stddev / mea.mean_value DESC, ses.code",
        (declarations.IMAGING_CV_FLAG_PERCENT,),
    )
    for row in rows:
        row["coefficient_of_variation_percent"] = imaging.coefficient_of_variation(
            float(str(row["mean_value"])), float(str(row["stddev"]))
        )
        row["unit"] = declarations.IMAGING_TRAIT_UNITS[str(row["trait"])]
    return rows


# Throughput groups by a column of the session itself. Each query
# is written out in full: the caller's word selects a fixed literal
# statement, never text interpolated from outside this module.
_THROUGHPUT_TAIL = (
    " SUM(ses.seeds_imaged) AS seeds_imaged,"
    " COUNT(DISTINCT ses.lot_id) AS lots,"
    " SUM(ses.status = 'accepted') AS accepted,"
    " SUM(ses.status = 'rejected') AS rejected,"
    " SUM(ses.status IN ('planned','captured','analysed')) AS open_sessions,"
    " MAX(ses.session_date) AS last_session_date"
    " FROM imaging_sessions AS ses"
)
_THROUGHPUT_QUERIES = {
    "device": (
        "SELECT ses.device_name AS name, COUNT(*) AS sessions,"
        + _THROUGHPUT_TAIL
        + " GROUP BY ses.device_name ORDER BY seeds_imaged DESC, name"
    ),
    "operator": (
        "SELECT ses.operator AS name, COUNT(*) AS sessions,"
        + _THROUGHPUT_TAIL
        + " GROUP BY ses.operator ORDER BY seeds_imaged DESC, name"
    ),
}


def _throughput(store: Store, by: str) -> list[dict[str, object]]:
    rows = store.query_dicts(_THROUGHPUT_QUERIES[by], ())
    for row in rows:
        decided = int(str(row["accepted"])) + int(str(row["rejected"]))
        row["acceptance_rate_percent"] = validation.percent(int(str(row["accepted"])), decided)
    return rows


def device_throughput(store: Store) -> list[dict[str, object]]:
    """Work per camera: sittings, seed photographed, verdicts.

    A device with a swollen rejection count is a calibration or
    lighting conversation; a device with many open sessions is a
    backlog with a serial number. Both read off this one table.
    """
    return _throughput(store, "device")


def operator_throughput(store: Store) -> list[dict[str, object]]:
    """Work per operator, on the same terms as the device table.

    Read for training and workload balance, not league tables:
    identification sittings are small and slow by nature, and an
    operator handed the damaged accessions will carry the
    rejections that honest recording produces.
    """
    return _throughput(store, "operator")


def stale_sessions(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Planned or captured sessions older than the stale threshold.

    Analysed sessions are excluded: their numbers exist and only
    a verdict is owed, which the awaiting-acceptance list tracks.
    A stale plan may describe a lot that has since changed; a
    stale capture risks losing the operator who knows which
    folder the pictures live in. Oldest first.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for status in ("planned", "captured"):
        for session in imaging.list_sessions(store, status=status, limit=10000):
            age = (as_of - session.session_date).days
            if age <= declarations.IMAGING_STALE_DAYS:
                continue
            lot = get_lot(store, session.lot_id)
            rows.append(
                {
                    **session.as_dict(),
                    "lot_code": lot.code,
                    "age_days": age,
                    "days_stale": age - declarations.IMAGING_STALE_DAYS,
                }
            )
    rows.sort(key=lambda row: (-int(str(row["age_days"])), str(row["code"])))
    return rows


def purpose_mix(store: Store) -> list[dict[str, object]]:
    """Sessions and seed by purpose, empty purposes shown as zero.

    The mix says what the camera is actually for in this bank: a
    year of sizing with no damage sessions before distribution
    season is a choice somebody should make on purpose. Zero
    rows stay visible so an absent purpose reads as absent, not
    as a reporting gap.
    """
    counted = {
        str(row["purpose"]): row
        for row in store.query_dicts(
            "SELECT purpose, COUNT(*) AS sessions, SUM(seeds_imaged) AS seeds_imaged,"
            " SUM(status = 'accepted') AS accepted FROM imaging_sessions"
            " GROUP BY purpose",
            (),
        )
    }
    total = sum(int(str(row["sessions"])) for row in counted.values())
    mix: list[dict[str, object]] = []
    for purpose in declarations.IMAGING_PURPOSES:
        row = counted.get(purpose)
        sessions = int(str(row["sessions"])) if row else 0
        mix.append(
            {
                "purpose": purpose,
                "sessions": sessions,
                "seeds_imaged": int(str(row["seeds_imaged"])) if row else 0,
                "accepted": int(str(row["accepted"])) if row else 0,
                "share_percent": validation.percent(sessions, total),
            }
        )
    return mix


def lot_imaging_history(store: Store, lot_id: int) -> dict[str, object]:
    """Every session over one lot, with its accepted evidence.

    The lot-level reading behind coverage: how often this packet
    has faced the camera, what the latest accepted session found,
    and whether an open session is already in flight before
    somebody books another sitting over the same seed.
    """
    lot = get_lot(store, lot_id)
    accession = get_accession(store, lot.accession_id)
    sessions = imaging.list_sessions(store, lot_id=lot_id, limit=10000)
    accepted = [session for session in sessions if session.status == "accepted"]
    latest = accepted[-1] if accepted else None
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "lot_status": lot.status,
        "accession_number": accession.number,
        "quantity_seeds": lot.quantity_seeds,
        "sessions": [session.as_dict() for session in sessions],
        "session_count": len(sessions),
        "accepted_sessions": len(accepted),
        "open_sessions": sum(1 for session in sessions if session.is_open),
        "latest_accepted": imaging.session_summary(store, latest.id) if latest else None,
    }


def monthly_sessions(store: Store) -> list[dict[str, object]]:
    """Sittings grouped by session month, oldest first.

    Camera work clusters around harvest intake and distribution
    season; the monthly shape shows whether imaging keeps up with
    those surges or trails a season behind the seed it describes.
    """
    return store.query_dicts(
        "SELECT substr(session_date, 1, 7) AS month, COUNT(*) AS sessions,"
        " SUM(seeds_imaged) AS seeds_imaged,"
        " SUM(status = 'accepted') AS accepted,"
        " SUM(status = 'rejected') AS rejected"
        " FROM imaging_sessions GROUP BY month ORDER BY month",
        (),
    )


def imaging_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The bench reading: stale sittings, damage, spread, coverage.

    Attention lines name only what needs a person: sessions gone
    stale, analysed damage over the ceiling awaiting a waiver
    decision or a rejection, and uniformity flags on sessions
    still open. Coverage and purpose mix ride along as context
    without making the dashboard unhealthy on their own -- a
    young register is not a broken one.
    """
    as_of = validation.resolve_today(today)
    stale = stale_sessions(store, today=as_of)
    damage = [row for row in damage_queue(store) if row["status"] == "analysed"]
    flags = [row for row in uniformity_flags(store) if row["status"] != "accepted"]
    coverage = lot_imaging_coverage(store, limit=5)
    return validation.checked_dashboard(
        (
            len(stale),
            "{n} imaging session(s) stale past" f" {declarations.IMAGING_STALE_DAYS} days",
        ),
        (len(damage), "{n} analysed session(s) over the damage ceiling"),
        (len(flags), "{n} open trait(s) flagged non-uniform"),
        as_of=as_of.isoformat(),
        sessions_by_status=store.grouped_counts("imaging_sessions", "status"),
        purpose_mix=purpose_mix(store),
        coverage=coverage_summary(coverage),
        stale_sessions=stale,
        damage_queue=damage,
        uniformity_flags=flags,
    )


__all__ = [
    "coverage_summary",
    "damage_queue",
    "device_throughput",
    "imaging_dashboard",
    "lot_imaging_coverage",
    "lot_imaging_history",
    "monthly_sessions",
    "operator_throughput",
    "purpose_mix",
    "stale_sessions",
    "trait_means_by_accession",
    "uniformity_flags",
]
