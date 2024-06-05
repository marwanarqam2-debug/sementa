"""CLI handlers for genebank standards compliance reporting."""

from sementa import cli_support as cli
from sementa import compliance

_COMPLIANCE_COMMANDS = (
    ("scorecard", "one accession against every standard", "accession_id:int"),
    ("report", "pass rates per standard across the collection"),
    (
        "gaps",
        "failing or unassessed checks (exit 1 if any)",
        "--standard@COMPLIANCE_STANDARDS",
    ),
    ("dashboard", "compliance health (exit 1 if attention)"),
)

_COMPLIANCE_HANDLERS: dict[str, cli.Handler] = {
    "scorecard": cli.answer(compliance.accession_scorecard, by="accession_id"),
    "report": cli.answer(compliance.compliance_report),
    "gaps": cli.flagged_answer(
        compliance.compliance_gaps,
    ),
    "dashboard": cli.dashboard(compliance.compliance_dashboard),
}

GROUP = cli.Group(
    "compliance", "genebank standards compliance", _COMPLIANCE_COMMANDS, _COMPLIANCE_HANDLERS
)
