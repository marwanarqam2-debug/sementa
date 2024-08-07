"""Budget checklists: grant discipline as data.

Most budget failures are procedural: spend recorded against the
wrong line, commitments left open past delivery, reports
discovered the week they are due. These checklists state the
discipline for each phase of a grant in the order it is
performed, served through the CLI so office copy and register
copy cannot drift apart.

How to use this module in practice:

- Print the setup checklist when a grant is proposed, and attach
  the completed copy to the grant record notes.
- Pin the spending checklist where invoices are processed, when
  line discipline is still forming.
- Read the approval checklist at approver calibration, where
  segregation of duties is agreed before money moves.
- Work the reporting checklist a month before each funder
  deadline, not the week it falls due.
- Work the closure checklist before pressing close; the register
  refuses unsettled books, but reasons are cheaper here.
- Consult category guidance when a line is created for the first
  time in a season, not after spend lands in the wrong category.
- Teach the glossary to new project staff before their first
  purchase, so claimed, reserved, and unclaimed mean one thing.
- Answer recurring questions from the FAQ and add new ones here
  when the same question is asked a second grant running.
"""

from sementa import guidance
from sementa.store import Store

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "setup": (
        "Record the funder reference exactly as the award letter states it.",
        "Divide the award into category lines before activating the grant.",
        "Leave unallocated headroom only where the funder permits it.",
        "Enter every report deadline at setup, not when the first is due.",
        "Confirm the grant period covers planned field seasons.",
        "Name who may approve spend before the first invoice arrives.",
        "Convert foreign awards to USD before entry; currency is closed.",
        "Attach award conditions to grant notes while they are fresh.",
        "Confirm the funder reference matches the signed agreement exactly.",
        "Set reporting deadlines from the agreement, not from memory.",
        "Name the budget holder accountable for each line.",
        "Agree virement rules before first spend.",
    ),
    "spending": (
        "Check the line balance before committing, not after invoicing.",
        "Record expenditure against the line the funder agreed, not the fullest.",
        "Pending spend claims immediately; do not spend the same money twice.",
        "Raise commitments for purchases before invoices arrive.",
        "Link spend to its commitment so reservation converts, not doubles.",
        "Keep payee names consistent so funder audits reconcile.",
        "Record references from invoices, not internal nicknames.",
        "Refuse spend outside the grant period even if the work was worthy.",
        "Attach the invoice reference before asking for approval.",
        "Split mixed-category invoices at entry, never at approval.",
        "Check supplier details against the commitment record.",
        "Quote commitment codes on purchase orders.",
    ),
    "approval": (
        "Approvers never approve their own recorded expenditure in strict mode.",
        "Check the line still has unclaimed balance at approval time.",
        "Reject with a reason the recorder can act on.",
        "Clear the pending queue weekly; ageing spend hides overspend.",
        "Approval may postdate period end for close-out, never closure.",
        "Spot-check references against invoices before approving.",
        "Escalate stale pending items to the grant manager by name.",
        "Record decision dates as decision dates, not data entry dates.",
        "Check the commitment remainder before approving linked spend.",
        "Reject with a reason the spender can act on the same day.",
        "Approve in batches only where lines stay visible.",
        "Check period dates on every approval.",
    ),
    "reporting": (
        "Start funder reports a month before the deadline entered at setup.",
        "Reconcile approved spend against bank records before reporting.",
        "Explain burn pace variance in the covering letter, not footnotes.",
        "List reallocations with reasons; funders read virements closely.",
        "Report commitments outstanding so remaining balances make sense.",
        "Waive deadlines only with funder agreement recorded as reason.",
        "Attach the grant certificate and line export to every report.",
        "File submitted dates the day the report actually leaves.",
        "Reconcile report totals against the ledger before sending.",
        "Quote funder references on every report page and file.",
        "Flag forecast exhaustion before the funder asks.",
        "Send reports before deadlines, not on them.",
    ),
    "closure": (
        "Settle or cancel every open commitment before closing.",
        "Decide every pending expenditure; closure needs settled books.",
        "Record unspent balances handed back, by line, for the funder.",
        "Confirm the final report deadline survives closure in the diary.",
        "Terminate only with reason; pending spend is auto-rejected.",
        "Archive exports with the grant code in every filename.",
        "Note lessons for the next proposal in grant notes.",
        "Thank the funder with the certificate attached, not bare numbers.",
        "Return or reallocate unspent money in writing before closing.",
        "Archive the grant file with its final report and ledger.",
        "Confirm returned money reached the funder account.",
        "File the final ledger with the grant record.",
    ),
}

