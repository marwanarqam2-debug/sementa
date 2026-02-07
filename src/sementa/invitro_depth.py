"""In-vitro depth: briefings, bench guidance, quality, and previews.

Culture work is craft knowledge: sterile technique, medium
choice, hardening off. These payloads teach the sequence beside
the records so a new technician hears the same vocabulary in
training and in the tool, and quality grading turns line hygiene
into one score the lab manager can track between seasons.

Using quality well:

- Grade before ordering media for the next transfer round.
- Overdue lines are a scheduling failure before they are a
  biology failure; fix the rota first.
- Contamination concentrated on one medium indicts the batch,
  not the accessions growing on it.
- A line ageing without establishing consumes bench space that
  uncovered recalcitrant accessions need.
- Survival counted honestly at acclimatisation is the only
  number that proves the pipeline works end to end.
"""

import datetime

from sementa import declarations, guidance, invitro, invitro_reports
from sementa.invitro_guidance import checklist, frequently_asked, glossary
from sementa.store import Store


def line_briefing(
    store: Store, line_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One line as the lab manager reads it: state, pace, outcome."""
    summary = invitro.line_summary(store, line_id, today=today)
    return {
        "line": summary,
        "reading": _line_reading(summary),
    }


def _line_reading(summary: dict[str, object]) -> str:
    status = str(summary["status"])
    if status == "established":
        return "established in soil; the pipeline worked end to end"
    if status in ("contaminated", "discarded"):
        return "lost line; the reason on record is the lesson"
    if int(str(summary["days_overdue"])) > declarations.INVITRO_SUBCULTURE_OVERDUE_DAYS:
        return "critically overdue for subculture; transfer before other bench work"
    if int(str(summary["days_overdue"])) > 0:
        return "overdue for subculture; schedule this week"
    if status == "acclimatising":
        return "hardening off; survival count will decide establishment"
    return "growing within its transfer interval"


def accession_briefing(store: Store, accession_id: int) -> dict[str, object]:
    """One accession's living insurance, or its absence."""
    lines = invitro.accession_lines(store, accession_id)
    living = [
        row
        for row in lines
        if row["status"] in ("initiated", "multiplying", "rooting", "acclimatising", "established")
    ]
    return {
        "accession_id": accession_id,
        "lines": lines,
        "living_lines": len(living),
        "reading": (
            "living line held; recalcitrant risk is insured"
            if living
            else "no living line; identity rests on seed or paperwork"
        ),
    }


def line_quality(
    store: Store, line_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one culture line, with reasons."""
    line = invitro.get_line(store, line_id)
    summary = invitro.line_summary(store, line_id, today=today)
    grade = guidance.Deductions()
    overdue = int(str(summary["days_overdue"]))
    contaminated = int(str(summary["contaminated_vessels_total"]))
    grade.deduct(
        30.0,
        f"subculture {overdue} days overdue",
        when=overdue > declarations.INVITRO_SUBCULTURE_OVERDUE_DAYS,
    )
    grade.deduct(
        15.0,
        f"subculture {overdue} days overdue",
        when=0 < overdue <= declarations.INVITRO_SUBCULTURE_OVERDUE_DAYS,
    )
    grade.deduct(
        min(20.0, 4.0 * contaminated),
        f"{contaminated} contaminated vessel(s) recorded",
        when=bool(contaminated),
    )
    grade.deduct(
        10.0,
        "no subculture recorded for a growing line",
        when=line.alive and int(str(summary["subcultures"])) == 0 and line.status != "initiated",
    )
    grade.deduct(
        40.0, f"line lost: {line.loss_reason}", when=line.status in ("contaminated", "discarded")
    )
    grade.deduct(5.0, "no operator named on the line", when=not line.operator)
    return grade.payload("line_code", line.code)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every living line graded, worst first."""
    live = (line for line in invitro.list_lines(store, limit=10000) if line.alive)
    return guidance.portfolio(store, live, line_quality, today)


def discard_preview(store: Store, line_id: int) -> dict[str, object]:
    """What discarding a line would strand, before recording it."""
    line = invitro.get_line(store, line_id)
    siblings = [
        row
        for row in invitro.accession_lines(store, line.accession_id)
        if row["id"] != line_id
        and row["status"] in ("initiated", "multiplying", "rooting", "acclimatising", "established")
    ]
    return {
        "line_code": line.code,
        "status": line.status,
        "vessels_held": line.vessel_count,
        "other_living_lines": len(siblings),
        "reading": (
            "other living lines remain for this accession"
            if siblings
            else "this is the accession's only living line; discard uninsures it"
        ),
    }


def initiation_preview(store: Store, accession_id: int) -> dict[str, object]:
    """Whether starting a line adds insurance or duplicates it."""
    briefing = accession_briefing(store, accession_id)
    coverage = invitro_reports.living_coverage(store)
    return {
        "accession_id": accession_id,
        "living_lines": briefing["living_lines"],
        "collection_coverage_percent": coverage["coverage_percent"],
        "reading": (
            "already insured by a living line"
            if int(str(briefing["living_lines"]))
            else "uncovered; initiation adds real insurance"
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the in-vitro reports."""
    return {
        "subculture_grace_days": declarations.INVITRO_SUBCULTURE_OVERDUE_DAYS,
        "thresholds": {
            "overdue": "past last transfer plus the line interval",
            "critical": "overdue beyond the grace days constant",
            "ageing": "alive 180+ days without establishing",
            "coverage": "recalcitrant or intermediate accessions with a living line",
        },
        "notes": [
            "Vessel counts are counted at transfer, never estimated.",
            "Contamination is recorded where seen, by medium and explant.",
            "Established requires counted survival in soil.",
            "Slow growth stretches the recorded interval, not the rota.",
            "A lost line stays on record; rescue is a new line.",
            "Multiplication forecasts assume recent rates hold.",
            "Coverage counts established lines as insurance, not only growing ones.",
            "Operator records exist for training, and are read that way.",
            "Ageing lines are reviewed for protocol change or honest discard.",
            "Survival by location compares hardening conditions, not staff.",
            "Contamination by explant separates tissue risk from medium risk.",
            "Bench lists are dated because undated lists outlive their truth.",
            "Quality grades rank attention, not scientific value.",
            "Coverage gaps are named accessions, not only percentages.",
            "Forecasts state their basis so projections can be challenged.",
            "Loss reasons are reviewed for patterns every season.",
            "Established lines remain in coverage counts as insurance.",
            "Operator naming supports training and audit alike.",
            "Interval adherence measures the rota, not the tissue.",
            "Previews precede consequential discards and initiations.",
            "Briefings translate counts into the next bench action.",
            "Guidance phases follow the material through the lab.",
            "Glossary order is teaching order for new technicians.",
            "Frequently asked questions are reviewed when protocols change.",
            "Method thresholds live in declarations, stated once.",
            "Reports exit nonzero while attention is required.",
            "Exports cite batches and counts, not only accession names.",
            "History preserves why lines were started and lost.",
            "Analysis separates recipe effects from accession effects.",
            "Due dates anchor to the last subculture, or to initiation "
            "before the first transfer, plus the interval recorded on the "
            "line.",
            "Quality deductions stack: critical overdue, contamination at "
            "four points per vessel to a cap, and lost lines each reduce "
            "the grade independently.",
            "A line with no operator named loses quality points, because "
            "unattributed bench work cannot be trained or audited.",
            "Multiplication forecasts compound recent mean rates over "
            "future rounds, so a rate below one forecasts a shrinking line, "
            "not growth.",
            "Survival by location compares hardening conditions between "
            "benches and glasshouses, and is read alongside batch sizes, "
            "not alone.",
            "Coverage denominators include intermediate as well as "
            "recalcitrant accessions, because both are poorly served by dry "
            "vault storage.",
            "Established lines count toward coverage only while their "
            "plants live; a historical batch is not present insurance.",
            "Discard previews name sibling living lines first, so "
            "uninsuring an accession is a decision taken with its cost "
            "stated.",
            "Initiation previews check existing living lines before bench "
            "space is spent duplicating insurance another line already "
            "provides.",
            "Contamination totals accumulate across a line's whole history, "
            "so early losses remain visible after later clean transfers.",
        ],
    }


__all__ = [
    "accession_briefing",
    "checklist",
    "discard_preview",
    "frequently_asked",
    "glossary",
    "initiation_preview",
    "line_briefing",
    "line_quality",
    "method_notes",
    "portfolio_quality",
]
