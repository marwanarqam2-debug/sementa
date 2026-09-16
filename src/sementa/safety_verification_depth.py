"""Verification depth: briefings, guidance, quality, and previews.

Rounds produce evidence; this module produces judgement around the
evidence. Briefings translate a site's coverage and case load into a
reading a manager can act on without opening the item table.
Checklists, glossary, and FAQ carry the shelf discipline in words a
new verifier can be trained from, served through the shared guidance
accessors so their payload shapes match every other domain. Quality
grading scores a site's verification hygiene -- coverage, overdue
rounds, ageing critical cases -- through the shared quality payload,
and previews show which deposits a planned sample would draw and
what blocks a round's completion before either is recorded.

Grading philosophy, stated plainly:

- A site with no eligible deposits is not graded down for silence;
  it is flagged as holding nothing the round could verify.
- Coverage dominates the score because it is the outcome; overdue
  rounds and stale cases are deductions about process catching up.
- A critical case ageing past a month costs more than its severity
  alone, because delay converts a finding into a habit.
- Previews never write. Arguing about a sample happens before the
  round exists, with the same deterministic list planning will use.
Briefings translate coverage and case load into readings a
manager can act on without opening item tables. A site holding
nothing eligible is flagged rather than graded down for silence,
because an empty shelf is a different problem from an unverified
one. Coverage dominates quality scoring because it is the
outcome; overdue rounds and ageing cases deduct for process,
since a site can recover process in a quarter but cannot recover
a decade of unconfirmed deposits in one visit. Previews never
write: sampling arguments happen before the round exists, using
the same deterministic list planning will draw, and completion
previews state blockers before a curator records a completion
the register would refuse. Method notes collect tolerance,
severity, and interval thresholds in one place so partner
correspondence, training, and scoring argue from identical
numbers. Readings in the notes are rules a new curator must
internalise, each traceable to a refusal, a report, or a
checklist step elsewhere in the verification modules.
Portfolio quality ranks sites worst first because management
attention is finite and verification intervals are long. A list
sorted by site code would bury the partner whose critical case
has aged past a month beneath tidy recent confirmations. Site
briefings include coverage, overdue rounds, and ageing cases in
plain language because the reader may be a partner director or an
auditor, not only the safety curator who planned the rounds.
Previews never write for the same reason completion blockers are
shared: a preview that changed state would make curators afraid
to ask, and unasked questions are how samples get promised that
shelves cannot fill. Quality deductions are hygiene only --
coverage gaps, overdue rounds, stale critical cases -- because
partner honesty belongs to relationship judgement, not to a
scoring function that cannot see intent.
"""

import datetime
from typing import cast

from sementa import declarations, guidance, safety, safety_verification_guidance
from sementa import safety_verification as verify
from sementa import safety_verification_reports as reports
from sementa.store import Store

# Shelf guidance lives in safety_verification_guidance/glossary so
# this module stays about judgement; accessors re-exported here
# because the CLI asks the depth module.
checklist = safety_verification_guidance.checklist
glossary = safety_verification_guidance.glossary
frequently_asked = safety_verification_guidance.frequently_asked