_CATEGORY_GUIDANCE: dict[str, tuple[str, ...]] = {
    "staff": (
        "Staff lines carry salaries and stipends, not casual day labour.",
        "Check staff burn monthly; it rarely underspends by accident.",
        "Reallocate into staff only with funder agreement where required.",
    ),
    "fieldwork": (
        "Fieldwork lines carry travel to sites, per diems, and local hire.",
        "Commit field trips before departure so reservations protect funds.",
        "Seasonal fieldwork burns in bursts; pace bands need judgement.",
    ),
    "equipment": (
        "Equipment lines carry capital items the funder may audit by serial.",
        "Commit equipment orders early; delivery lags strand balances.",
        "Record asset references in expenditure descriptions.",
    ),
    "consumables": (
        "Consumables are the small recurring costs that leak quietly.",
        "Review consumables monthly against activity, not just balance.",
        "Bulk buys near period end attract funder questions; document need.",
    ),
    "travel": (
        "Travel lines carry fares and accommodation, not field per diems.",
        "Book against commitments so cancelled trips release reservations.",
        "Keep boarding records with references for audit sampling.",
    ),
    "overhead": (
        "Overhead follows the funder rate; do not invent percentages.",
        "Check overhead claims against approved direct spend, not award.",
        "Overhead lines should never be reallocated without agreement.",
    ),
    "other": (
        "Other is a confession, not a category; label every line in it.",
        "Review other lines at reporting time for reclassification.",
        "Funders distrust large other balances; keep them small and named.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "award": "Total funder commitment for the grant period, in USD cents.",
    "allocation": "Share of the award assigned to one category line.",
    "claimed": "Approved plus pending plus reserved against a line.",
    "commitment": "Reservation for a purchase not yet invoiced.",
    "unclaimed": "Allocation minus everything claimed; safe to reallocate.",
    "burn_rate": "Approved spend pace against elapsed grant period.",
    "virement": "Reallocation of unclaimed money between lines, on record.",
    "close_out": "Approving final spend after period end, before closure.",
    "concentration": "Exposure of the portfolio to any single funder.",
    "exhaustion": "Forecast date unclaimed money runs out at current pace.",
    "commitment_age": "Days a reservation has waited for its invoice.",
    "funder_reference": "The funder's own grant identifier, quoted in reports.",
    "line_balance": "Allocation minus claimed, before any reallocation.",
    "reporting_deadline": "Date a funder report falls due, tracked per grant.",
    "spend_pace": "Approved spend against elapsed period, by category.",
    "unspent_return": "Money handed back at close when lines underspend.",
}

_FAQ: tuple[tuple[str, str], ...] = (
    (
        "Why does pending spend claim money?",
        "So approval can never discover an overspend that entry created.",
    ),
    (
        "Can I spend against a commitment twice?",
        "No; linked spend converts reservation and is capped at its remainder.",
    ),
    (
        "What happens to pending spend on termination?",
        "It is auto-rejected with the termination reason stamped on each row.",
    ),
    (
        "Can allocations exceed the award if spend will not?",
        "No; allocations never exceed the award, whatever spend later does.",
    ),
    (
        "Why is currency closed to USD?",
        "Foreign awards are converted before entry so cents stay exact.",
    ),
    (
        "When may approval postdate the period end?",
        "During close-out before closure, for work done inside the period.",
    ),
    (
        "Why can a commitment not exceed the line's unclaimed balance?",
        "A reservation is a claim; letting claims exceed the allocation "
        "would promise the same money twice and approval would find it.",
    ),
    (
        "What does reallocation do to spend already approved?",
        "Nothing. Virement moves only unclaimed money between lines; "
        "approved, pending, and reserved claims stay where they were made.",
    ),
    (
        "How are amounts stored so cents never drift?",
        "As integer USD cents parsed from decimal strings. Floats never "
        "touch money; rounding happens once, at entry, in the open.",
    ),
    (
        "Can a grant close with pending spend still open?",
        "No. Close-out approves or rejects every pending claim first, so "
        "the final report and the ledger describe the same books.",
    ),
    (
        "Why split mixed invoices at entry?",
        "Approval judges one category at a time; a mixed invoice "
        "approved whole hides which line actually spent the money.",
    ),
    (
        "What happens to commitments at grant closure?",
        "They settle or cancel before close-out completes; a closed "
        "grant carries no reservations against returned money.",
    ),
)


def category_guidance(store: Store, category: str) -> dict[str, object]:
    """Spending guidance for one budget category."""
    return guidance.guidance_payload("category", category, _CATEGORY_GUIDANCE)


_FAILURE_MODES: dict[str, tuple[str, ...]] = {
    "overspend": (
        "Stop recording spend against the line until reallocation is agreed.",
        "Pending claims already count; cancelling commitments frees reserved money.",
        "Tell the funder early with a virement proposal, not at reporting time.",
    ),
    "funder_withdrawal": (
        "Terminate with the funder reason recorded verbatim.",
        "Pending spend auto-rejects; commitments auto-cancel with the reason.",
        "Export the grant position certificate for the final conversation.",
    ),
    "audit_query": (
        "Answer from exports and references, not memory or spreadsheets.",
        "Missing invoice references are findings; fix the habit, not just rows.",
        "Reallocation reasons are read closely; keep them specific.",
    ),
    "currency_surprise": (
        "Convert foreign awards before entry at the agreed rate.",
        "Record the conversion rate in grant notes for auditors.",
        "Exchange movements after entry are amendments, not edits.",
    ),
    "deadline_missed": (
        "File late with explanation rather than silently waiving.",
        "Waivers need funder agreement recorded as the reason.",
        "Move the next deadline checklist a month earlier.",
    ),
}


def failure_mode_guidance(store: Store, mode: str) -> dict[str, object]:
    """What to do when grant finance goes wrong, by failure mode."""
    return guidance.guidance_payload("mode", mode, _FAILURE_MODES)


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _FAQ)
