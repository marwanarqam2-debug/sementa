"""CAPA guidance: how audits are run and findings are closed here.

The checklists follow one audit from calendar to management
review, written for the people who actually carry each phase:
the quality lead planning coverage, the auditor in the vault,
the finding owner whose corrective action has to survive a
second pair of eyes. They exist because audit programmes fail
in predictable places -- scopes chosen for convenience, findings
written too vaguely to verify, due dates agreed without asking
whether the fix needs a procurement cycle, verification treated
as a signature instead of a check. Each phase names the small
jobs that stop those failures while they are still cheap.

The glossary fixes the words before argument starts: severity
is consequence, resolution is a claim, verification is closure,
and an observation is not a failed finding but an early warning
the bank asked for. The questions are the ones new staff and
finding owners ask first, answered the way the register enforces
them, so training and the software cannot drift apart.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Choose scope from evidence: repeat areas, overdue findings, "
        "and last year's outcomes outrank convenience.",
        "Name the auditor and confirm independence from the area under "
        "examination before dates are agreed.",
        "Set the scheduled date with the audited team present; surprise "
        "is for stock counts, not quality audits.",
        "Record the plan in the register the day it is agreed, so a "
        "slipped audit is visible rather than forgotten.",
        "Agree what evidence will be sampled: lots, records, "
        "distributions, or people, and how many of each.",
        "Check open findings from earlier audits in this scope; the new "
        "audit should test whether old fixes held.",
        "Schedule audits across the year so no area goes unexamined for long.",
        "Name the auditor and confirm they do not own the area being audited.",
        "Set the scheduled date with the area team, not at them.",
        "Decide internal, external, accreditation, or partner before scoping.",
        "Read the last audit of this area and its unverified findings first.",
        "Write scope reasoning in the notes while planning, not from memory later.",
        "Build the sample as strata, not a heap: base and active "
        "packets, recent distributions, overdue viability tests, and "
        "lots handled by seasonal staff each contribute cases, so a "
        "clean average cannot hide a weak corner.",
        "Pin the audit criteria before fieldwork: name the SOP "
        "revision, donor or depositor terms, permit conditions, and "
        "genebank standard clause each test will judge against, with "
        "the dates those versions took effect.",
        "Agree containment authority in the plan: who may halt "
        "distribution, quarantine packets, or suspend a procedure "
        "mid-audit if a critical defect surfaces, and how that decision "
        "reaches the vault team the same day.",
        "Time at least part of the programme to observe peak work -- "
        "harvest intake, regeneration sowing, or a distribution "
        "dispatch -- because controls that hold in a quiet week often "
        "fail under seasonal load.",
        "Check auditor competence for the scope, not only independence: "
        "taxonomy, seed health, viability testing, and chamber "
        "engineering each need an auditor who can tell a plausible "
        "answer from a correct one.",
        "Reserve verification capacity and a contingency budget when "
        "the audit is planned; findings whose fixes need parts, "
        "calibration, or overtime stall when nobody funded the "
        "follow-through.",
    ),
    "preparation": (
        "Pull the register extracts the auditor will sample from and "
        "freeze them; evidence that moves mid-audit convinces nobody.",
        "Brief the audited team on scope, dates, and escort duties " "without rehearsing answers.",
        "Confirm access: vault keys, chamber logs, distribution "
        "paperwork, and the people who do the work daily.",
        "Read the previous audit of this area and its verified "
        "findings; recurrence is the first thing to test.",
        "Prepare finding codes and severity definitions so fieldwork "
        "notes land in the register the same day.",
        "Pull the records the audit will sample before fieldwork starts.",
        "Agree evidence access: chambers, packets, logs, and people.",
        "Brief the area team on scope, dates, and what findings mean.",
        "Prepare the finding severity definitions to share at opening.",
        "Check safety requirements for entering storage and facilities areas.",
        "Confirm how corrective actions will be owned and dated afterwards.",
        "Reconcile the frozen extract against independent totals -- "
        "shelf census, distribution log, viability queue -- before "
        "sampling; a register that disagrees with its neighbours is "
        "itself a finding waiting to be written.",
        "Assemble a traceability pack for each sampled accession: "
        "passport data, harvest and drying records, packet history, "
        "viability results, and every distribution, so gaps show as "
        "missing links rather than anecdotes.",
        "Pre-read the incident, complaint, deviation, and "
        "chamber-excursion logs since the last audit of this area; "
        "audits that only reread the previous audit miss the failures "
        "the building already announced.",
        "Agree how evidence will be kept: photographs, logger "
        "downloads, and copies of bench sheets are indexed to finding "
        "codes, and suspect seed taken for testing gets a "
        "chain-of-custody label.",
        "Confirm entry requirements for quarantine, seed-health, and "
        "chemical areas -- protective equipment, decontamination, "
        "allergen dust controls, and escort rules -- so fieldwork is "
        "not turned away at the door it came to examine.",
        "Test the auditor's own kit beforehand: scanner, torch, "
        "calibrated thermometer, and camera; an audit that cannot read "
        "a barcode or prove a chamber temperature produces opinions, "
        "not evidence.",
    ),
    "fieldwork": (
        "Start the audit in the register on the day fieldwork begins; "
        "the conducted date anchors every due date after it.",
        "Sample against the frozen extract, and record what was " "sampled, not only what failed.",
        "Write each finding as observed fact: what was seen, where, and "
        "which procedure or standard it breaks.",
        "Grade severity by consequence to seed, data, or trust, never "
        "by how awkward the conversation will be.",
        "Agree owner and due date with the person who will do the work, "
        "checking procurement and season constraints.",
        "Raise findings during fieldwork while evidence is fresh; the "
        "report can add late findings, but memory decays.",
        "Record the conducted date the day fieldwork actually happens.",
        "Sample records the team did not choose for you.",
        "Follow one packet end to end through the area being audited.",
        "Interview the person who does the work, not only their manager.",
        "Note good practice as observations so it survives staff changes.",
        "Raise findings during fieldwork, not as surprises at closing.",
        "Trace in both directions: follow a distributed sample back to "
        "its mother lot and harvest record, then follow a harvested lot "
        "forward to packets and recipients; breaks usually sit at the "
        "joins between teams.",
        "Examine the handoffs explicitly -- intake to drying, drying to "
        "packaging, packaging to vault, vault to dispatch -- and ask "
        "each side who checks the other's work; unowned joins are where "
        "identity errors breed.",
        "Reperform a few calculations on the spot: germination "
        "percentages, moisture conversions, packet quantities against "
        "lot balances; arithmetic nobody rechecks drifts quietly for "
        "years.",
        "Ask operators to show the last exception they handled, not the "
        "standard case; the workaround for a broken sealer or a missing "
        "permit reveals the real procedure faster than the SOP does.",
        "Inspect rejected, quarantined, and discarded material and its "
        "waste route, not only accepted stock; a bank that audits only "
        "its successes cannot see what its controls actually caught.",
        "Record objective evidence with identifiers -- accession and "
        "packet codes, chamber and shelf, SOP clause, logger timestamp, "
        "and the sample denominator -- so the finding can be retested "
        "without the auditor present.",
    ),
    "findings": (
        "Check every finding names one defect, one owner, and one due "
        "date; bundled findings verify badly.",
        "Confirm the area records where the defect lives, even when the "
        "audit scope was somewhere else.",
        "Test due dates against reality: a fix needing new equipment "
        "cannot land inside a fortnight.",
        "Read descriptions as the verifier will: could a stranger tell, "
        "from these words, whether the fix worked?",
        "Separate observations from minors honestly; inflating severity "
        "to get attention devalues the critical grade.",
        "Grade severity by risk to the collection, not by embarrassment.",
        "Write findings so a stranger could re-find the evidence.",
        "Set due dates by severity: critical first, observations last.",
        "Name one owner per finding; shared ownership means no ownership.",
        "Separate the finding from the corrective action it demands.",
        "Check repeat areas: a third finding in one area is a system problem.",
        "Write each finding in three parts: the requirement, the "
        "evidence seen, and the gap between them, quantified as "
        "affected cases out of cases sampled and the period over which "
        "the defect ran.",
        "Assess impact on the material separately from the procedural "
        "gap: viability lost, identity doubted, seed health "
        "compromised, distributions made without valid permits, or "
        "safety duplicates left unmade.",
        "Split the response into containment now, correction of the "
        "instances found, corrective action on the cause, and "
        "preventive action elsewhere, each with its own owner and date "
        "instead of one blurred promise.",
        "Cross-reference findings that share a theme under a systemic "
        "heading while keeping individual owners; the pattern deserves "
        "management attention without dissolving personal "
        "accountability.",
        "Have a second auditor or the quality lead calibrate every "
        "critical and major grading, and record any downgrade with its "
        "reasoning; severity negotiated down in the corridor is "
        "severity lost.",
        "State the defect and its consequence without prescribing the "
        "only acceptable fix where engineering or staffing options "
        "exist; owners who choose the method defend it better at "
        "verification.",
    ),
    "corrective_action": (
        "Start the finding when work begins, not when it ends; "
        "in_progress is how managers see the load moving.",
        "Fix the cause the finding proved, not only the instance the auditor sampled.",
        "Write the corrective action as what changed, where, and from "
        "when, so verification is a check, not an interview.",
        "Resolve with the date the fix actually landed; late and honest "
        "beats backdated and tidy.",
        "If the due date will slip, renegotiate with the auditor before "
        "it passes, while it is still a conversation.",
        "Fix the cause, not only the instance the auditor sampled.",
        "Record the corrective action text before marking resolved.",
        "Date resolution when the fix landed, not when it was promised.",
        "Tell the verifier what evidence shows the fix working.",
        "Escalate overdue actions before they quietly become normal.",
        "If the fix needs budget, say so in the action and chase the decision.",
        "Pursue root cause past the first human error: test whether the "
        "procedure was ambiguous, training absent, workload impossible, "
        "equipment unfit, or the software allowed the mistake, and keep "
        "the evidence for the cause chosen.",
        "Run an extent-of-condition lookback to the last point where "
        "the process is known to have been good, listing every lot, "
        "packet, test, and distribution touched since; fixing the "
        "sampled instance leaves its siblings at risk.",
        "Put interim containment in place while the permanent fix is "
        "built: hold distributions, quarantine suspect packets, add a "
        "second-person check, or suspend the faulty step, and date when "
        "containment will be reviewed.",
        "Define effectiveness criteria before implementing: the metric, "
        "the sample size, the operating period, and the threshold that "
        "will count as success, agreed with the verifier while "
        "disagreement is still cheap.",
        "Route the change through change control: revise the SOP and "
        "forms, validate any software or label change, withdraw "
        "obsolete copies, and train affected staff before the effective "
        "date, not after the first failure.",
        "Extend preventive action to sister processes, species groups, "
        "or sites sharing the cause, or record with evidence why they "
        "are not exposed; a fix that stops at one bench invites the "
        "same finding next door.",
    ),
    "verification": (
        "Verify as someone other than the owner; self-verification is "
        "the one shortcut the register refuses outright.",
        "Re-sample the evidence the finding cited; a procedure "
        "rewritten on paper is not yet a procedure followed.",
        "Check the fix survived contact with ordinary work, not only " "the week it was installed.",
        "Record the verified date when the check happened, even if the "
        "paperwork catches up later.",
        "If the fix failed, say so and raise a new finding; recurrence "
        "recorded honestly is how systems improve.",
        "Verifier must differ from owner; self-verification proves nothing.",
        "Verify against evidence, not against the owner's assurance.",
        "Check the fix held over time, not only on the day it landed.",
        "Record verified date at or after resolution, never before.",
        "Send failed verifications back with the gap named precisely.",
        "Close the loop with the auditor who raised the finding.",
        "Verify effectiveness after enough real operating cycles -- a "
        "full intake season, a dispatch round, a viability testing "
        "batch -- not merely that the new form exists; implementation "
        "evidence and outcome evidence are different things.",
        "Draw a fresh sample from different strata than the original "
        "audit used, including cases handled by staff who were not "
        "retrained first; verifying on the showcase examples proves the "
        "showcase.",
        "Check for unintended consequences of the fix: drying queues "
        "lengthening, distribution delays, new workarounds at the "
        "bench, or a second-person check that has decayed into a "
        "signature.",
        "Inspect only records created after the change took effect and "
        "interview the people now doing the work; pre-change paperwork "
        "and the owner's summary cannot show the new practice holding.",
        "Confirm the lookback actually closed: affected recipients "
        "notified or supplied replacement seed, permits amended, "
        "suspect packets retested or discarded, with each disposition "
        "recorded against the finding.",
        "If the agreed effectiveness threshold is not met, refuse "
        "verification and require a revised action with a new "
        "monitoring period; extending observation is honest, verifying "
        "hope is not.",
    ),
    "closure": (
        "Complete the audit only with an outcome its unverified "
        "findings permit; the register enforces the gates.",
        "Append closing notes while the auditor's reasoning is still "
        "quotable; future audits will read them first.",
        "Confirm every finding has an owner and due date before the "
        "audit leaves the in_progress list.",
        "Share the outcome and findings with the audited team and "
        "management in the same week, not the same quarter.",
        "Diary the follow-up: conditional outcomes and major findings "
        "deserve a dated check that fixes landed.",
        "Record outcome honestly: pass, conditional, or fail.",
        "Pass requires no unverified major or critical findings standing.",
        "Conditional names what must still be verified and by when.",
        "Fail is information, not disgrace; hiding it is the disgrace.",
        "Share the outcome with everyone the findings touch.",
        "Schedule the follow-up audit before closing this one.",
        "Close with residual risk stated plainly: what exposure remains "
        "under a conditional outcome, who in collection management "
        "accepts it, and the date by which that acceptance expires or "
        "is revisited.",
        "Archive a single indexed audit pack -- plan, criteria "
        "versions, sample list, evidence, findings, corrective actions, "
        "and verification records -- retrievable by a future auditor "
        "without hunting through inboxes.",
        "Record the disclosure decision where distributed material, a "
        "safety duplicate, or a partner's deposit was implicated: who "
        "was told, what they were told, or why notification was judged "
        "unnecessary.",
        "Feed outcomes into the risk register, the next audit "
        "programme, and SOP review dates before the audit is filed; a "
        "closed audit that changes no plan was an expensive diary "
        "entry.",
        "Transfer good practice found during fieldwork to named "
        "adopters in other teams with a date, so an observation about "
        "one bench becomes standard work rather than a compliment.",
        "Check for orphaned actions at closure: owners who have left, "
        "budget codes closed, and equipment orders cancelled each get a "
        "named successor or an explicit decision to stop.",
    ),
    "management_review": (
        "Read the heatmap before the anecdotes: area and severity "
        "counts show where exposure actually sits.",
        "Interrogate repeat areas first; a second failure in one area "
        "is a system asking for redesign, not another promise.",
        "Review owner workload before assigning new findings; nine open "
        "actions on one curator is a staffing finding.",
        "Compare outcomes by audit type; internal passes beside "
        "external conditionals mean internal grading is drifting.",
        "Clear stale and overdue findings by escalation or honest "
        "renegotiation, never by quietly moving dates.",
        "Feed the next audit plan from this review, closing the loop "
        "the programme exists to close.",
        "Read severity by area as a heatmap, not a list of anecdotes.",
        "Review overdue findings with owners present and dates agreed.",
        "Compare outcomes by audit type for auditor calibration drift.",
        "Fund corrective actions that repeat across areas first.",
        "Track verification queue age; resolved is not the same as verified.",
        "Report audit health beside collection health, every quarter.",
        "Trend findings by cause category -- procedure design, "
        "training, equipment, capacity, data entry, supervision -- "
        "beside area and severity; cause trends tell management what to "
        "fund, area trends only where to worry.",
        "Review ageing as a distribution, not an average: the oldest "
        "decile of unverified findings and the verification lag after "
        "resolution show the tail that averages politely conceal.",
        "Track recurrence after verification as a headline measure; a "
        "programme closing findings quickly while the same defects "
        "return is processing paperwork, not improving the bank.",
        "Put resource decisions on the record: staffing, chamber "
        "maintenance, calibration backlog, and software fixes tied to "
        "findings are funded, deferred with accepted risk, or refused "
        "-- never left as ambient intention.",
        "Compare where internal audits find defects with where "
        "complaints, incidents, and external audits find them; a "
        "mismatch marks the programme's blind spots more honestly than "
        "its coverage map.",
        "Review preventive actions and the change-control backlog "
        "separately from corrections, because the forward-looking work "
        "is always the first crowded out by urgent repairs.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "quality audit": "a planned examination of one area of the bank's work by a "
    "named auditor, ending in a recorded outcome",
    "scope area": "what an audit set out to examine: storage, viability, "
    "documentation, distribution, safety, or facilities",
    "finding": "one defect an audit proved, with severity, owner, and due "
    "date; the unit corrective action is tracked in",
    "area": "where a finding's defect lives, which may differ from the "
    "scope of the audit that found it",
    "observation": "a weakness worth naming before it bites; blocks no outcome, "
    "but still tracked to verification",
    "minor finding": "a procedure not followed where seed, data, and trust escaped harm",
    "major finding": "a procedure not followed where seed, data, or trust was put at "
    "risk; blocks a pass while unverified",
    "critical finding": "harm done or imminent; blocks pass and conditional outcomes "
    "alike while unverified",
    "corrective action": "what the owner changed to fix the cause, written so a verifier "
    "can check it without an interview",
    "owner": "the named person who owes the corrective action by the due "
    "date; a team is not an owner",
    "resolution": "the owner's claim that the fix landed, with its date; a claim, not closure",
    "verification": "an independent check, by someone other than the owner, that "
    "the corrective action actually worked",
    "segregation": "the rule that owner and verifier differ, so no one marks their own homework",
    "outcome": "the audit's judgement: pass, conditional on dated corrective " "actions, or fail",
    "conditional pass": "the scope met the bar subject to majors closing on schedule; "
    "never available beside a critical",
    "overdue": "unverified past the due date, resolved claims included; "
    "verification stops the clock, claims do not",
    "stale finding": "unverified long after the audit proved it, signalling "
    "escalation or quiet forgetting",
    "repeat area": "an area collecting findings across distinct audits, evidence "
    "of a system rather than an incident",
    "accreditation audit": "External examination against a published standard.",
    "audit outcome": "Pass, conditional, or fail, recorded at completion.",
    "awaiting verification": "Resolved finding waiting for an independent verifier.",
    "conditional outcome": "Outcome allowed with minor findings still unverified.",
    "conducted date": "Day fieldwork happened, which may precede the schedule.",
    "fix record": "The fix an owner records before a finding resolves.",
    "critical severity": "Risk demanding immediate action; blocks pass and conditional.",
    "due date": "Day a finding must be verified by, set at raising.",
    "external audit": "Examination by auditors outside the seed bank.",
    "fieldwork": "The examining itself: records, rooms, packets, people.",
    "finding owner": "One named person answerable for the corrective action.",
    "heatmap": "Severity counted by scope area, showing where risk clusters.",
    "internal audit": "Examination by the bank's own staff, outside the area.",
    "major severity": "Serious gap; blocks a pass until verified fixed.",
    "minor severity": "Small gap; conditional outcomes may carry it briefly.",
    "observation severity": "Good practice or improvement idea, lowest severity.",
    "overdue finding": "Unverified past due date, resolved ones included.",
    "partner audit": "Examination tied to a partner or depositor agreement.",
    "recurring area": "Scope area collecting findings audit after audit.",
    "resolved": "Owner claims the fix landed, with action and date recorded.",
    "schedule variance": "Conducted date minus scheduled date, signed honestly.",
    "scope": "The areas one audit set out to examine, stated at planning.",
    "severity": "Observation, minor, major, or critical, graded by risk.",
    "ageing finding": "Unverified long after the audit; escalates or evaporates.",
    "unverified": "Not yet independently checked, whatever the owner claims.",
    "verification queue": "Resolved findings waiting on a verifier's evidence check.",
    "verified": "Independent check passed; the finding is closed for good.",
    "verifier": "Person checking the fix, never the finding's owner.",
    "audit quality": "Housekeeping grade for audits still demanding action.",
    "demanding audit": "Planned late, fieldwork open, or findings unverified.",
    "containment action": "Immediate step that stops a defect spreading -- holding "
    "distributions or quarantining packets -- while the permanent "
    "fix is still being built.",
    "correction": "Repair of the specific instances found, such as relabelling "
    "the sampled packets; distinct from fixing the cause that "
    "produced them.",
    "root-cause analysis": "Structured search past the visible error to the procedure, "
    "training, workload, equipment, or software condition that made "
    "it likely.",
    "extent of condition": "The full population a defect may have touched -- lots, "
    "packets, tests, distributions -- beyond the cases the auditor "
    "happened to sample.",
    "lookback period": "Interval from the last point the process is known to have been "
    "good until containment, across which affected material is "
    "traced.",
    "effectiveness check": "Planned test, with metric and threshold set in advance, of "
    "whether a corrective action worked in real operation over "
    "time.",
    "preventive action": "Change applied where a defect has not yet occurred but the "
    "same cause exists, such as a sister site or a similar species "
    "workflow.",
    "nonconformity": "A requirement not met, evidenced against a named SOP clause, "
    "agreement, permit, or standard; the formal core of a finding.",
    "deviation record": "Planned or unplanned departure from procedure, logged when it "
    "happens; repeated deviations are audit evidence, not "
    "embarrassments.",
    "change control": "Governed route for altering SOPs, forms, labels, or software, "
    "with impact assessment, training, and withdrawal of obsolete "
    "versions.",
    "audit criteria": "The requirements an audit judges against -- SOP revision, "
    "depositor terms, permit conditions, published standard -- "
    "fixed before fieldwork.",
    "objective evidence": "Verifiable material behind a finding: records, logger data, "
    "photographs, reperformance, identified by accession, packet, "
    "place, and date.",
    "mock recall": "Rehearsed trace of distributed seed back to its lot and "
    "forward to recipients, timed to prove traceability before a "
    "real incident needs it.",
    "residual risk": "Exposure knowingly remaining after corrective action or under "
    "a conditional outcome, accepted by a named manager until a "
    "stated date.",
    "systemic failure": "Defect pattern rooted in how work is designed, staffed, or "
    "supervised, showing across areas or audits rather than in one "
    "person's shift.",
    "CAPA plan": "The combined containment, correction, corrective, and "
    "preventive actions for a finding, each owned, dated, and tied "
    "to an effectiveness check.",
    "escalation trigger": "Pre-agreed condition -- age, severity, recurrence, missed "
    "milestone -- that moves a finding to senior management without "
    "fresh argument.",
    "data-integrity finding": "Defect in the trustworthiness of records themselves: "
    "backdating, overwritten results, shared logins, or audit "
    "trails switched off.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not verify my own finding?",
        "Because verification is the independent check the whole "
        "programme rests on. The owner claims the fix at resolution; "
        "somebody else confirms it landed. The register refuses "
        "self-verification even by spelling.",
    ),
    (
        "The audit found a major problem but everything else was fine. " "Can it still pass?",
        "Not while that major finding is unverified. Record a "
        "conditional outcome with the corrective plan dated, or verify "
        "the fix first and then pass. A pass beside an open major is a "
        "contradiction the register will not keep.",
    ),
    (
        "I fixed the problem the same day. Must the finding still walk every status?",
        "Yes, but quickly: start it, resolve it with the corrective "
        "action in words, and have a colleague verify. The chain is the "
        "evidence; same-day dates make the story stronger, not weaker.",
    ),
    (
        "The auditor arrived a week before the scheduled date. Is that allowed?",
        "Yes. Starting stamps the conducted date whenever fieldwork "
        "truly begins, early or late, and the scheduled date stays on "
        "record so plan-versus-actual variance remains readable.",
    ),
    (
        "A verified defect has happened again. Do I reopen the old finding?",
        "No. Verified is terminal, because reopening would erase the "
        "evidence that verification once passed. Raise a new finding; "
        "the repeat-area report is where recurrence becomes visible as "
        "a pattern.",
    ),
    (
        "My finding is resolved but still shows overdue. Why?",
        "Overdue means unverified past the due date. Resolution is your "
        "claim; until a verifier checks it, the promise of a verified "
        "fix by that date is still outstanding. Book the verifier, not "
        "an argument.",
    ),
    (
        "Can findings be added after the audit is completed?",
        "Yes. Late findings from the auditor's report attach to the "
        "completed audit, with due dates anchored to the conducted "
        "date. The recorded outcome does not change retroactively; the "
        "new finding carries its own owner and deadline.",
    ),
    (
        "What happens to findings if the audit is cancelled?",
        "They survive with owners and due dates intact. Cancelling the "
        "examination does not cancel corrective actions already proved "
        "necessary, and the dashboard keeps counting them.",
    ),
    (
        "Can an audit pass with findings still open?",
        "Pass is blocked by unverified major or critical findings. "
        "Minor findings andobservations may remain, which is what "
        "conditional outcomes are for; theregister enforces the gates "
        "as data.",
    ),
    (
        "Who may verify a corrective action?",
        "Anyone except the finding's owner, compared case-insensitively "
        "so spellingtricks fail. Verification checks evidence the fix "
        "works, not the owner's wordthat it does.",
    ),
    (
        "A finding is resolved but past due. Is it overdue?",
        "Yes. Overdue means unverified past the due date, including "
        "resolved findingsawaiting verification. The queue exists so "
        "verification lag stays visible.",
    ),
    (
        "Can findings be raised after the audit completes?",
        "Yes, on in-progress or completed audits. Late evidence "
        "happens; planned auditsrefuse findings because fieldwork has "
        "not examined anything yet.",
    ),
    (
        "Why must completion come from in-progress?",
        "An audit that never started fieldwork has no outcome to "
        "record. Planned auditscomplete only by being conducted first, "
        "or cancelled with the reason kept.",
    ),
    (
        "Due date already past when raising a finding?",
        "Allowed, because some findings arrive late from external "
        "reports. The due datecannot precede the conducted date, which "
        "would be time travel rather thanurgency.",
    ),
    (
        "What does conditional actually commit us to?",
        "Verifying the remaining minor findings by their due dates. "
        "Conditional is apromise with a list attached, not a softer "
        "word for pass.",
    ),
    (
        "How are repeat areas spotted?",
        "The repeat-areas report counts findings per scope area across "
        "audits. A thirddocumentation finding is a system to fix, not "
        "three people to blame.",
    ),
    (
        "Can the auditor own a finding they raised?",
        "Ownership belongs to the area that must change. The auditor "
        "verifying theirown finding's fix is allowed only when they are "
        "not the owner.",
    ),
    (
        "Why record schedule variance?",
        "Audits conducted late or early tell management whether the "
        "audit programmeitself is healthy. Variance is derived from "
        "dates, never typed from memory.",
    ),
    (
        "What happens to cancelled audits?",
        "They stay on record with the reason appended to notes. A "
        "cancelledaccreditation audit is evidence about capacity, and "
        "deleting it would flatterthe programme.",
    ),
    (
        "Severity feels subjective. How is it kept honest?",
        "Definitions tie severity to collection risk, outcome gates "
        "make inflationcostly, and management review compares outcomes "
        "by type to catch calibrationdrift between auditors.",
    ),
    (
        "Can one audit cover several scope areas?",
        "Scope names the primary area; findings carry their own area "
        "each. The heatmapreads finding areas, so cross-cutting audits "
        "still show where risk clusters.",
    ),
    (
        "Why does audit quality deduct for missing notes?",
        "Scope reasoning and closing context live in notes. Without "
        "them the nextauditor re-derives intent from outcomes, and "
        "repeat findings lose theirhistory.",
    ),
    (
        "Resolved date before conducted date?",
        "Refused. Corrective actions cannot predate the fieldwork that "
        "demanded them;backdating fixes is exactly the habit audits "
        "exist to break.",
    ),
    (
        "How often should each area be audited?",
        "Often enough that findings verify before the next audit of the "
        "same area. Thedashboard's stale and overdue queues show when "
        "the cadence is failing.",
    ),
    (
        "What is the difference between containment, correction, and " "corrective action?",
        "Containment stops the defect spreading today, such as holding "
        "distributions from a suspect lot. Correction repairs the "
        "instances found. Corrective action removes the cause so new "
        "instances stop. A CAPA plan dates and owns each separately; "
        "doing only the correction is the classic route to a repeat "
        "finding.",
    ),
    (
        "Seed from a defective lot was already distributed. What happens now?",
        "The lookback lists every recipient, and the impact assessment "
        "decides notification, replacement seed, or recall advice with "
        "collection management. The disclosure decision is recorded "
        "against the finding even if the decision is that the material "
        "was unaffected and no notice is needed.",
    ),
    (
        "Root cause says human error. Is that enough?",
        "Rarely. Human error names who, not why. Test whether the "
        "procedure was ambiguous, training missing, the bench "
        "overloaded at harvest, labels hard to distinguish, or the "
        "software accepted an impossible entry. Retraining alone, with "
        "the same conditions, usually reproduces the error with a "
        "different person.",
    ),
    (
        "The real fix is a replacement chamber, nine months away. What " "due date do we set?",
        "Set staged dates: containment and interim controls within "
        "weeks, procurement and installation milestones across the nine "
        "months, and effectiveness verification after commissioning. "
        "One distant due date hides slippage; milestones make each "
        "delay visible while recovery is still possible.",
    ),
    (
        "Verification samples passed, but no harvest intake has run "
        "since the fix. Can we verify?",
        "Not yet, if intake load is where the defect occurred. "
        "Effectiveness criteria should name the operating conditions "
        "that must be observed. Extend the monitoring period to cover a "
        "real intake, or verify a narrower claim and keep the seasonal "
        "test as a dated follow-up finding.",
    ),
    (
        "The owner believes the SOP itself is wrong, not the bench " "work. How is that handled?",
        "Raise the finding against the procedure and route the rewrite "
        "through change control, with interim instruction to staff "
        "meanwhile. Auditing people against a defective SOP, or quietly "
        "working around it, both destroy the record; the document is "
        "the defect and gets the owner and due date.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
