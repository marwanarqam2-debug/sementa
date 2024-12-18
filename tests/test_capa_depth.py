"""CAPA reports, depth, guidance, and the capa CLI group end to end."""

import pytest

from sementa import capa, capa_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_capa import close_finding, make_finding, make_started


def seed_programme(store: Store) -> dict[str, int]:
    """Two audits, storage repeating, one critical overdue, one verified."""
    first = make_started(store)  # conducted 2022-05-18, storage
    critical = make_finding(
        store, first, code="FND-CRIT", severity="critical", due_date="2026-05-25"
    )
    minor = make_finding(
        store, first, code="FND-MIN", severity="minor", due_date="2026-06-10", owner="J. Lind"
    )
    second = make_started(store, code="QA-2026-02", audit_type="external", scope_area="viability")
    repeat = make_finding(store, second, code="FND-REP", severity="major", area="storage")
    done = make_finding(store, second, code="FND-DONE", severity="minor", area="viability")
    close_finding(store, done)
    capa.complete_audit(store, second, outcome="conditional")
    return {
        "first": first,
        "second": second,
        "critical": critical,
        "minor": minor,
        "repeat": repeat,
    }


def test_overdue_and_due_soon(store: Store) -> None:
    seed_programme(store)
    overdue = capa_reports.overdue_findings(store)
    assert [row["code"] for row in overdue] == ["FND-CRIT"]
    assert overdue[0]["days_overdue"] == 7  # due 05-25, today 06-01
    soon = capa_reports.due_soon_queue(store)
    assert [row["code"] for row in soon] == ["FND-MIN"]  # due in 9 days
    assert capa_reports.due_soon_queue(store, within_days=3) == []
    with pytest.raises(ValidationError, match="within_days"):
        capa_reports.due_soon_queue(store, within_days=-1)
