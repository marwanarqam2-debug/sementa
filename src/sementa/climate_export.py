"""Climate screening exports: breeder-ready tables of tolerance evidence.

Breeders work in spreadsheets and crossing plans, not in this
register. The export renders every scored run as one flat row --
accession, stress, intensity, index, band -- with the protocol
and control context a reader needs to judge the number, plus a
per-accession summary sheet shape for donor shortlists. Values
are rendered exactly as stored; interpretation stays in the
analysis reports.
"""

import csv
import io
from typing import cast

from sementa import climate, climate_analysis, declarations
from sementa.accessions import get_accession
from sementa.store import Store

_RUN_COLUMNS = (
    "accession_number",
    "stress_type",
    "protocol_code",
    "run_code",
    "environment",
    "applied_intensity",
    "intensity_unit",
    "replicates",
    "mean_score",
    "mean_control",
    "tolerance_index",
    "tolerance_band",
    "finished_date",
)


def scored_runs_csv(store: Store, *, stress_type: str | None = None) -> str:
    """Every scored run as CSV, oldest evidence first."""
    rows = store.query_dicts(
        "SELECT acc.number AS accession_number,"
        " protocol.stress_type AS stress_type,"
        " protocol.code AS protocol_code, run.code AS run_code,"
        " run.environment AS environment,"
        " run.applied_intensity AS applied_intensity,"
        " protocol.intensity_unit AS intensity_unit,"
        " run.replicate_count AS replicates,"
        " run.mean_score AS mean_score, run.mean_control AS mean_control,"
        " run.tolerance_index AS tolerance_index,"
        " run.finished_date AS finished_date"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " JOIN accessions AS acc ON acc.id = run.accession_id"
        " WHERE run.status = 'scored'"
        " AND (? IS NULL OR protocol.stress_type = ?)"
        " ORDER BY run.finished_date, acc.number, run.code",
        (stress_type, stress_type),
    )
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(_RUN_COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                **{column: row.get(column, "") for column in _RUN_COLUMNS},
                "tolerance_band": climate_analysis.tolerance_band(
                    float(str(row["tolerance_index"]))
                ),
            }
        )
    return buffer.getvalue()


def accession_summary_csv(store: Store) -> str:
    """One row per screened accession: index per stress, side by side.

    The wide shape is what a crossing plan wants -- a donor row
    reads across stresses at a glance, blanks where never
    screened, with classification and weakest stress at the end
    so breadth and flank travel together.
    """
    accession_ids = [
        int(str(row["accession_id"]))
        for row in store.query_dicts(
            "SELECT DISTINCT run.accession_id AS accession_id"
            " FROM screening_runs AS run WHERE run.status = 'scored'"
            " ORDER BY run.accession_id"
        )
    ]
    columns = [
        "accession_number",
        *[f"{stress}_index" for stress in declarations.STRESS_TYPES],
        "stresses_screened",
        "stresses_tolerant",
        "weakest_stress",
        "classification",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for accession_id in accession_ids:
        profile = climate_analysis.accession_climate_profile(store, accession_id)
        rendered: dict[str, object] = {
            "accession_number": get_accession(store, accession_id).number,
            "stresses_screened": profile["stresses_screened"],
            "stresses_tolerant": profile["stresses_tolerant"],
            "weakest_stress": profile["weakest_stress"] or "",
            "classification": profile["classification"],
        }
        for row in cast("list[dict[str, object]]", profile["per_stress"]):
            rendered[f"{row['stress_type']}_index"] = (
                row["mean_tolerance_index"] if row["screened"] else ""
            )
        writer.writerow(rendered)
    return buffer.getvalue()


def screening_certificate(store: Store, run_id: int) -> str:
    """Signed-off statement of one run's result for a recipient.

    When seed is distributed with tolerance claims attached, the
    claim needs a document: what was screened, under what
    treatment, against which control, and what index resulted --
    with the parity definition stated so the number cannot be
    misread as a percentage survival.
    """
    run = climate.get_run(store, run_id)
    protocol = climate.get_protocol(store, run.protocol_id)
    accession = get_accession(store, run.accession_id)
    lines = [
        "CLIMATE SCREENING CERTIFICATE",
        f"Accession: {accession.number}",
        f"Stress: {protocol.stress_type} ({protocol.name})",
        f"Treatment: {run.applied_intensity:g} {protocol.intensity_unit or 'units'}"
        f" in {run.environment}, {run.replicate_count} replicates",
        f"Protocol: {protocol.code}, scale {protocol.scale_min:g} to"
        f" {protocol.scale_max:g} ({protocol.scale_direction})",
    ]
    if run.status == "scored":
        lines.append(
            f"Result: tolerance index {run.tolerance_index:g}"
            f" ({run.tolerance_band}), mean score {run.mean_score:g}"
            f" against control mean {run.mean_control:g}"
        )
        lines.append(
            "Index definition: 100 is parity with the paired control;"
            " each point is one percent of the protocol scale range"
        )
        lines.append(f"Scored off: {run.finished_date.isoformat() if run.finished_date else ''}")
    else:
        lines.append(f"Result: no index; run status is {run.status}")
        if run.outcome_reason:
            lines.append(f"Reason recorded: {run.outcome_reason}")
    lines.append(f"Run code: {run.code}; operator: {run.operator or 'unrecorded'}")
    return "\n".join(lines)
