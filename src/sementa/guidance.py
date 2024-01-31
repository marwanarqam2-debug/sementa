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
