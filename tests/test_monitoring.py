"""Storage monitoring: readings, excursion alerts, chamber health."""

import pytest

from conftest import TODAY, merged
from sementa.chambers import set_chamber_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.monitoring import (
    acknowledge_alert,
    chamber_health,
    classify,
    excursion_streaks,
    readings_for_chamber,
    record_reading,
    stale_chambers,
    unacknowledged_alerts,
)
from sementa.store import Store


def reading(store: Store, chamber_id: int, day: str, **overrides: object) -> int:
    fields: dict[str, object] = {
        "chamber_id": chamber_id,
        "recorded_date": day,
        "temperature_c": -18.0,
        "relative_humidity": 15.0,
        "recorded_by": "technician",
        "today": TODAY,
    }
    return record_reading(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def test_classification_bands() -> None:
    assert classify(-18.0, 15.0, -17.0, 18.0) == "ok"
    assert classify(-18.0, 15.0, -15.5, 15.0) == "warning"
    assert classify(-18.0, 15.0, -18.0, 26.0) == "critical"
    assert classify(4.0, 30.0, 10.0, 30.0) == "critical"


def test_reading_alert_acknowledge_flow(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    ok_id = reading(store, chamber_id, "2026-05-28")
    warm_id = reading(store, chamber_id, "2026-05-29", temperature_c=-11.0)
    assert [r.severity for r in readings_for_chamber(store, chamber_id)] == ["critical", "ok"]
    alerts = unacknowledged_alerts(store)
    assert alerts[0]["reading_id"] == warm_id
    assert alerts[0]["chamber_code"] == "BASE-1"
    assert alerts[0]["setpoint_temperature_c"] == -18.0
    with pytest.raises(RuleRefusedError, match="within setpoint"):
        acknowledge_alert(
            store,
            ok_id,
            acknowledged_date="2026-05-30",
            acknowledged_by="curator",
            action_taken="none",
            today=TODAY,
        )
    ack = acknowledge_alert(
        store,
        warm_id,
        acknowledged_date="2026-05-30",
        acknowledged_by="curator",
        action_taken="compressor serviced, temperature recovering",
        today=TODAY,
    )
    assert ack.action_taken.startswith("compressor")
    assert unacknowledged_alerts(store) == []
    with pytest.raises(ConflictError, match="already acknowledged"):
        acknowledge_alert(
            store,
            warm_id,
            acknowledged_date="2026-05-31",
            acknowledged_by="curator",
            action_taken="again",
            today=TODAY,
        )
    with pytest.raises(ConflictError, match="already has a reading"):
        reading(store, chamber_id, "2026-05-29")


def test_chamber_health_stale_and_streaks(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    assert stale_chambers(store, interval_days=7, today=TODAY)[0]["chamber_code"] == "BASE-1"
    reading(store, chamber_id, "2026-05-25", temperature_c=-15.0)  # warning
    reading(store, chamber_id, "2026-05-26", temperature_c=-14.0)  # warning
    reading(store, chamber_id, "2026-05-27")  # ok again
    reading(store, chamber_id, "2026-06-01", relative_humidity=32.0)  # critical RH
    health = chamber_health(store, chamber_id, days=90, today=TODAY)
    assert health["readings"] == 4
    assert health["in_spec_percent"] == 25.0
    assert health["warnings"] == 2 and health["criticals"] == 1
    assert health["latest_reading_date"] == "2026-06-01"
    assert health["days_since_latest"] == 0
    assert stale_chambers(store, interval_days=7, today=TODAY) == []
    streaks = excursion_streaks(store, chamber_id)
    assert streaks["longest_excursion_days"] == 2
    assert streaks["longest_excursion_start"] == "2026-05-25"
    assert streaks["current_excursion_days"] == 1
    assert [a["severity"] for a in unacknowledged_alerts(store, severity="critical")] == [
        "critical"
    ]


def test_reading_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    with pytest.raises(ValidationError, match="in the future"):
        reading(store, chamber_id, "2026-06-02")
    with pytest.raises(ValidationError, match="relative_humidity"):
        reading(store, chamber_id, "2026-05-20", relative_humidity=140.0)
    set_chamber_status(store, chamber_id, "maintenance")
    assert reading(store, chamber_id, "2026-05-20") > 0  # maintenance still monitored
