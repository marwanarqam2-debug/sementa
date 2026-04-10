"""Document guidance: writing, approving, and retiring instructions.

The checklists follow one controlled document from first draft
to periodic review, written for the people who carry each
phase: the owner drafting wording a new technician can follow
at the bench, the reviewer testing it against practice, the
reader signing for a change and being taught what changed.
They exist because procedure control fails in predictable
places -- text copied from the last version without re-reading,
approval granted before anyone checked the form matches,
signatures collected from a corridor instead of the bench
team, review dates set and then ignored until an auditor
finds them. Each phase names the small jobs that stop those
failures while they are still cheap.

The glossary fixes the words before argument starts: effective
means governing today, superseded means honourably replaced,
withdrawn means stopped without a successor, and an
acknowledgement is a signature with a date, not a rumour that
somebody probably read it. The questions are the ones owners
and readers ask first, answered the way the register enforces
them, so training and the software cannot drift apart.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "drafting": (
        "Write for the newest technician on the bench, not for the "
        "colleague who already knows the shortcuts.",
        "Name one owner who answers for the wording; shared ownership "
        "means nobody re-reads it at review time.",
        "Say which area the text governs and pick the type honestly: "
        "procedure, instruction, form, policy, manual.",
        "If this replaces a live document, declare the predecessor now "
        "so handover retires it in one move.",
        "Plan the review date while drafting; a text with no re-reading "
        "booked is already ageing.",
        "Keep steps in bench order, with the check that proves each "
        "step worked written beside it.",
        "Record why this version exists in the notes, while the reason "
        "is still obvious to everyone.",
        "State the work the document governs in its first lines.",
        "Name the owner who will answer for the text.",
        "Check the area for a live rival title before drafting.",
        "Write steps in the order hands actually move.",
        "Define terms where a new reader first meets them.",
        "Keep one instruction per numbered step.",
        "Cite forms and records the procedure creates.",
        "Date the draft so review ageing is visible.",
        "Remove steps practice has already abandoned.",
        "Link related procedures instead of copying them.",
        "State records retention beside each form created.",
        "Test the draft on the newest team member.",
        "Keep headings searchable by bench vocabulary.",
        "Separate requirements from advice in wording.",
        "Avoid naming software screens that will change.",
        "Include stop conditions for unsafe situations.",
        "Reference calibration where measurements matter.",
        "Keep appendices for examples, not requirements.",
        "Number steps so training can cite them.",
        "Keep warnings before the step they guard.",
        "Define abbreviations at first use.",
        "State what records prove completion.",
        "Remove duplicate instructions across texts.",
        "Add a decision table for borderline cases -- a moisture "
        "reading on the limit, a germination count between bands -- so "
        "two technicians reach the same disposition from the same "
        "numbers.",
        "State prerequisites before step one: competence required, "
        "protective equipment, calibrated kit, and any permit or donor "
        "condition the work depends on.",
        "Write the exception path beside the normal path: insufficient "
        "sample, equipment down, or an ambiguous result means "
        "quarantine and escalate, never improvise a substitute step.",
        "Draft each step with its evidence in mind, naming the record "
        "field, unit, and rounding rule the operator must fill in as "
        "the step is done.",
        "Classify the change honestly while drafting: wording that "
        "alters practice, limits, or responsibilities needs fresh "
        "signatures and training; a purely editorial fix still travels "
        "as a successor, not a silent edit.",
    ),
    "review": (
        "Read against practice, not against the previous version: "
        "follow one packet through the written steps.",
        "Check every form, code, and cross-reference the text names "
        "still exists under that name.",
        "Ask who must sign and who must be taught before this governs; "
        "approval without readers is filing.",
        "Send it back to draft with the reason recorded when wording "
        "would mislead, however small the fix looks.",
        "Confirm the review date leaves time to consult the bench "
        "before the next re-reading falls due.",
        "Test the title against live documents in the area; two "
        "governors with one name will be refused.",
        "Agree the effective date with the team who will work under it, "
        "not at them after the fact.",
        "Reviewers read against practice, not against preference.",
        "Return with reasons the drafter can act on.",
        "Confirm review dates survive the next audit cycle.",
        "Check safety steps against current risk assessments.",
        "Confirm quantities and units match bench practice.",
        "Ask whether a stranger could follow the text alone.",
        "Record reviewer identity beside the decision.",
        "Return vague steps for rewriting, not guessing.",
        "Verify cited standards are the current editions.",
        "Check emergency steps can be found in seconds.",
        "Confirm responsibilities name roles, not individuals.",
        "Question steps nobody can explain the purpose of.",
        "Agree the next review interval from evidence.",
        "Check translations where staff need them.",
        "Confirm forms referenced are controlled too.",
        "Ask operators to walk through the steps aloud.",
        "Verify emergency contacts are current.",
        "Challenge steps copied from obsolete practice.",
        "Walk the workplace while reading the draft.",
        "Check quantities against calibrated equipment.",
        "Confirm waste routes match disposal practice.",
        "Ask who is affected but not yet consulted.",
        "Record decisions on every review comment.",
        "Trace every numeric limit in the draft back to its source "
        "clause -- standard, donor term, or permit condition -- and "
        "record the citation where the next reviewer can re-check it.",
        "Pilot the revised steps on one real batch under observation "
        "before approval, timing the work and noting where hands "
        "hesitate or records do not fit.",
        "Review the handoffs to neighbouring areas with both owners "
        "present; most procedure failures sit where storage hands to "
        "viability or viability hands to distribution.",
        "Check each form field for unit, valid range, and mandatory "
        "status, so impossible entries are refused at entry rather than "
        "explained at audit.",
        "Challenge the proposed review interval against how fast "
        "practice, equipment, and external standards are actually "
        "changing, instead of accepting a default year.",
    ),
    "approval": (
        "Make the document effective only from review; the register "
        "refuses draft-to-governing shortcuts.",
        "Date effect honestly: today, or the day staff truly came under "
        "the text, never a future promise.",
        "Watch the predecessor retire to superseded in the same move; "
        "if it does not, stop and ask why.",
        "Withdraw the old printed copies the same day; paper on the "
        "wall outlives registers that forget it.",
        "Tell the bench team what changed in plain words before " "collecting a single signature.",
        "Flag who needs training, not only who needs to read; a " "signature is not a lesson.",
        "File the approval reasoning in the notes so the next reviewer "
        "inherits more than a version label.",
        "Effect only after review; never shortcut the gate.",
        "Retire the predecessor in the same transaction.",
        "Announce the new version where work happens.",
        "Verify the review date falls after effect.",
        "Check predecessor standing before handover.",
        "File the signed approval with the version.",
        "Remove superseded copies from benches and walls.",
        "Brief shift leads on what changed and why.",
        "Publish the effective date where staff plan work.",
        "Archive the predecessor with its signatures intact.",
        "Update indexes and links to the successor code.",
        "Confirm training material matches the new wording.",
        "Close review comments before the version governs.",
        "Notify affected areas before effect day.",
        "Schedule training alongside the announcement.",
        "Withdraw old bench copies the same day.",
        "Record approver and date in the register.",
        "Confirm successors link to predecessors correctly.",
        "Set review dates avoiding audit weeks.",
        "Confirm successor code is citable and unique.",
        "Brief trainers before readers are chased.",
        "Update wall charts the day effect lands.",
        "Archive review evidence with approval.",
        "Run the make-effective preview and clear every named blocker "
        "-- future effect date, review date not after effect, "
        "predecessor no longer effective, rival live title -- before "
        "asking for approval.",
        "Decide how in-flight work crosses the handover: batches "
        "mid-test finish under the old text or migrate to the successor "
        "explicitly, with the choice recorded per batch.",
        "Warn readers that a successor is in review while the "
        "predecessor still governs, so signatures keep attaching to the "
        "live text until the handover transaction lands.",
        "Re-point external citations at handover: permits, donor "
        "reports, and partner agreements quoting the predecessor code "
        "must cite the successor from effect day.",
        "Name a deputy owner at approval and diary the review for both, "
        "so leave or a role change cannot strand the next re-reading.",
    ),
    "acknowledgement": (
        "Sign only against the effective version; drafts may change "
        "before they ever govern anyone.",
        "Read the change, not the title: sign for the steps you will "
        "actually perform differently.",
        "Date the signature the day you read it; backdating to the "
        "effective date invents coverage.",
        "One signature per person per document; a second signing is "
        "refused however the name is spelt.",
        "Say at signing whether training is required, so the teaching " "debt exists from day one.",
        "Chase the unsigned by name from the coverage list, starting "
        "with whoever works the area daily.",
        "New starters sign the live version they will follow, not the "
        "one their predecessor signed.",
        "Signatures follow effect, never precede it.",
        "One signature per person per version, however spelt.",
        "Chase unsigned readers by name, not by broadcast.",
        "Collect signatures from every affected role.",
        "Record the exact version each reader signed.",
        "Follow up absentees when they return to work.",
        "Never backdate a signature to effect day.",
        "Report coverage beside the document, not apart.",
        "Provide reading time during paid shifts.",
        "Offer the text in accessible formats on request.",
        "Track agency and visiting staff signatures too.",
        "Remind readers what changed since last version.",
        "Escalate unsigned safety procedures same day.",
        "Explain changes, not only collect names.",
        "Allow questions before signing is requested.",
        "Track night-shift readers explicitly.",
        "Reissue to staff returning from long leave.",
        "Audit signatures against staff lists quarterly.",
        "Provide the change summary with the text.",
        "Record refusals and reasons honestly.",
        "Chase safety signatures before other queues.",
        "Verify names against current staff lists.",
        "Report coverage by role, not only totals.",
        "Preview each signature before recording it; the preview names "
        "duplicates however the name is capitalised, future dates, and "
        "dates predating the effective version.",
        "Chase readers in exposure order -- staff rostered into the "
        "area this week first, occasional readers after -- rather than "
        "working the staff list alphabetically.",
        "Set the training-required flag at signing and only then accept "
        "a completion date; a completion date without the flag is "
        "refused, as is one before the signature.",
        "Fix one canonical spelling per staff name and use it every "
        "time, so the duplicate gate protects coverage instead of "
        "blocking a second person with a similar name.",
        "Brief long-leave returners on every version that took effect "
        "while they were away, then collect one signature against the "
        "current text dated the day they read it.",
    ),
    "training": (
        "Teach the change at the bench with real seed, forms, and "
        "equipment, not from slides alone.",
        "Date completion when the person can do the step unaided, not "
        "when the session was booked.",
        "Never date training before the acknowledgement it belongs to; "
        "the register refuses the fiction.",
        "Work the training queue oldest first; stale debts mean "
        "practice and paper have parted company.",
        "Record completion once and honestly; overwriting the first " "date erases the evidence.",
        "If training reveals the wording is wrong, return the document "
        "through review, not corridor edits.",
        "Close the loop with the owner: taught readers are the first "
        "reviewers of the next version.",
        "Date completion when teaching actually happened.",
        "Stale training queues name owners, not only staff.",
        "Refuse completion nobody required.",
        "Teach the change, not only the whole procedure.",
        "Observe first unaided runs before dating completion.",
        "Pair new staff with readers who signed early.",
        "Refresh training when incidents cite the procedure.",
        "Close debts before the next version takes effect.",
        "Use real equipment for observed practice runs.",
        "Record trainer identity beside completion dates.",
        "Re-teach after incidents, not only after changes.",
        "Check understanding with questions, not attendance.",
        "Schedule refreshers for rarely used procedures.",
        "Assess competence, not attendance alone.",
        "Document trainer and trainee both.",
        "Refresh after long absence from the task.",
        "Use incidents as teaching material promptly.",
        "Close training before unsupervised work starts.",
        "Practice emergency steps under supervision.",
        "Assess rare tasks with simulations.",
        "Pair trainees with experienced readers.",
        "Document questions training uncovered.",
        "Refresh when equipment changes.",
        "Complete only an outstanding debt: training nobody required, "
        "or already dated, refuses completion, so investigate the "
        "record instead of overwriting the first honest date.",
        "Seed practice runs with the faults the change was written to "
        "catch -- borderline counts, a mislabelled packet, a failing "
        "check -- and watch the trainee disposition each one.",
        "Train cover and deputy staff to the same standard as the "
        "primary operator; absence is when an untrained reader is most "
        "likely to be handed the work.",
        "Re-train when the form, equipment, or software around a "
        "procedure changes, even if the governing text itself did not, "
        "because the step as performed has changed.",
        "Audit the first batches worked after training for the exact "
        "errors the revision targeted, and feed what survives back to "
        "the owner as review evidence.",
    ),
    "periodic_review": (
        "Start from the review queue sixty days out, while re-reading "
        "is a diary entry, not a confession.",
        "Re-read against current practice, audit findings, and "
        "incidents since the last version took effect.",
        "Decide plainly: reaffirm through a successor, revise, or "
        "withdraw with the reason recorded.",
        "An overdue review still governs; do not let staff improvise "
        "around text nobody has re-checked.",
        "Check acknowledgement coverage before reaffirming; unread "
        "procedures need readers, not new dates.",
        "Clear stale training debts the review uncovers; they are "
        "findings about the last change.",
        "Set the next review date from evidence: fast-moving practice " "earns a shorter leash.",
        "Re-read live texts before their due dates.",
        "Overdue reviews outrank new drafting each week.",
        "Withdraw obsolete texts with reasons recorded.",
        "Compare text with audit findings since effect.",
        "Ask readers where the procedure slows real work.",
        "Shorten review leashes for fast-moving practice.",
        "Reaffirm only with coverage and training current.",
        "Plan successor drafting before the due date.",
        "Sample records the procedure produced last year.",
        "Interview readers who signed but never use it.",
        "Merge overlapping texts where owners agree.",
        "Retire forms whose fields nobody reads.",
        "Report overdue reviews to management monthly.",
        "Check cited regulations still apply.",
        "Review forms for fields nobody completes.",
        "Ask whether the document still needs to exist.",
        "Update owners when people change roles.",
        "Set review dates avoiding harvest peaks.",
        "Read incident logs since last review.",
        "Check forms still capture needed evidence.",
        "Merge texts owners agree overlap.",
        "Retire instructions for retired equipment.",
        "Plan training for the successor early.",
        "Pull usage evidence into the re-read: how often the text was "
        "invoked, deviations raised, near misses, and questions readers "
        "asked since it took effect.",
        "Compare the text against the current edition of every external "
        "standard it cites; a superseded citation is a revision trigger "
        "even when bench practice feels unchanged.",
        "Read the lineage depth before reaffirming: a long chain of "
        "patched successors may need a clean rewrite rather than one "
        "more amendment layered on amendments.",
        "Confirm the owner still holds the role and the stale load they "
        "carry is realistic; reassign ownership at review, not after a "
        "missed due date exposes the gap.",
        "Reset the next interval from observed change: repeated "
        "returns, incidents, or fast-moving standards shorten the "
        "leash; stable practice with clean audits earns a longer one.",
    ),
    "quality_control": (
        "Sample records against the procedure that created them.",
        "Check bench copies match the governing version label.",
        "Audit signatures for backdating and duplicate names.",
        "Verify training dates follow signature dates.",
        "Confirm withdrawn texts no longer sit on benches.",
        "Read overdue reviews beside incident reports.",
        "Test that staff can find emergency steps quickly.",
        "Compare form fields with data actually entered.",
        "Check indexes point at successors, not predecessors.",
        "Report document health beside collection health.",
        "Spot-check signatures against staff lists.",
        "Verify bench copies weekly in busy areas.",
        "Audit training dates against shift records.",
        "Check withdrawn texts are truly gone.",
        "Review overdue documents with management.",
        "Audit bench copies in every area.",
        "Sample signatures each quarter.",
        "Verify training records against rosters.",
        "Check indexes after every handover.",
        "Report document health annually.",
        "Work the portfolio worst-first by grade: an overdue review "
        "costs more than unsigned readers, which costs more than owed "
        "training, so clear deductions in that order.",
        "Flag in-review texts with no review date planned and drafts "
        "with no notes; both are graded faults that are cheap to fix "
        "before approval day.",
        "Check every successor in flight still has an effective "
        "predecessor; a predecessor withdrawn early strands the "
        "handover and must be resolved before effect is attempted.",
        "Hunt imported or legacy records for dates the gates would now "
        "refuse -- signatures before effect, training before signing, "
        "future-dated completions -- and correct them openly.",
        "Reconcile the register against point-of-use copies after each "
        "handover, sampling walls, bench folders, and shared drives "
        "where obsolete printouts survive.",
    ),
    "records": (
        "File approvals with the version they authorised.",
        "Keep review comments until the successor closes them.",
        "Archive superseded texts with signatures intact.",
        "Record withdrawal reasons where readers will find them.",
        "Index documents by area, owner, and review date.",
        "Retain training evidence for the audit cycle.",
        "Log handover dates beside predecessor codes.",
        "Summarise coverage and stale training monthly.",
        "Keep version chains readable from root to head.",
        "Back up the register before bulk imports.",
        "Store approvals where auditors expect them.",
        "Keep chains intact when codes change.",
        "Summarise document health for annual review.",
        "Protect registers from accidental overwriting.",
        "Export coverage for funder reporting.",
        "Keep approval evidence with each version.",
        "Preserve chains when titles change.",
        "Export registers for external audits.",
        "Protect archives from silent editing.",
        "Summarise stale load for management.",
        "Treat notes as append-only narrative: return reasons and "
        "withdrawal reasons accumulate in the text, and earlier wording "
        "is never overwritten to tidy the story.",
        "Export the register together with its acknowledgements, so an "
        "auditor can reconstruct who signed which version without "
        "joining files by guesswork.",
        "Record metadata revisions -- title, version label, owner, "
        "review date -- with the fields changed, because identity "
        "history is part of the audit trail.",
        "Remember identity fields never move: code, type, area, and "
        "predecessor are fixed at creation, so a genuinely different "
        "instruction starts as a new document.",
        "Place superseded texts and their signatures under retention or "
        "legal hold when donor terms or an open audit require it; "
        "archive life is not a deletion queue.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "controlled document": "An approved instruction under version control, with an owner "
    "and a review date.",
    "procedure": "The approved way a whole task is done, start to finish.",
    "work instruction": "Bench-level steps for one part of a procedure.",
    "form": "A controlled template whose fields are themselves instruction.",
    "policy": "A commitment management states and will be held to.",
    "manual": "Procedures gathered into the reference handed to new staff.",
    "version label": "The citable edition mark, such as 3.2, staff quote.",
    "draft": "Being written; governs nothing and collects no signatures.",
    "in review": "With a second reader, awaiting approval or return.",
    "effective": "In force today; the version staff must follow.",
    "superseded": "Retired by a successor in the same handover move.",
    "withdrawn": "Stopped without a successor, reason kept in notes.",
    "acknowledgement": "A named, dated signature against an effective text.",
    "review due date": "The day by which the owner must re-read the text.",
    "owner": "The named person answering for wording and review.",
    "area": "The work domain a document governs, such as storage.",
    "successor": "The new version declaring an older one predecessor.",
    "predecessor": "The live version a successor retires at handover.",
    "handover": "Effect and supersession in one transaction.",
    "live title": "A title already governing in the same area.",
    "coverage": "Signatures collected against an effective text.",
    "training debt": "Required teaching not yet dated complete.",
    "stale training": "Teaching owed beyond the stale threshold.",
    "review queue": "Live texts approaching their review dates.",
    "overdue review": "A governing text past its re-read date.",
    "return reason": "Why review sent a draft back for rework.",
    "version chain": "Successors linked back to the first edition.",
    "bench copy": "Printed text where work happens, kept current.",
    "corridor edit": "Unrecorded change nobody approved or signed.",
    "reaffirm": "Review decision keeping a text in force.",
    "diary entry": "A review booked before it becomes overdue.",
    "governing text": "The effective version staff must follow.",
    "signature date": "The day a reader certified a version.",
    "completion date": "The day required teaching was finished.",
    "withdrawal reason": "Why a text stopped governing, kept forever.",
    "audit finding": "Evidence a review must answer in wording.",
    "incident": "An event testing whether procedure was followed.",
    "new reader": "Staff meeting a procedure for the first time.",
    "reading time": "Paid time given to study a governing text.",
    "accessible format": "Version a reader can actually use.",
    "agency staff": "Temporary workers still bound by procedures.",
    "observed run": "Practice watched before training completes.",
    "trainer": "Person who taught and can attest completion.",
    "refresher": "Re-teaching for rarely used procedures.",
    "retention": "How long records a form creates are kept.",
    "searchable heading": "Words staff would type to find a step.",
    "emergency step": "Action needed in seconds, placed first.",
    "role": "Responsibility named by job, not by person.",
    "current edition": "The standard version in force today.",
    "review interval": "Time between periodic re-reads.",
    "index": "Register linking titles to governing versions.",
    "archive": "Retired texts kept readable as history.",
    "review comment": "Reviewer note closed before effect.",
    "shift lead": "Person briefing each shift on changes.",
    "paid shift": "Work time where reading is legitimate work.",
    "safety procedure": "Text whose unsigned state is urgent.",
    "real equipment": "The actual kit training must use.",
    "attendance": "Presence, which alone proves no learning.",
    "sample record": "Output checked during periodic review.",
    "overlap": "Two texts governing the same step twice.",
    "unused form": "Template whose fields nobody reads.",
    "monthly report": "Overdue reviews shown to management.",
    "controlled copy": "Printed version tracked against the register.",
    "uncontrolled copy": "Printout nobody promises is current.",
    "effective date": "Day a version starts governing work.",
    "review warning": "Window before due date when queueing starts.",
    "training stale days": "Age after which teaching debt is stale.",
    "staff name": "Reader identity as signed, case-insensitive.",
    "duplicate signature": "Second signing by same person, refused.",
    "area owner": "Person answering for documents in an area.",
    "doc type": "Procedure, instruction, form, policy, or manual.",
    "version history": "Chain of editions with handover dates.",
    "approval gate": "Review step before a text can govern.",
    "return path": "Route from review back to draft with reasons.",
    "signing queue": "Readers still owing acknowledgement.",
    "teaching queue": "Signatures still owing training.",
    "document health": "Coverage, review, and training read together.",
    "stale draft": "Draft ageing without review submission.",
    "reviewer diary": "Time booked to re-read governing texts.",
    "practice drift": "Work diverging from written procedure.",
    "audit trail": "Record of who approved, signed, and taught.",
    "funder evidence": "Proof documents govern as claimed.",
    "quarantine procedure": "Text governing condemned material handling.",
    "storage procedure": "Text governing vault conditions and checks.",
    "viability procedure": "Text governing germination testing practice.",
    "distribution procedure": "Text governing seed leaving the bank.",
    "regeneration procedure": "Text governing grow-outs and harvest.",
    "safety instruction": "Bench steps protecting people first.",
    "equipment instruction": "Steps for one machine or instrument.",
    "record form": "Template capturing evidence of work done.",
    "checklist form": "Steps ticked as a task proceeds.",
    "log sheet": "Dated entries proving routine checks happened.",
    "governing version": "Edition currently in force for an area.",
    "retired version": "Superseded or withdrawn edition kept as history.",
    "draft version": "Edition being written, governing nothing.",
    "review version": "Edition with a second reader awaiting decision.",
    "signature coverage": "Share of readers who signed a version.",
    "training coverage": "Share of required teaching completed.",
    "owner workload": "Open documents and stale load per owner.",
    "area breakdown": "Documents counted by governing area.",
    "type breakdown": "Documents counted by procedure or form type.",
    "review horizon": "Future quarters when reviews fall due.",
    "signing pace": "Acknowledgements accumulating over time.",
    "lineage depth": "Versions in a supersession chain.",
    "root document": "First edition a chain descends from.",
    "head document": "Latest edition in a version chain.",
    "stale signature": "Signing older than the current version.",
    "unsigned reader": "Staff member owing acknowledgement.",
    "untrained reader": "Signer still owing required teaching.",
    "document register": "Index of controlled texts and owners.",
    "approval record": "Who authorised a version and when.",
    "review record": "Evidence a periodic re-read happened.",
    "withdrawal record": "Reason and date a text stopped governing.",
    "handover record": "Predecessor retired as successor took effect.",
    "coverage gap": "Effective text lacking reader signatures.",
    "training gap": "Required teaching not yet completed.",
    "review gap": "Governing text past its re-read date.",
    "owner gap": "Document with nobody answering for it.",
    "title clash": "Live rival with same title in an area.",
    "version label clash": "Two editions claiming one label.",
    "bench audit": "Checking printed copies against register.",
    "signature audit": "Checking signers against staff lists.",
    "training audit": "Checking completion dates against shifts.",
    "document audit": "Checking register against governing reality.",
    "annual review": "Yearly reading of document health.",
    "monthly queue": "Reviews and training chased each month.",
    "weekly queue": "Stale approvals and signatures chased weekly.",
    "daily queue": "Safety procedures unsigned today.",
    "escalation": "Raising stale document load to management.",
    "reaffirmation": "Review keeping a text governing unchanged.",
    "revision": "Successor drafting after periodic review.",
    "retirement": "Withdrawal or supersession ending governance.",
    "step number": "Citable position of one instruction.",
    "warning": "Caution placed before a guarded step.",
    "abbreviation": "Short form defined at first use.",
    "completion record": "Evidence a procedure was finished.",
    "duplicate instruction": "Same step governed by two texts.",
    "workplace walk": "Reviewer reading where work happens.",
    "calibrated equipment": "Kit whose readings can be trusted.",
    "waste route": "Path condemned material leaves by.",
    "affected role": "Job changed by a new version.",
    "review decision": "Recorded outcome of a comment.",
    "audit week": "Period reviews should not collide with.",
    "citable code": "Unique identifier staff can quote.",
    "trainer briefing": "Preparing teachers before readers.",
    "wall chart": "Posted summary kept current at handover.",
    "change summary": "What differs from the last version.",
    "refusal reason": "Why a reader would not sign.",
    "safety queue": "Unsigned safety texts chased first.",
    "staff list": "Current names signatures verify against.",
    "role coverage": "Signatures grouped by job role.",
    "supervised practice": "Emergency steps watched by trainer.",
    "simulation": "Rare task rehearsed without real risk.",
    "experienced reader": "Signer who can pair with trainees.",
    "training question": "Gap teaching uncovered in wording.",
    "equipment change": "Trigger for refresher training.",
    "redline": "Marked-up draft showing exactly what wording changed.",
    "clean copy": "Successor text with all review marks resolved.",
    "change request": "Recorded proposal that starts a revision.",
    "impact assessment": "Who and what a wording change affects.",
    "deviation permit": "Time-limited, approved departure from a text.",
    "point-of-use copy": "Copy kept where the work is actually done.",
    "master list": "Register view of every governing version.",
    "obsolete marking": "Stamp showing a copy no longer governs.",
    "read-and-understand": "Acknowledgement without observed training.",
    "competency check": "Observed proof a reader can perform a step.",
    "electronic signature": "System-recorded signing with identity and date.",
    "print-on-demand": "Copy printed from the register when needed.",
    "legal hold": "Retention freeze while audit or dispute is open.",
    "retention schedule": "How long each record class is kept.",
    "external reference": "Standard or permit a procedure cites.",
    "translation master": "Source text translations are checked against.",
    "identity field": "Code, type, area, or predecessor; fixed at creation.",
    "preview blocker": "Named reason a gated move would be refused.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Can a draft become effective without review?",
        "No. Only an in-review document takes effect, so a second "
        "reader always tests the wording first.",
    ),
    (
        "What happens to the old version at handover?",
        "The declared predecessor becomes superseded in the same "
        "transaction; there is never a day with two governors.",
    ),
    (
        "Why was my document refused as a duplicate title?",
        "Another effective document already carries that title in the "
        "area. Supersede it explicitly or retitle yours.",
    ),
    (
        "Can staff sign a document before it takes effect?",
        "No. Signatures certify the governing text, and a draft may "
        "change before it ever governs.",
    ),
    (
        "I signed last version; must I sign the successor?",
        "Yes. Each effective version collects its own signatures, "
        "because the change is what you are certifying.",
    ),
    (
        "Does signing mean training is done?",
        "Only when no training was required. Flagged training is dated "
        "separately, when you can do the step unaided.",
    ),
    (
        "Our review date passed; is the procedure still live?",
        "Yes, and flagged overdue. Staff keep following it while the "
        "owner re-reads, revises, or withdraws it openly.",
    ),
    (
        "How do we retire a form nobody uses any more?",
        "Withdraw it with the reason recorded. The text stays readable "
        "as history; it simply stops governing.",
    ),
    (
        "Who owns a document with no named owner?",
        "Nobody, which is the finding. Every controlled text needs one "
        "person answering for wording, review, and readers.",
    ),
    (
        "Can two areas share one procedure title?",
        "Yes. The live-title gate is per area, because storage and "
        "quarantine may govern different work under one name.",
    ),
    (
        "What if training reveals the procedure is wrong?",
        "Return the document through review and revise it. Corridor "
        "edits leave signatures certifying text nobody approved.",
    ),
    (
        "When should successor drafting start?",
        "Before the review due date, while readers and incidents since "
        "effect can still shape the next version calmly.",
    ),
    (
        "Must agency staff sign procedures?",
        "Yes, while they do the work. Temporary status changes "
        "employment, notthe governing text or its risks.",
    ),
    (
        "Can I sign for a colleague who read it?",
        "No. A signature certifies one named reader; signing for "
        "anotherfalsifies the coverage record.",
    ),
    (
        "What if I disagree with a procedure?",
        "Raise it through review with evidence. Until revised, the "
        "effectivetext governs the work.",
    ),
    (
        "How long are signatures kept?",
        "With the version they certify, through its archive life, so "
        "audits canreconstruct who was taught.",
    ),
    (
        "Does a form need acknowledgement?",
        "When its fields are instruction, yes. Templates that guide "
        "decisionsgovern like procedures.",
    ),
    (
        "Who chases overdue reviews?",
        "The owner first, management monthly. Overdue governing texts "
        "are astanding audit finding.",
    ),
    (
        "Can review dates be extended quietly?",
        "No. Reaffirm through a successor or revise openly; quiet "
        "extensionserase the review promise.",
    ),
    (
        "What happens after an incident?",
        "The governing procedure is re-read against what happened, and "
        "trainingdebts are closed promptly.",
    ),
    (
        "Can a successor take effect from next Monday?",
        "No. The effective date records when staff truly came under the "
        "text and a future date is refused; approve it when the bench "
        "is ready to work under it.",
    ),
    (
        "Why was effect refused over the review date?",
        "A review due date is required before effect and must fall "
        "after the effective date; a date on or before effect leaves "
        "the text born overdue.",
    ),
    (
        "Our predecessor was withdrawn before handover. Now what?",
        "Only an effective document can be superseded, so the successor "
        "is blocked. Draft it as a fresh document, or restore "
        "governance through a new effective text first.",
    ),
    (
        "Can I fix the area or type while revising a draft?",
        "No. Code, type, area, and predecessor are identity fields "
        "fixed at creation; metadata revision covers title, version "
        "label, owner, review date, and notes only.",
    ),
    (
        "Can we withdraw a document that is in review?",
        "Return it to draft first, with the reviewer reason recorded, "
        "then withdraw the draft with its reason. Withdrawal never "
        "silently cancels a live review.",
    ),
    (
        "Why was my training completion date refused?",
        "Completion needs training flagged as required at signing, "
        "dated on or after the signature and not in the future; an "
        "unrequired or predating date is refused.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
