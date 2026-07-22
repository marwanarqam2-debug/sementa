"""Economics overview commands answer on an empty register."""

import pytest

from conftest import run_json

GROUPS = ("fleet", "substrate", "certification", "soil", "blending", "energy")


@pytest.mark.parametrize("group", GROUPS)
def test_economics_overview_empty(db, capsys, group: str) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(db, capsys, group, "economics")
    assert code == 0
    assert isinstance(payload, dict)
    assert payload


def test_nursery_dashboard_empty(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(db, capsys, "nursery", "dashboard")
    assert code in (0, 1)
    assert isinstance(payload, dict)


def test_analytics_errors_empty(db, capsys) -> None:  # type: ignore[no-untyped-def]
    from sementa import error_tracking

    error_tracking.default_tracker().reset()
    code, payload = run_json(db, capsys, "analytics", "errors")
    assert code == 0
    assert payload["total"] == 0
