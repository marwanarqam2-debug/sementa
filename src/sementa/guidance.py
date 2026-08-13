"""Shared guidance payloads: checklists, glossaries, and FAQs.

Several domains serve bench discipline as data -- climate
screening, grant budgets -- and the payload shapes are identical
even though the words differ. Stating the shapes once here keeps
the domain modules about their words, and stops near-duplicate
accessor functions accumulating per domain.

Domains keep their words; this module keeps the shapes:

- checklist_payload numbers steps from one, in declared order.
- guidance_payload refuses unknown topics with the valid list.
- glossary_payload preserves declaration order for teaching.
- faq_payload preserves question order for reading flow.
- Store arguments stay in domain accessors for CLI uniformity,
  even though guidance itself needs no database.
- New domains should reuse these payloads before inventing
  another checklist or glossary shape.
- render_csv writes headers even for empty row sets, so partners
  can template their imports against the export shape.
- audit_grade bands are shared so quality scores read the same
  across budget and federation reviews.
- Guidance payloads are plain dicts for CLI JSON rendering.
- Unknown topics refuse with the valid list, never a bare error.
- Declaration order is teaching order; do not sort glossaries.
"""

import datetime
from collections.abc import Callable, Iterable
from typing import Protocol

from sementa.errors import ValidationError


def checklist_payload(phase: str, checklists: dict[str, tuple[str, ...]]) -> dict[str, object]:
    """Ordered checklist for one phase, refusing unknown phases."""
    if phase not in checklists:
        raise ValidationError(f"phase must be one of {', '.join(sorted(checklists))}: {phase!r}")
    return {
        "phase": phase,
        "steps": [
            {"step": number, "instruction": instruction}
            for number, instruction in enumerate(checklists[phase], start=1)
        ],
        "step_count": len(checklists[phase]),
    }


def guidance_payload(
    key_name: str, key: str, table: dict[str, tuple[str, ...]]
) -> dict[str, object]:
    """Instruction list for one named topic, refusing unknown topics."""
    if key not in table:
        raise ValidationError(f"{key_name} must be one of {', '.join(sorted(table))}: {key!r}")
    return {key_name: key, "instructions": list(table[key])}


def glossary_payload(terms: dict[str, str]) -> dict[str, object]:
    """Term/meaning pairs in declaration order."""
    return {"terms": [{"term": term, "meaning": meaning} for term, meaning in terms.items()]}


def faq_payload(questions: tuple[tuple[str, str], ...]) -> dict[str, object]:
    """Question/answer pairs in declaration order."""
    return {
        "questions": [{"question": question, "answer": answer} for question, answer in questions]
    }


def render_csv(columns: list[str], rows: list[dict[str, object]] | list[dict[str, str]]) -> str:
    """Flat CSV rendering shared by domain export modules."""
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({column: row.get(column, "") for column in columns})
    return buffer.getvalue()


def audit_grade(score: float) -> str:
    """Audit-readiness grade bands shared by quality modules."""
    return (
        "audit_ready"
        if score >= 90.0
        else "minor_cleanup"
        if score >= 75.0
        else "needs_work"
        if score >= 55.0
        else "audit_risk"
    )


def quality_payload(
    code_key: str, code: str, score: float, findings: list[str], **extra: object
) -> dict[str, object]:
    """The audit-readiness payload every quality module returns.

    Score clamping, the empty-findings sentence, and grade banding
    were restated per domain (budget, catalogue, federation,
    molecular) and could drift; the shape lives here once and the
    domains keep only their deductions and findings.
    """
    clamped = round(max(score, 0.0), 1)
    return {
        code_key: code,
        "grade": audit_grade(clamped),
        "score": clamped,
        "findings": findings or ["no audit hygiene findings"],
        **extra,
    }


