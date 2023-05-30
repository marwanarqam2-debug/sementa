"""Task generation candidates: every due list, one shape.

Split from scheduling at the collection seam: this module knows
where due work comes from (retests, regeneration, renewals,
overdue counts, processing batches) and normalises each entry to
a TaskCandidate with a dedupe key; scheduling owns the task
lifecycle that materialises and works them.
"""

import dataclasses
import datetime

from sementa import (
    agreements,
    equipment,
    health_reports,
    inventory_variance,
    permits,
    processing,
    reports,
    risk,
    safety,
    viability_stats,
)
from sementa.store import Store


@dataclasses.dataclass(frozen=True)
class TaskCandidate:
    kind: str
    title: str
    entity_kind: str
    entity_id: int | None
    due_date: datetime.date
    priority: str = ""
    dedupe_suffix: str = ""

    @property
    def dedupe_key(self) -> str:
        base = f"{self.kind}:{self.entity_id}:{self.due_date.isoformat()}"
        return f"{base}:{self.dedupe_suffix}" if self.dedupe_suffix else base


def task_candidates(store: Store, today: datetime.date, horizon_days: int) -> list[TaskCandidate]:
    rows: list[tuple[str, str, str, int, datetime.date, str]] = []
    for entry in viability_stats.lots_due_for_retest(store, today=today):
        rows.append(
            (
                "viability_retest",
                f"Viability retest {entry.lot_code} ({entry.accession_number})",
                "seed_lot",
                entry.lot_id,
                entry.due_date or today,
                "high" if entry.due_date is None else "",
            )
        )
    for row in reports.regeneration_candidates(store):
        rows.append(
            (
                "regeneration",
                f"Regenerate {row['accession_number']} ({', '.join(row['reasons'])})",  # type: ignore[arg-type]
                "accession",
                int(str(row["accession_id"])),
                today,
                "",
            )
        )
    for row in health_reports.retest_queue(store, today=today):
        tested = datetime.date.fromisoformat(str(row["test_date"]))
        rows.append(
            (
                "health_retest",
                f"Health retest {row['lot_code']} for {row['organism']}",
                "seed_lot",
                int(str(row["lot_id"])),
                tested + datetime.timedelta(days=30),
                "",
            )
        )
    for row in safety.overdue_verifications(store, today=today):
        rows.append(
            (
                "safety_verification",
                f"Verify safety deposit {row['code']} at {row['site_code']}",
                "safety_deposit",
                int(str(row["deposit_id"])),
                today,
                "",
            )
        )
    for row in agreements.expiring_agreements(store, within_days=horizon_days, today=today):
        rows.append(
            (
                "agreement_renewal",
                f"Renew agreement {row['code']} ({row['kind']})",
                "partner_agreement",
                int(str(row["agreement_id"])),
                datetime.date.fromisoformat(str(row["expiry_date"])),
                "",
            )
        )
    for row in permits.expiring_permits(store, within_days=horizon_days, today=today):
        rows.append(
            (
                "permit_renewal",
                f"Renew permit {row['code']} ({row['permit_type']})",
                "permit",
                int(str(row["permit_id"])),
                datetime.date.fromisoformat(str(row["expiry_date"])),
                "",
            )
        )
    for row in inventory_variance.overdue_audits(store, today=today):
        rows.append(
            (
                "inventory_count",
                f"Complete inventory count {row['audit_code']}",
                "inventory_audit",
                int(str(row["audit_id"])),
                datetime.date.fromisoformat(str(row["planned_date"])),
                "",
            )
        )
    candidates = [TaskCandidate(*row) for row in rows]
    for row in equipment.calibration_due(store, within_days=horizon_days, today=today):
        due = row["next_due_date"]
        candidates.append(
            TaskCandidate(
                "manual",
                f"Calibrate equipment {row['code']} ({row['kind']})",
                "none",
                None,
                datetime.date.fromisoformat(str(due)) if due else today,
                dedupe_suffix=f"calibration:{row['code']}",
            )
        )
    for row in risk.overdue_reviews(store, today=today):
        review = row["review_date"]
        candidates.append(
            TaskCandidate(
                "manual",
                f"Review risk {row['code']} ({row['band']}, score {row['score']})",
                "none",
                None,
                datetime.date.fromisoformat(str(review)) if review else today,
                dedupe_suffix=f"risk-review:{row['code']}",
            )
        )
    for row in processing.processing_queue(store, today=today):
        if row["overdue"]:
            candidates.append(
                TaskCandidate(
                    "manual",
                    f"Process batch {row['code']} ({row['step']})"
                    f" for {row['accession_number']}",
                    "accession",
                    int(str(row["accession_id"])),
                    datetime.date.fromisoformat(str(row["planned_date"])),
                    dedupe_suffix=f"processing:{row['code']}",
                )
            )
    return candidates
