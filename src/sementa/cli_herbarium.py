"""CLI handlers for herbarium vouchers, determinations, and loans."""

import argparse

from sementa import cli_support as cli
from sementa import herbarium, herbarium_economics, herbarium_export, herbarium_reports
from sementa.store import Store

_VOUCHER_COMMANDS = (
    (
        "register",
        "register a voucher sheet for an accession",
        "--code! --accession-id!:int --collector= --collection-number="
        " --collected-date --country= --locality= --latitude:float"
        " --longitude:float --herbarium-code= --sheet-count=1:int"
        " --type-status=none@VOUCHER_TYPE_STATUSES --image-reference= ...notes",
    ),
    (
        "list",
        "list voucher sheets",
        "--accession-id:int --status@VOUCHER_STATUSES"
        " --type-status@VOUCHER_TYPE_STATUSES --country ...page",
    ),
    ("show", "one voucher with its naming history", "voucher_id:int"),
    ("mount", "mark an unmounted sheet mounted", "voucher_id:int"),
    (
        "condition",
        "mark a sheet damaged, lost, or deaccessioned",
        "voucher_id:int --condition!@damaged|lost|deaccessioned ...reason",
    ),
    ("digitise", "attach a scan reference to a sheet", "voucher_id:int --image-reference!"),
    (
        "determine",
        "append a determination to a sheet",
        "voucher_id:int --determined-by! --determination-date! --genus!"
        " --species! --authority= --confidence=certain@DETERMINATION_CONFIDENCES ...notes",
    ),
    ("determinations", "naming history of one sheet", "voucher_id:int"),
    ("accession", "every voucher anchoring one accession", "accession_id:int"),
    (
        "lend",
        "lend a mounted sheet to another institution",
        "--code! --voucher-id!:int --borrower-institution! --borrower-name="
        " --loan-date! --due-date! --purpose=research@VOUCHER_LOAN_PURPOSES ...notes",
    ),
    (
        "return",
        "settle a voucher loan with its return condition",
        "loan_id:int --returned-date! --condition=good@VOUCHER_CONDITIONS ...notes",
    ),
    ("loans", "list voucher loans", "--voucher-id:int --status@VOUCHER_LOAN_STATUSES ...page"),
    ("coverage", "share of active accessions with a voucher"),
    ("unvouchered", "active accessions without a voucher (exit 1 if any)", "...limit"),
    ("types", "type specimens held, with digitisation state"),
    ("backlog", "present sheets with no image, types first"),
    ("overdue", "voucher loans past due (exit 1 if any)"),
    ("ageing", "outstanding voucher loans by days overdue"),
    ("borrowers", "loan history per borrowing institution"),
    ("mismatches", "sheets named differently from their accession (exit 1 if any)"),
    ("undetermined", "living sheets never determined (exit 1 if any)"),
    ("stale", "determinations decades old (exit 1 if any)", "--stale-years=25:int"),
    ("export-dwc", "Darwin Core occurrence CSV for every sheet"),
    ("label", "printable specimen label for one sheet", "voucher_id:int"),
    ("slips", "determination slips for one sheet", "voucher_id:int"),
    ("holdings", "sheets held per herbarium code"),
    ("collectors", "collecting effort per collector"),
    ("determiners", "determination work per botanist"),
    ("redetermination", "how often sheets change name"),
    ("recalls", "recall letter text for overdue loans (exit 1 if any)"),
    ("export-meta", "Darwin Core Archive meta.xml descriptor"),
    (
        "export-eml",
        "dataset metadata (EML) for the voucher archive",
        "--title! --creator! --contact-email! --abstract= --licence=CC_BY_4.0",
    ),
    ("dashboard", "herbarium health (exit 1 if attention)"),
    (
        "economics",
        "herbarium economics overview: custody and money legs",
        "--overview-cents-per-sheet-year:int"
        " --overview-mounting-cents-per-sheet:int"
        " --overview-imaging-cents-per-sheet:int"
        " --overview-determination-cents-each:int"
        " --overview-loan-handling-cents-each:int"
        " --overview-overdue-cents-per-sheet-day:int"
        " --overview-replacement-cents-per-sheet:int",
    ),
    (
        "shelf-occupancy",
        "cabinet sheet-years and occupancy per herbarium",
        "--shelf-cents-per-sheet-year:int --shelf-type-cents-per-sheet-year:int",
    ),
    (
        "mounting-cost",
        "mounting labour by type status, sunk and backlog",
        "--mounting-cents-per-sheet:int --mounting-handling-cents-per-voucher:int",
    ),
    (
        "imaging-cost",
        "digitisation imaging by country, captured and backlog",
        "--imaging-cents-per-sheet:int --imaging-type-cents-per-sheet:int",
    ),
    (
        "determination-cost",
        "determination labour per botanist, revisions priced",
        "--determination-cents-each:int --determination-revision-cents-each:int",
    ),
    (
        "loan-custody",
        "loan handling and overdue sheet-days per borrower",
        "--loan-handling-cents-each:int --loan-overdue-cents-per-sheet-day:int",
    ),
    (
        "writeoff-cost",
        "damaged, lost, and deaccessioned sheets priced to replace",
        "--writeoff-replacement-cents-per-sheet:int" " --writeoff-handling-cents-per-voucher:int",
    ),
)


