"""CLI handlers for community seed bank links and seed loans."""

from sementa import cli_support as cli
from sementa import community, community_reports

_COMMUNITY_COMMANDS = (
    (
        "register",
        "register a community seed bank",
        "--code! --name! --country! --region= --contact-name= --contact-email="
        " --founded-year:int --member-households:int ...notes",
    ),
    ("list", "list community banks", "--status@COMMUNITY_BANK_STATUSES ...page"),
    (
        "status",
        "activate, suspend, or close a bank",
        "bank_id:int status@COMMUNITY_BANK_STATUSES ...reason",
    ),
    (
        "lend",
        "lend seed to a community bank",
        "--code! --bank-id!:int --accession-id!:int --lot-id:int"
        " --quantity-seeds!:int --loan-date! --due-date!"
        " --purpose=planting@SEED_LOAN_PURPOSES ...notes",
    ),
    ("loans", "list seed loans", "--bank-id:int --status@SEED_LOAN_STATUSES ...page"),
    (
        "return",
        "record returned seed against a loan",
        "loan_id:int --quantity-seeds!:int --return-date!",
    ),
    ("write-off", "write off an unreturned loan", "loan_id:int ...reason"),
    ("profile", "one bank with performance and loans", "bank_id:int"),
    ("overdue", "loans past due date (exit 1 if any)"),
    ("performance", "lent vs returned per bank"),
    ("ageing", "outstanding loans by days overdue"),
    ("countries", "partner-bank footprint per country"),
    ("dashboard", "community lending health (exit 1 if attention)"),
)

_COMMUNITY_HANDLERS: dict[str, cli.Handler] = {
    "register": cli.record(
        community.register_bank,
        "code name country region contact_name contact_email founded_year"
        " member_households notes",
    ),
    "list": cli.listing(community.list_banks, "status limit offset"),
    "status": cli.record(community.set_bank_status, "reason", by="bank_id", pos="status"),
    "lend": cli.record(
        community.lend_seed,
        "code bank_id accession_id lot_id quantity_seeds loan_date due_date purpose notes",
    ),
    "loans": cli.listing(community.list_loans, "bank_id status limit offset"),
    "return": cli.record(community.return_seed, "quantity_seeds return_date", by="loan_id"),
    "write-off": cli.record(community.write_off_loan, "reason", by="loan_id"),
    "profile": cli.answer(community_reports.bank_profile, by="bank_id"),
    "overdue": cli.flagged_answer(community_reports.overdue_loans),
    "performance": cli.answer(community_reports.bank_performance),
    "ageing": cli.answer(community_reports.loan_ageing),
    "countries": cli.answer(community_reports.banks_by_country),
    "dashboard": cli.dashboard(community_reports.community_dashboard),
}

GROUP = cli.Group(
    "community", "community seed bank links", _COMMUNITY_COMMANDS, _COMMUNITY_HANDLERS
)
