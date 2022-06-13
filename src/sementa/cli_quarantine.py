"""CLI handlers for quarantine cases and phyto certificates.

Opening a case quarantines the accession in the same transaction;
clearance and condemnation are privileged decisions in the domain.
Phyto certificates gate international shipment, so expiring ones
exit 1 while any need renewal.
"""

from sementa import cli_support as cli
from sementa import phyto, quarantine, reports

_QUARANTINE = (
    (
        "open",
        "open a case and quarantine the accession",
        "--code! --accession-id!:int --lot-id:int --reason!@QUARANTINE_REASONS --organism="
        " --inspector! --opened-date! ...notes",
    ),
    ("list", "list quarantine cases", "--status@QUARANTINE_STATUSES --accession-id:int ...page"),
    ("show", "show a case with inspections and treatments", "case_id:int"),
    (
        "inspect",
        "record an inspection",
        "case_id:int --inspection-date! --inspector! --method!@INSPECTION_METHODS"
        " --result!@INSPECTION_RESULTS --findings=",
    ),
    (
        "treat",
        "record a treatment",
        "case_id:int --treatment-date! --type!@TREATMENT_TYPES>treatment_type --details!"
        " --applied-by! --withholding-days=0:int",
    ),
    ("clear", "clear a case on a negative inspection", "case_id:int --cleared-date!"),
    ("condemn", "condemn the material in a case", "case_id:int --reason! --closed-date!"),
    ("stale", "open cases ageing unresolved (exit 1 if any)", "--older-than-days=90:int"),
    ("stats", "quarantine case load and clearance rate"),
)
_PHYTO = (
    (
        "issue",
        "record an issued certificate",
        "--code! --request-id!:int --issuing-authority! --issued-date! --expiry-date!",
    ),
    ("list", "list certificates", "--request-id:int ...page"),
    ("revoke", "revoke a certificate", "certificate_id:int --reason!"),
    ("expiring", "certificates expiring soon", "--within-days=14:int"),
)


_QUARANTINE_HANDLERS: dict[str, cli.Handler] = {
    "open": cli.record(
        quarantine.open_case, "code accession_id lot_id reason organism inspector opened_date notes"
    ),
    "list": cli.listing(quarantine.list_cases, by="status", pos="accession_id limit offset"),
    "show": cli.answer(quarantine.case_summary, by="case_id"),
    "inspect": cli.record(
        quarantine.record_inspection,
        "inspection_date inspector method result findings",
        by="case_id",
    ),
    "treat": cli.record(
        quarantine.record_treatment,
        "treatment_date treatment_type details applied_by withholding_days",
        by="case_id",
    ),
    "clear": cli.record(quarantine.clear_case, "cleared_date", by="case_id"),
    "condemn": cli.record(quarantine.condemn_case, "reason closed_date", by="case_id"),
    "stats": cli.answer(reports.quarantine_summary, ""),
    "stale": cli.flagged_answer(quarantine.stale_cases, "older_than_days"),
}
_PHYTO_HANDLERS: dict[str, cli.Handler] = {
    "issue": cli.record(
        phyto.issue_certificate, "code request_id issuing_authority issued_date expiry_date"
    ),
    "list": cli.listing(phyto.list_certificates, "request_id limit offset"),
    "expiring": cli.flagged_answer(phyto.expiring_certificates, "within_days"),
    "revoke": cli.record(phyto.revoke_certificate, "reason", by="certificate_id"),
}


QUARANTINE = cli.Group("quarantine", "quarantine cases", _QUARANTINE, _QUARANTINE_HANDLERS)
PHYTO = cli.Group("phyto", "phytosanitary certificates", _PHYTO, _PHYTO_HANDLERS)