def _export_dwc(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return herbarium_export.export_vouchers_dwc(store).text.rstrip("\n"), 0


def _label(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return herbarium_export.specimen_label(store, args.voucher_id), 0


_VOUCHER_HANDLERS: dict[str, cli.Handler] = {
    "register": cli.record(
        herbarium.register_voucher,
        "code accession_id collector collection_number collected_date country"
        " locality latitude longitude herbarium_code sheet_count type_status"
        " image_reference notes",
    ),
    "list": cli.listing(
        herbarium.list_vouchers, "accession_id status type_status country limit offset"
    ),
    "show": cli.answer(herbarium.voucher_summary, by="voucher_id"),
    "mount": cli.record(herbarium.mount_voucher, by="voucher_id"),
    "condition": cli.record(herbarium.mark_voucher_condition, "condition reason", by="voucher_id"),
    "digitise": cli.record(herbarium.digitise_voucher, "image_reference", by="voucher_id"),
    "determine": cli.record(
        herbarium.record_determination,
        "determined_by determination_date genus species authority confidence notes",
        by="voucher_id",
    ),
    "determinations": cli.listing(herbarium.list_determinations, by="voucher_id"),
    "accession": cli.answer(herbarium.accession_vouchers, by="accession_id"),
    "lend": cli.record(
        herbarium.lend_voucher,
        "code voucher_id borrower_institution borrower_name loan_date due_date" " purpose notes",
    ),
    "return": cli.record(herbarium.return_voucher, "returned_date condition notes", by="loan_id"),
    "loans": cli.listing(herbarium.list_loans, "voucher_id status limit offset"),
    "coverage": cli.answer(herbarium_reports.coverage),
    "unvouchered": cli.flagged_answer(herbarium_reports.unvouchered_accessions, "limit"),
    "types": cli.answer(herbarium_reports.type_specimens),
    "backlog": cli.answer(herbarium_reports.digitisation_backlog),
    "overdue": cli.flagged_answer(herbarium_reports.overdue_loans),
    "ageing": cli.answer(herbarium_reports.loan_ageing),
    "borrowers": cli.answer(herbarium_reports.borrower_performance),
    "mismatches": cli.flagged_answer(herbarium_reports.name_mismatches),
    "undetermined": cli.flagged_answer(herbarium_reports.undetermined_vouchers),
    "stale": cli.flagged_answer(herbarium_reports.stale_determinations, "stale_years"),
    "export-dwc": _export_dwc,
    "label": _label,
    "slips": cli.answer(
        lambda store, voucher_id: herbarium_export.determination_slips(store, voucher_id),
        by="voucher_id",
    ),
    "holdings": cli.answer(herbarium_reports.holdings_by_herbarium),
    "collectors": cli.answer(herbarium_reports.collector_summary),
    "determiners": cli.answer(herbarium_reports.determiner_summary),
    "redetermination": cli.answer(herbarium_reports.redetermination_rate),
    "recalls": cli.flagged_answer(herbarium_reports.recall_notices),
    "export-meta": cli.answer(lambda store: herbarium_export.dwca_meta_xml()),
    "export-eml": cli.answer(
        lambda store, title, creator, contact_email, abstract, licence: (
            herbarium_export.dwca_eml_xml(
                title=title,
                creator=creator,
                contact_email=contact_email,
                abstract=abstract,
                licence=licence.replace("_", " "),
            )
        ),
        "title creator contact_email abstract licence",
    ),
    "dashboard": cli.dashboard(herbarium_reports.herbarium_dashboard),
    "economics": cli.answer(herbarium_economics.economics_overview),
    "shelf-occupancy": cli.answer(herbarium_economics.shelf_occupancy_cost),
    "mounting-cost": cli.answer(herbarium_economics.mounting_preparation_cost),
    "imaging-cost": cli.answer(herbarium_economics.digitisation_imaging_cost),
    "determination-cost": cli.answer(herbarium_economics.determination_labour_cost),
    "loan-custody": cli.answer(herbarium_economics.loan_custody_cost),
    "writeoff-cost": cli.answer(herbarium_economics.writeoff_sunk_cost),
}


GROUP = cli.Group(
    "voucher", "herbarium vouchers and determinations", _VOUCHER_COMMANDS, _VOUCHER_HANDLERS
)
