"""Imaging depth: briefings, session quality, and previews.

Reports count; this module judges. The briefing translates the
queues into sentences a collection manager can repeat in a
meeting -- how much of the live collection carries accepted
imaging evidence, where damage is waiting on a waiver decision,
which sittings have gone stale. Quality grading scores open
sessions on the things that make their evidence hard to defend:
age without capture, pictures without measurements, required
traits still missing, damage over the ceiling, variation nobody
has looked at, samples too thin to generalise from. Previews
rehearse the two consequential moves -- planning over a lot and
accepting a session -- naming blockers before anything is
written, so the argument happens while changing course is free.

Grading principles, stated once so scores stay arguable:

- Only open sessions are graded. An accepted session is evidence
  already cited; a rejected one is a lesson already recorded.
  Scoring either would teach staff to polish history instead of
  finishing live work.
- Every deduction names its remedy. A missing trait costs points
  until it is measured; a stale capture costs until it is
  analysed or rejected honestly. A grade without a next action
  is decoration, and this module tries not to decorate.
- Uniformity flags deduct, but modestly, and cap out. Wide
  variation may be the accession telling the truth about itself;
  the deduction buys a look and a note, not a narrower packet.
- Damage over the ceiling deducts because a decision is owed --
  waiver, cleaning, or rejection of the reading -- not because
  damaged seed is a recording failure. The finding is honest;
  leaving it undecided is the part quality grading punishes.
- Previews share their blockers with the operations they
  rehearse. A preview that says ready while acceptance refuses
  is a bug in one of them, never a difference of opinion.
"""

import datetime

from sementa import (
    declarations,
    guidance,
    imaging,
    imaging_guidance,
    imaging_reports,
    validation,
)
from sementa.lots import get_lot
from sementa.store import Store