def site_briefing(
    store: Store, partner_site_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One partner site as the safety curator reads it each quarter."""
    # The briefing always reads coverage on the standard five-year
    # interval; site_quality is the entry point for other windows.
    coverage = reports.site_coverage(store, partner_site_id, today=today)
    site_code = str(coverage["site_code"])
    open_cases = [
        row
        for row in reports.open_discrepancies(store, today=today)
        if row["site_code"] == site_code
    ]
    overdue = [
        row for row in reports.overdue_rounds(store, today=today) if row["site_code"] == site_code
    ]
    rounds = verify.list_rounds(store, partner_site_id=partner_site_id, limit=10000)
    return {
        "coverage": coverage,
        "rounds": len(rounds),
        "open_rounds": sum(1 for row in rounds if row.open),
        "overdue_rounds": overdue,
        "open_cases": open_cases,
        "critical_cases": sum(1 for row in open_cases if row["severity"] == "critical"),
        "reading": _site_reading(coverage, open_cases, overdue),
    }


def _site_reading(
    coverage: dict[str, object],
    open_cases: list[dict[str, object]],
    overdue: list[dict[str, object]],
) -> str:
    if int(str(coverage["eligible_deposits"])) == 0:
        return "holds no live deposits; verification has nothing to sample yet"
    if any(row["severity"] == "critical" for row in open_cases):
        return "critical discrepancy unresolved; shelf evidence contradicts the register"
    percent = coverage["coverage_percent"]
    if percent is not None and float(str(percent)) < 50.0:
        return "coverage under half; most deposits rest on old assurances"
    if overdue:
        return "coverage sound but a scheduled round is slipping"
    if open_cases:
        return "verified lately, with follow-up cases still to close"
    return "deposits confirmed within interval and no cases outstanding"


def round_briefing(store: Store, round_id: int) -> dict[str, object]:
    """One round narrated: what was sampled, found, and left open."""
    summary = reports.round_summary(store, round_id)
    verdicts = cast("dict[str, int]", summary["items_by_verdict"])
    if summary["status"] == "cancelled":
        reading = "round cancelled; recorded verdicts remain as evidence"
    elif verdicts["pending"]:
        reading = f"{verdicts['pending']} packet(s) still awaiting a shelf visit"
    elif summary["blockers"]:
        reading = "all packets observed, but completion is blocked"
    elif verdicts["discrepancy"]:
        reading = "complete with discrepancies carried as follow-up cases"
    else:
        reading = "every sampled packet confirmed as registered"
    return {"summary": summary, "reading": reading}


def site_quality(
    store: Store, partner_site_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one site's verification hygiene."""
    briefing = site_briefing(store, partner_site_id, today=today)
    coverage = cast("dict[str, object]", briefing["coverage"])
    grade = guidance.Deductions()
    eligible = int(str(coverage["eligible_deposits"]))
    percent = coverage["coverage_percent"]
    never = cast("list[str]", coverage["never_confirmed"])
    overdue = cast("list[dict[str, object]]", briefing["overdue_rounds"])
    grade.deduct(40.0, "site holds no eligible deposits to verify", when=eligible == 0)
    grade.deduct_all(
        (
            (
                round((100.0 - float(str(percent))) * 0.4, 1) if percent is not None else 0.0,
                f"verification coverage is {percent}% inside the interval",
                percent is not None and float(str(percent)) < 100.0,
            ),
            (
                min(20.0, 4.0 * len(never)),
                f"{len(never)} deposit(s) never confirmed since storage",
                bool(never),
            ),
            (
                min(15.0, 5.0 * len(overdue)),
                f"{len(overdue)} round(s) overdue at this site",
                bool(overdue),
            ),
        )
    )
    for row in cast("list[dict[str, object]]", briefing["open_cases"]):
        age = int(str(row["age_days"]))
        grade.deduct_all(
            (
                (
                    15.0 if age > 30 else 10.0,
                    f"critical case on {row['deposit_code']} open {age} day(s)",
                    row["severity"] == "critical",
                ),
                (
                    5.0,
                    f"major case on {row['deposit_code']} ageing past 90 days",
                    row["severity"] == "major" and age > 90,
                ),
            )
        )
    grade.deduct(
        10.0,
        f"site agreement is {coverage['agreement_status']}, not signed",
        when=coverage["agreement_status"] != "signed",
    )
    return grade.payload("site_code", str(coverage["site_code"]), coverage_percent=percent)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every partner site graded, worst verification hygiene first."""
    rows = [
        site_quality(store, site.id, today=today) for site in safety.list_sites(store, limit=10000)
    ]
    return guidance.worst_first(rows)


def plan_preview(store: Store, partner_site_id: int, *, sample_size: int) -> dict[str, object]:
    """Which deposits a round planned today would sample, and why those.

    The preview runs the identical deterministic selection planning
    uses, so the argument about sample fairness happens over the
    real list -- including the honest admission when the site cannot
    fill the requested size from deposits free to sample.
    """
    site = safety.get_site(store, partner_site_id)
    sample = verify.select_sample(store, partner_site_id, sample_size)
    return {
        "site_code": site.code,
        "requested_sample_size": sample_size,
        "available_sample_size": len(sample),
        "fillable": len(sample) >= sample_size,
        "sample": [
            {
                "deposit_code": deposit.code,
                "accession_id": deposit.accession_id,
                "expected_seeds": deposit.quantity_seeds,
                "status": deposit.status,
                "last_verified_date": (
                    deposit.last_verified_date.isoformat() if deposit.last_verified_date else None
                ),
            }
            for deposit in sample
        ],
        "reading": (
            "sample draws the longest-unverified deposits first"
            if len(sample) >= sample_size
            else "site cannot fill this sample from deposits free to verify"
        ),
    }


def complete_preview(store: Store, round_id: int) -> dict[str, object]:
    """What stands between this round and completion, before trying."""
    round_row = verify.get_round(store, round_id)
    blockers = verify.round_blockers(store, round_id)
    summary = reports.round_summary(store, round_id)
    return {
        "round_code": round_row.code,
        "status": round_row.status,
        "completable": not blockers and round_row.status == "in_progress",
        "blockers": blockers,
        "unresolved_cases": summary["unresolved_cases"],
        "reading": (
            "already completed; blockers no longer apply"
            if round_row.status == "completed"
            else "ready to complete; open minor or major cases ride on as follow-up"
            if not blockers
            else "completion would be refused for the reasons listed"
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the verification reports."""
    return {
        "tolerance_percent": declarations.SAFETY_VERIFICATION_TOLERANCE_PERCENT,
        "major_deviation_percent": declarations.SAFETY_VERIFICATION_MAJOR_DEVIATION_PERCENT,
        "critical_deviation_percent": (declarations.SAFETY_VERIFICATION_CRITICAL_DEVIATION_PERCENT),
        "thresholds": {
            "confirmation": "intact packet, count within tolerance when counted",
            "minor_case": "damaged seal, or deviation beyond tolerance up to the major band",
            "major_case": "mouldy packet, or deviation beyond the major band",
            "critical_case": "missing packet, or deviation beyond the critical band",
            "completion_block": "pending items, or unresolved critical cases",
            "overdue_round": "open round past its scheduled date, no grace window",
        },
        "notes": [
            "Surplus seed is deviation too; an overfull packet may be the wrong packet.",
            "Visual rounds confirm seals and labels, not counts they never took.",
            "Germination rounds still record seeds found; viability detail " "lives in notes.",
            "Coverage denominators count only deposits the partner could produce today.",
            "A deposit promised to an open round is invisible to the next sample.",
            "Written-off cases stay in discrepancy rates; honesty is not penalised twice.",
            "Severity is graded at observation and never re-graded by later argument.",
            "The verifier's name travels with findings so partners know who to answer.",
            "Cancelled rounds keep their verdicts; cut-short visits still saw shelves.",
            "Replacement deposits are planned in safety, prompted by cases closed here.",
            "Oldest-unverified sampling bounds the longest silence a packet " "can accumulate.",
            "Expected counts freeze at planning; later edits do not move goalposts.",
            "Condition outranks arithmetic: mould with an exact count still fails.",
            "Critical cases hold completion open; minor and major ride as follow-up.",
            "Observations are write-once; disputes are settled by a fresh round.",
            "A lapsed agreement does not block verification of what is held.",
            "Black-box dispatch hides expected counts from the producing partner.",
            "Unfillable samples are refused rather than silently shrunk.",
            "Dispatch requires a named verifier accountable for findings.",
            "Coverage counts distinct deposits, not rounds completed.",
            "Never-confirmed and stale deposits need different searches.",
            "Ageing critical cases cost more than their severity alone.",
            "Previews never write; sampling arguments happen before planning.",
            "Quality grades rank verification hygiene, not partner honesty.",
            "Briefings lead with blockers because shelf time is finite.",
            "Photographs filed by round code are shelf evidence for auditors.",
            "Recounts by a second person precede disputed short counts.",
            "Neighbouring shelves are searched before missing is declared.",
            "Quarantine mouldy packets from clean stock during investigation.",
            "Write-off describes the search; it does not mark seed lost.",
            "Resolution needs evidenced answers, not partner reassurance.",
            "Surplus beyond tolerance opens a case like shortfall does.",
            "Visual confirmation claims seals and labels, never counts.",
            "Germination draws are labelled with deposit and round together.",
            "Seal numbers are recorded where packets are opened and resealed.",
            "Label handwriting can betray a substituted packet.",
            "Environmental failures at a site belong in round notes.",
            "Coverage denominators exclude seed the partner no longer holds.",
            "Cancelled rounds keep confirmations as evidence of shelves seen.",
            "Follow-up cases stay visible on the dashboard after completion.",
            "Escalate critical findings to the safety curator the same day.",
            "Training pairs new verifiers with experienced rounds first.",
            "Season planning starts from the oldest-unverified list.",
            "Partner communication frames rounds as shared assurance.",
            "Thank partners who report missing packets promptly.",
            "Renew agreements with verification evidence on the table.",
            "Record keeping corrects by amendment, never silent overwrite.",
            "Audit readiness means cover can be proved, not assumed.",
            "Severity is graded condition first, then deviation: missing "
            "critical, mouldy at least major, damaged minor unless the "
            "count collapses further.",
            "Quality grading deducts for coverage shortfall, "
            "never-confirmed deposits, overdue rounds, ageing critical "
            "cases, and unsigned agreements, in that spirit.",
            "A major case ageing past 90 days deducts separately from "
            "critical ageing, so follow-up cannot drift without cost.",
            "Site readings lead with critical cases, then coverage under "
            "half, then overdue rounds, because shelf truth outranks "
            "schedule.",
            "Round readings distinguish pending packets, blocked "
            "completion, follow-up discrepancies, and full confirmation in "
            "one line.",
            "Deposit history joins every round item and case for one "
            "deposit, so repeat discrepancies are visible as a pattern, not "
            "isolated events.",
            "Method outcomes compare confirmation rates by evidence type; "
            "visual rounds confirming more may mean seals are easier than "
            "counts.",
            "Condition census separates damage, mould, and absence across a "
            "site, pointing at storage, humidity, or inventory failures "
            "respectively.",
            "Overdue rounds carry no grace window: an open round past its "
            "scheduled date is overdue, whoever caused the delay.",
            "A cancelled round's confirmations still refresh deposit "
            "verification dates, so coverage can improve from a visit that "
            "never formally finished.",
            "A deposit that is the sole surviving copy earns a stronger "
            "method than seals alone, however tidy its packet looks.",
            "Small deposits live outside tolerance in practice: one seed "
            "can exceed the band, so their counts must be exact.",
            "Condensation on cold seed is verifier-made damage; sealed "
            "packets warm before they are opened.",
            "Whole-packet weight is triage, not verdict: it warns the "
            "counter and separates counting error from packet error.",
            "Clusters of discrepancies by box or shipment indicate storage "
            "events; singletons indicate handling.",
            "A partner spreadsheet is preparation for a round, never the round itself.",
            "Remote verification claims only what its photographs can show, "
            "and says so in the report.",
            "Logger history gives storage failures dates; mould found "
            "without an excursion to explain it is only half investigated.",
            "Coverage weighted by uniqueness outranks raw coverage: sole "
            "copies unverified outweigh percentages confirmed.",
            "Shelf maps are versioned evidence, kept superseded as well as "
            "current, because old losses are investigated on old maps.",
        ],
    }


__all__ = [
    "checklist",
    "complete_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "plan_preview",
    "portfolio_quality",
    "round_briefing",
    "site_briefing",
    "site_quality",
]