def worst_first(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Quality rows ranked worst score first, the portfolio order."""
    return sorted(rows, key=lambda row: float(str(row["score"])))


def accessors(
    checklists: dict[str, tuple[str, ...]],
    glossary_terms: dict[str, str],
    questions: tuple[tuple[str, str], ...],
) -> tuple[
    Callable[[object, str], dict[str, object]],
    Callable[[object], dict[str, object]],
    Callable[[object], dict[str, object]],
]:
    """The checklist/glossary/FAQ accessor trio every domain serves.

    Five domains restated these three one-line wrappers with only
    their words differing; the words stay in the domain modules as
    data and the wrappers are built here once. The store argument
    is accepted for CLI uniformity and ignored, as guidance needs
    no database.
    """

    def checklist(store: object, phase: str) -> dict[str, object]:
        return checklist_payload(phase, checklists)

    def glossary(store: object) -> dict[str, object]:
        return glossary_payload(glossary_terms)

    def frequently_asked(store: object) -> dict[str, object]:
        return faq_payload(questions)

    return checklist, glossary, frequently_asked


class _Identified(Protocol):
    @property
    def id(self) -> int: ...


def portfolio(
    store: object,
    records: Iterable[_Identified],
    quality: Callable[..., dict[str, object]],
    today: object = None,
) -> list[dict[str, object]]:
    """Grade every record in a portfolio, worst first.

    Each domain lists its live records its own way; grading them
    and ranking worst-first is the shared shape, stated once here
    instead of as a list comprehension per quality module.
    """
    rows = [quality(store, record.id, today=today) for record in records]
    return worst_first(rows)


class Deductions:
    """One quality grade's deduction ladder, stated as data rows.

    Every quality module used to restate the same three-line step
    per finding -- test, subtract, append -- so a grade with six
    findings carried eighteen lines of plumbing around six
    decisions. Here each decision is one ``deduct`` row: points,
    the finding wording, and the condition that earns it. The
    score starts at 100 unless the domain starts from evidence
    (interchange starts from mean completeness); ``note`` records
    a finding that costs nothing, and ``payload`` renders through
    quality_payload so clamping and grade bands stay shared.
    Finding strings are built eagerly by the caller, so rows must
    only name values already computed -- which is also what keeps
    each deduction's evidence visible beside its points.
    """

    def __init__(self, start: float = 100.0) -> None:
        self.score = start
        self.findings: list[str] = []

    def deduct(self, points: float, finding: str, *, when: bool = True) -> None:
        """Subtract points and record the finding, when it applies."""
        if when:
            self.score -= points
            self.findings.append(finding)

    def deduct_all(self, rows: Iterable[tuple[float, str, bool]]) -> None:
        """Apply a whole ladder stated as (points, finding, when) rows."""
        for points, finding, when in rows:
            self.deduct(points, finding, when=when)

    def note(self, finding: str, *, when: bool = True) -> None:
        """Record a finding that carries no deduction."""
        if when:
            self.findings.append(finding)

    def payload(self, code_key: str, code: str, **extra: object) -> dict[str, object]:
        """The shared quality payload for this ladder."""
        return quality_payload(code_key, code, self.score, self.findings, **extra)


def number_of(value: object) -> float:
    """Numeric payload entry as float; None reads as zero.

    Sorting report rows by a money or percent entry used to
    need a type ignore per site because entries are object.
    A stated number converts; an absent one (None) is zero
    for ordering; anything else is a programming error.
    """
    if value is None:
        return 0.0
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError(f"expected a numeric payload entry, got {type(value).__name__}")
    return float(value)


def joined(value: object, separator: str = ", ") -> str:
    """Text payload entries joined, checked element by element."""
    if not isinstance(value, list | tuple):
        raise TypeError(f"expected a list payload entry, got {type(value).__name__}")
    parts: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise TypeError(f"expected text payload entries, got {type(item).__name__}")
        parts.append(item)
    return separator.join(parts)


def first_row(value: object) -> dict[str, object]:
    """First row of a list-of-rows payload entry, checked."""
    if not isinstance(value, list) or not value:
        raise TypeError("expected a non-empty list payload entry")
    row = value[0]
    if not isinstance(row, dict):
        raise TypeError(f"expected row payload entries, got {type(row).__name__}")
    return row


class _LotLike(Protocol):
    """The lot attributes lot_facts reads, stated structurally."""

    @property
    def id(self) -> int: ...
    @property
    def code(self) -> str: ...
    @property
    def status(self) -> str: ...
    @property
    def quantity_seeds(self) -> int: ...


class _AccessionLike(Protocol):
    """The accession attribute lot_facts reads."""

    @property
    def number(self) -> str: ...


class _CompartmentLike(Protocol):
    """The compartment attributes compartment_facts reads."""

    @property
    def id(self) -> int: ...
    @property
    def code(self) -> str: ...
    @property
    def climate_zone(self) -> str: ...
    @property
    def status(self) -> str: ...
    @property
    def bench_count(self) -> int: ...


def count_of(value: object) -> int:
    """Length of a report payload entry, checked not assumed.

    Report dicts are dict[str, object], so len() on an entry
    needs a type ignore at every call site. Stating the check
    once here keeps those sites honest: a non-sized entry is a
    programming error and raises instead of counting wrong.
    """
    if isinstance(value, list | tuple | dict | str):
        return len(value)
    raise TypeError(f"expected a sized payload entry, got {type(value).__name__}")


def lot_facts(lot: _LotLike, accession: _AccessionLike) -> dict[str, object]:
    """The lot identity block lot-scoped reports open with.

    Fulfilment availability and treatment history both answer
    "which lot, whose accession, how much seed" before their own
    numbers; stating the block once keeps the key names identical
    across reports a curator reads side by side.
    """
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "lot_status": lot.status,
        "accession_number": accession.number,
        "quantity_seeds": lot.quantity_seeds,
    }


def compartment_facts(compartment: _CompartmentLike) -> dict[str, object]:
    """The compartment identity block glasshouse reports open with."""
    return {
        "compartment_id": compartment.id,
        "compartment_code": compartment.code,
        "climate_zone": compartment.climate_zone,
        "compartment_status": compartment.status,
        "bench_count": compartment.bench_count,
    }


def timeline_event(when: object, event: str, detail: str) -> dict[str, object]:
    """One dated history event: date, kind, and the human detail.

    History modules (budget, catalogue, federation) each built
    this dict five lines at a time per event; the shape is stated
    once here so a timeline row reads the same in every register.
    Dates arrive as date objects or ISO strings and render ISO.
    """
    rendered = when.isoformat() if hasattr(when, "isoformat") else str(when)
    return {"date": rendered, "event": event, "detail": detail}


def chronological(
    events: list[dict[str, object]], *, stamp_key: str = "", stamp: str = ""
) -> list[dict[str, object]]:
    """Timeline events sorted by date then kind, optionally stamped.

    Budget and federation timelines stamp every row with the
    owning record's code so a merged printout stays attributable;
    catalogue rows stand alone. Sorting and stamping live here so
    no history module restates the key lambda.
    """
    events.sort(key=lambda row: (str(row["date"]), str(row["event"])))
    if stamp_key:
        for event in events:
            event[stamp_key] = stamp
    return events


def yearly_counts(
    *series: tuple[str, Iterable[int]],
) -> list[dict[str, object]]:
    """Per-year tallies for named series of years, oldest first.

    Portfolio histories count several dated series into one
    by-year table (grants started/closed, nodes/packages/
    conflicts); the defaultdict scaffolding was restated per
    domain. Each series is a field name and the years its records
    fall in; years with no events in any series are absent, as
    before, because a gap year is read from its absence.
    """
    by_year: dict[int, dict[str, int]] = {}
    for field, years in series:
        for year in years:
            row = by_year.setdefault(year, {name: 0 for name, _ in series})
            row[field] += 1
    return [{"year": year, **by_year[year]} for year in sorted(by_year)]


def worked_scenario(
    title: str,
    facts: str,
    gate: str,
    verdict: str,
    answer: str,
    blockers: list[str],
    preview: str | None,
) -> dict[str, object]:
    """One worked judgement, blockers empty when the gate passes.

    Every domain's training scenarios share this shape so a reader
    who learned one domain's judgements can read another's; the
    facts, gate, and answer stay domain words.
    """
    return {
        "title": title,
        "facts": facts,
        "gate": gate,
        "verdict": verdict,
        "answer": answer,
        "blockers": blockers,
        "preview": preview,
    }


TimelineEvent = tuple[datetime.date, int, dict[str, object]]


def dated_event(
    events: list[TimelineEvent],
    when: datetime.date | None,
    kind: str,
    code: str,
    detail: str,
) -> None:
    """Append one dated fact; undated facts stay out of timelines."""
    if when is None:
        return
    events.append(
        (
            when,
            len(events),
            {"date": when.isoformat(), "event": kind, "code": code, "detail": detail},
        )
    )


def dated_timeline(events: list[TimelineEvent]) -> list[dict[str, object]]:
    """Dated facts oldest first, recording order breaking ties."""
    return [event for _when, _seq, event in sorted(events, key=lambda item: (item[0], item[1]))]