# Bench guidance lives in imaging_guidance so this module stays
# about judgement; accessors re-exported here because the CLI
# asks the depth module for its reading material.
checklist = imaging_guidance.checklist
glossary = imaging_guidance.glossary
frequently_asked = imaging_guidance.frequently_asked


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The imaging programme as managers read it, queues named.

    Coverage leads, because accepted evidence over live lots is
    the programme's product; the queues follow in the order they
    need people -- stale sittings losing their context, damage
    awaiting a waiver decision, variation awaiting a look.
    """
    as_of = validation.resolve_today(today)
    coverage = imaging_reports.lot_imaging_coverage(store, limit=5)
    stale = imaging_reports.stale_sessions(store, today=as_of)
    damage = [row for row in imaging_reports.damage_queue(store) if row["status"] == "analysed"]
    flags = [row for row in imaging_reports.uniformity_flags(store) if row["status"] != "accepted"]
    readings: list[str] = []
    percent = coverage["accepted_coverage_percent"]
    if percent is None:
        readings.append("no live lots to image; coverage has no denominator yet")
    else:
        readings.append(
            f"{coverage['lots_with_accepted_session']} of {coverage['live_lots']}"
            f" live lots carry accepted imaging evidence ({percent}%)"
        )
    if stale:
        readings.append(
            f"{len(stale)} planned or captured session(s) stale past"
            f" {declarations.IMAGING_STALE_DAYS} days; capture, analyse, or reject them"
        )
    if damage:
        readings.append(
            f"{len(damage)} analysed session(s) over the"
            f" {declarations.IMAGING_DAMAGE_CEILING_PERCENT:.0f}% damage ceiling"
            " await a waiver decision"
        )
    if flags:
        readings.append(f"{len(flags)} open trait(s) flagged non-uniform await a look")
    if not stale and not damage and not flags:
        readings.append("no stale sittings, damage decisions, or uniformity flags outstanding")
    return {
        "as_of": as_of.isoformat(),
        "sessions_by_status": store.grouped_counts("imaging_sessions", "status"),
        "coverage": imaging_reports.coverage_summary(coverage),
        "never_imaged_head": coverage["never_imaged"],
        "awaiting_acceptance_head": coverage["awaiting_acceptance"],
        "stale_sessions": stale,
        "damage_decisions": damage,
        "uniformity_flags": flags,
        "readings": readings,
    }


def session_quality(
    store: Store, session_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one open session, with reasons.

    Deductions follow evidence logic: a sitting ageing without
    capture or analysis is losing the context that makes its
    numbers believable; missing required traits are acceptance
    blockers wearing a score; damage over the ceiling is a
    decision owed; flagged variation is a look owed; a thin
    sample is confidence the means have not earned.
    """
    as_of = validation.resolve_today(today)
    session = imaging.get_session(store, session_id)
    summary = imaging.session_summary(store, session_id)
    if not session.is_open:
        return guidance.quality_payload(
            "session_code", session.code, 100.0, [], status=session.status
        )
    grade = guidance.Deductions()
    age = (as_of - session.session_date).days
    stale = age > declarations.IMAGING_STALE_DAYS
    grade.deduct_all(
        (
            (
                30.0,
                f"{age} days old and still {session.status}; context is going stale",
                session.status in ("planned", "captured") and stale,
            ),
            (
                10.0,
                f"analysed {age} days ago with no verdict recorded",
                session.status == "analysed" and stale,
            ),
        )
    )
    measurements = imaging.list_measurements(store, session_id)
    grade.deduct(
        25.0,
        "pictures captured but no trait measured yet",
        when=session.status == "captured" and not measurements,
    )
    missing = summary["missing_required_traits"]
    missing_list = missing if isinstance(missing, list) else []
    grade.deduct(
        min(30.0, 10.0 * len(missing_list)),
        f"required trait(s) missing: {', '.join(str(t) for t in missing_list)}",
        when=session.status in ("captured", "analysed") and bool(missing_list),
    )
    damage = summary["damage_mean_percent"]
    damage_value = damage if isinstance(damage, float) else 0.0
    grade.deduct(
        20.0,
        f"mean damage {damage_value:.1f}% over the"
        f" {declarations.IMAGING_DAMAGE_CEILING_PERCENT:.0f}% ceiling;"
        " waiver, cleaning, or a re-read is owed",
        when=isinstance(damage, float) and damage > declarations.IMAGING_DAMAGE_CEILING_PERCENT,
    )
    flagged = summary["uniformity_flagged_traits"]
    flagged_list = flagged if isinstance(flagged, list) else []
    grade.deduct_all(
        (
            (
                min(20.0, 10.0 * len(flagged_list)),
                f"non-uniform trait(s) unexamined: {', '.join(str(t) for t in flagged_list)}",
                bool(flagged_list),
            ),
            (
                10.0,
                f"only {session.seeds_imaged} seeds imaged; means rest on a thin sample",
                session.seeds_imaged < declarations.IMAGING_SMALL_SAMPLE_SEEDS,
            ),
        )
    )
    thin = [
        row.trait
        for row in measurements
        if row.sample_count < declarations.IMAGING_SMALL_SAMPLE_SEEDS
        and row.trait in declarations.IMAGING_REQUIRED_TRAITS
    ]
    grade.deduct(5.0, f"required trait(s) read from few seeds: {', '.join(thin)}", when=bool(thin))
    return grade.payload(
        "session_code",
        session.code,
        status=session.status,
        purpose=session.purpose,
        age_days=age,
        lot_code=summary["lot_code"],
        accession_number=summary["accession_number"],
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every open session graded, worst first: the bench call list.

    Worst-first because bench time is finite and stale captures
    lose their operators while tidy recent plans wait safely.
    """
    return guidance.portfolio(
        store,
        [s for s in imaging.list_sessions(store, limit=10000) if s.is_open],
        session_quality,
        today=today,
    )


def accept_preview(store: Store, session_id: int, *, waiver_reason: str = "") -> dict[str, object]:
    """Whether acceptance would land, and what stands in its way.

    The blockers come from the same helper acceptance itself
    consults, waiver included, so previewing with the waiver
    text you intend to record answers the exact question the
    real command will ask. Uniformity flags ride along as
    warnings: they never block, but accepting without having
    seen them is how mixed packets get blessed.
    """
    session = imaging.get_session(store, session_id)
    summary = imaging.session_summary(store, session_id)
    blockers = imaging.acceptance_blockers(store, session_id, waiver_reason=waiver_reason)
    damage = summary["damage_mean_percent"]
    waiver_needed = bool(
        isinstance(damage, float) and damage > declarations.IMAGING_DAMAGE_CEILING_PERCENT
    )
    return {
        "session_code": session.code,
        "status": session.status,
        "lot_code": summary["lot_code"],
        "accession_number": summary["accession_number"],
        "missing_required_traits": summary["missing_required_traits"],
        "damage_mean_percent": damage,
        "damage_ceiling_percent": declarations.IMAGING_DAMAGE_CEILING_PERCENT,
        "waiver_needed": waiver_needed,
        "waiver_supplied": bool(waiver_reason.strip()),
        "uniformity_flagged_traits": summary["uniformity_flagged_traits"],
        "blockers": blockers,
        "would_accept": not blockers,
        "reading": (
            "acceptance would land as previewed"
            if not blockers
            else "acceptance would refuse: " + "; ".join(blockers)
        ),
    }


def plan_preview(
    store: Store, *, lot_id: int, seeds_imaged: int, purpose: str = "sizing"
) -> dict[str, object]:
    """Whether a sitting of this size fits the lot, writing nothing.

    Beyond the hard caps -- at least one seed, no more than the
    lot holds, no discarded seed -- the preview warns about the
    soft facts planning should weigh: an open session already
    over this packet, a sample thin enough to grade down, and
    how much of the lot the sample represents.
    """
    lot = get_lot(store, lot_id)
    checked_purpose = validation.require_choice("purpose", purpose, declarations.IMAGING_PURPOSES)
    blockers: list[str] = []
    warnings: list[str] = []
    if lot.status == "discarded":
        blockers.append(f"lot {lot.code} is discarded and cannot be imaged")
    if seeds_imaged < 1:
        blockers.append("seeds_imaged must be at least 1")
    elif seeds_imaged > lot.quantity_seeds:
        blockers.append(f"seeds_imaged {seeds_imaged} exceeds lot quantity {lot.quantity_seeds}")
    if 1 <= seeds_imaged < declarations.IMAGING_SMALL_SAMPLE_SEEDS:
        warnings.append(
            f"sample under {declarations.IMAGING_SMALL_SAMPLE_SEEDS} seeds;"
            " means will carry a thin-sample finding"
        )
    open_sessions = [
        session.code
        for session in imaging.list_sessions(store, lot_id=lot_id, limit=10000)
        if session.is_open
    ]
    if open_sessions:
        warnings.append(f"open session(s) already over this lot: {', '.join(open_sessions)}")
    return {
        "lot_code": lot.code,
        "lot_status": lot.status,
        "quantity_seeds": lot.quantity_seeds,
        "purpose": checked_purpose,
        "seeds_imaged": seeds_imaged,
        "share_of_lot_percent": validation.percent(seeds_imaged, lot.quantity_seeds),
        "open_sessions": open_sessions,
        "blockers": blockers,
        "warnings": warnings,
        "would_plan": not blockers,
        "reading": (
            "plan would land as previewed"
            if not blockers
            else "plan would refuse: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the imaging reports.

    The contract between the numbers and their readers: what
    acceptance demands, what the flags mean, which sessions each
    report counts, stated in words a breeder or auditor could be
    shown without opening the code.
    """
    return {
        "required_traits": list(declarations.IMAGING_REQUIRED_TRAITS),
        "damage_ceiling_percent": declarations.IMAGING_DAMAGE_CEILING_PERCENT,
        "cv_flag_percent": declarations.IMAGING_CV_FLAG_PERCENT,
        "stale_days": declarations.IMAGING_STALE_DAYS,
        "small_sample_seeds": declarations.IMAGING_SMALL_SAMPLE_SEEDS,
        "trait_ranges": {
            trait: {
                "minimum": bounds[0],
                "maximum": bounds[1],
                "unit": declarations.IMAGING_TRAIT_UNITS[trait],
            }
            for trait, bounds in declarations.IMAGING_TRAIT_RANGES.items()
        },
        "thresholds": {
            "acceptance": "analysed, length+width+damage present, damage at"
            " or under the ceiling or waived with a reason",
            "uniformity_flag": "coefficient of variation past"
            f" {declarations.IMAGING_CV_FLAG_PERCENT:.0f}% of the mean",
            "stale_session": "planned or captured past"
            f" {declarations.IMAGING_STALE_DAYS} days from the session date",
            "coverage": "live lots with an accepted session over all live lots",
            "trait_means": "accepted sessions only, weighted by sample count",
        },
        "notes": [
            "Imaging describes how seed looks; germination says whether it lives.",
            "The checksum pins measurements to one identifiable image set.",
            "Device names are text; retired registered equipment still refuses.",
            "Sample counts are per trait, because segmentation attrition is real.",
            "Re-measurement replaces openly while captured or analysed.",
            "Accepted numbers freeze; better analysis is a new session.",
            "Rejection is for untrustworthy pictures, never for unwelcome findings.",
            "A waiver is signed in the notes beside the damage figure it excuses.",
            "Uniformity flags ask for a look; landraces are allowed to vary.",
            "A zero damage mean has no coefficient of variation, and needs none.",
            "Coverage denominators count live lots that can still be sampled.",
            "Awaiting acceptance is a verdict backlog, not coverage.",
            "Accession trait means weight by seeds measured, not by sittings.",
            "Damage queues include captured sessions so cleaning need not wait.",
            "Throughput reads seeds beside sessions, since sittings differ in size.",
            "Operator tables inform training; identification work is slow by nature.",
            "Stale plans describe lots that may have changed underneath them.",
            "Purpose mix shows what the camera is actually for in this bank.",
            "Quality grades open sessions; closed ones are evidence or lessons.",
            "Every quality deduction names the action that restores the points.",
            "Previews share blockers with the operations they rehearse.",
            "Thin samples may be accepted, but their means travel with a warning.",
            "Width above length usually means swapped axes, not unusual seed.",
            "Colour drift may be ageing seed or a fading reference card.",
            "The sample returns to its packet; imaging borrows, never consumes.",
            "Session dates never sit in the future; plans record today's sitting.",
            "Lock white balance and exposure; automatic settings break colour runs.",
            "Pixels per millimetre come from a stage micrometer, not the lens label.",
            "Glare on glossy coats is a setup fault, never a trait reading.",
            "Cold seed equilibrates sealed before it meets the tray.",
            "Two humps in a size histogram mean mixture until proved otherwise.",
            "Image area beside thousand-seed weight exposes hollow seed.",
            "Edge seed follows one stated rule across every trait.",
            "Awns count in length only where the species rule says so.",
            "Reference lots re-imaged per device expose calibration drift.",
            "Blind second-operator checks measure repeatability, not loyalty.",
            "Zero foreign seed in a frame bounds purity by sample size; it "
            "never certifies a lot absolutely pure.",
            "A duplicate checksum is reused evidence, and reused evidence "
            "is a rejected session, however tidy it looks.",
            "Threshold choice is a measurement decision: record the method, "
            "or area means cannot be reproduced.",
            "Lens distortion taxes edge seed silently; grids and corner "
            "checks collect that tax before acceptance.",
            "Median and interquartile range keep a few merged or damaged "
            "seeds from impersonating the whole lot.",
            "Software upgrades are instrument changes; reference sets "
            "re-measured across versions prove comparability.",
            "Static charge selects tiny seed before the operator can, "
            "biasing samples that look carefully drawn.",
            "Control charts turn calibration drift from a surprise into a "
            "trend somebody was watching all along.",
            "Accepted evidence needs two homes for its files; one bench "
            "disk is a single point of loss.",
            "Detection limits stated in words stop small samples sounding "
            "more certain than their seed count allows.",
        ],
    }


__all__ = [
    "accept_preview",
    "briefing",
    "checklist",
    "frequently_asked",
    "glossary",
    "method_notes",
    "plan_preview",
    "portfolio_quality",
    "session_quality",
]
