"""CLI handlers for controlled documents and acknowledgements.

The group is "documents" because that is the work: procedures
under version control, with review dates and staff signatures.
Command names follow the lifecycle -- create, submit, return,
make-effective, withdraw, acknowledge, complete-training -- so
typing a step reminds the owner of its gates: effect demands
review first and a review date after it, signatures demand an
effective text. Reports that demand action exit nonzero: the
review queue, overdue reviews, and an unhealthy dashboard fail
loudly in cron while re-reading is still a diary entry.
Guidance commands answer without any document on record,
keeping training material available on a fresh checkout.
Preview commands sit beside the gated operations they
rehearse, so whoever finds make-effective also finds
preview-effective.
"""

from sementa import cli_support as cli
from sementa import documents, documents_analysis, documents_depth, documents_reports

_DOCUMENTS_COMMANDS = (
    (
        "create",
        "open a draft controlled document",
        "--code! --title! --doc-type!@DOCUMENT_TYPES --owner!"
        " --area!@DOCUMENT_AREAS --version-label! --supersedes-id:int"
        " --review-due-date ...notes",
    ),
    (
        "list",
        "list controlled documents",
        "--status@DOCUMENT_STATUSES --doc-type@DOCUMENT_TYPES"
        " --area@DOCUMENT_AREAS --owner ...page",
    ),
    ("show", "one controlled document by id", "document_id:int"),
    (
        "revise",
        "revise draft document metadata",
        "document_id:int --title --version-label --owner" " --review-due-date --notes",
    ),
    ("submit", "send a draft for review", "document_id:int"),
    ("return", "send a document back to draft", "document_id:int --reason="),
    (
        "make-effective",
        "put a reviewed document in force",
        "document_id:int --effective-date --review-due-date",
    ),
    ("withdraw", "retire a document, reason on record", "document_id:int --reason!"),
    (
        "acknowledge",
        "record a reader's signature against a live text",
        "--code! --document-id!:int --staff-name! --acknowledged-date"
        " --training-required+ --training-completed-date",
    ),
    (
        "ack-list",
        "list document acknowledgements",
        "--document-id:int --staff-name --training-required:int ...page",
    ),
    ("ack-show", "one acknowledgement by id", "acknowledgement_id:int"),
    (
        "complete-training",
        "date the teaching a signature promised",
        "acknowledgement_id:int --training-completed-date",
    ),
    (
        "review-queue",
        "live documents past or near review (exit 1 if any)",
        "--within-days=60:int",
    ),
    ("overdue-reviews", "live documents past review (exit 1 if any)"),
    ("coverage", "signatures and training owed per live document"),
    ("owners", "document load per owner, heaviest first"),
    ("breakdown", "documents by area and type, gaps stated"),
    ("summary", "one document whole, lineage included", "document_id:int"),
    ("dashboard", "document-control health (exit 1 if attention)"),
    ("briefing", "document control as managers read it"),
    ("document-briefing", "one document's standing and reading", "document_id:int"),
    ("checklist", "ordered steps for one document phase", "phase"),
    ("glossary", "controlled-document terms in teaching order"),
    ("faq", "questions owners and readers ask first"),
    ("quality", "housekeeping grade for one document", "document_id:int"),
    ("portfolio-quality", "every demanding document graded, worst first"),
    (
        "preview-effective",
        "whether a document would take effect, writing nothing",
        "document_id:int --effective-date --review-due-date",
    ),
    (
        "preview-acknowledge",
        "whether a signature would land, duplicates checked",
        "--document-id!:int --staff-name= --acknowledged-date"
        " --training-required+ --training-completed-date",
    ),
    ("methods", "document-control definitions and thresholds"),
    ("horizon", "live reviews grouped by due quarter"),
    ("signing-trend", "acknowledgements and training by year"),
    ("owner-risk", "owners ranked by stale document load"),
    ("lineage", "supersession chains, deepest first"),
)

_DOCUMENTS_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(documents.create_document),
    "list": cli.listing(documents.list_documents),
    "show": cli.record(documents.get_document, by="document_id"),
    "revise": cli.record(documents.revise_document, by="document_id"),
    "submit": cli.record(documents.submit_document, by="document_id"),
    "return": cli.record(documents.return_document, by="document_id"),
    "make-effective": cli.record(documents.make_effective, by="document_id"),
    "withdraw": cli.record(documents.withdraw_document, by="document_id"),
    "acknowledge": cli.record(documents.acknowledge_document),
    "ack-list": cli.listing(documents.list_acknowledgements),
    "ack-show": cli.record(documents.get_acknowledgement, by="acknowledgement_id"),
    "complete-training": cli.record(documents.complete_training, by="acknowledgement_id"),
    "review-queue": cli.flagged_answer(documents_reports.review_queue),
    "overdue-reviews": cli.flagged_answer(documents_reports.overdue_reviews),
    "coverage": cli.answer(documents_reports.acknowledgement_coverage),
    "owners": cli.answer(documents_reports.owner_workload),
    "breakdown": cli.answer(documents_reports.area_type_breakdown),
    "summary": cli.answer(documents_reports.document_summary, by="document_id"),
    "dashboard": cli.dashboard(documents_reports.documents_dashboard),
    "briefing": cli.answer(documents_depth.briefing),
    "document-briefing": cli.answer(documents_depth.document_briefing, by="document_id"),
    "checklist": cli.answer(documents_depth.checklist),
    "glossary": cli.answer(documents_depth.glossary),
    "faq": cli.answer(documents_depth.frequently_asked),
    "quality": cli.answer(documents_depth.document_quality, by="document_id"),
    "portfolio-quality": cli.answer(documents_depth.portfolio_quality),
    "preview-effective": cli.answer(documents_depth.make_effective_preview, by="document_id"),
    "preview-acknowledge": cli.answer(documents_depth.acknowledge_preview),
    "methods": cli.answer(documents_depth.method_notes),
    "horizon": cli.answer(documents_analysis.review_horizon),
    "signing-trend": cli.answer(documents_analysis.acknowledgement_trend),
    "owner-risk": cli.answer(documents_analysis.owner_risk),
    "lineage": cli.answer(documents_analysis.version_lineage),
}

GROUP = cli.Group(
    "documents",
    "controlled documents, review dates, and staff acknowledgements",
    _DOCUMENTS_COMMANDS,
    _DOCUMENTS_HANDLERS,
)
