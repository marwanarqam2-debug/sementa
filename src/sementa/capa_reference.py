"""CAPA reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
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
    "sampling frame": "The defined population an audit sample is drawn from, stated "
    "before fieldwork so exclusions cannot quietly remove the "
    "difficult cases.",
    "sample expansion": "The pre-agreed enlargement of an audit sample when early "
    "defects suggest the problem is wider than the first cases "
    "showed.",
    "finding triage": "Sorting new findings by severity, exposure, and notification "
    "duty in the first days, so critical containment is never "
    "queued behind paperwork.",
    "evidence index": "The list tying each finding to its records, photographs, and "
    "data extracts, so a verifier can retest without the auditor in "
    "the room.",
    "auditor calibration": "Deliberate comparison of severity grading between auditors on "
    "similar defects, correcting drift before it distorts outcome "
    "gates.",
    "process owner": "The role accountable for how a workflow is designed, staffed, "
    "and resourced across teams, distinct from the finding owner "
    "who owes one corrective action by a date.",
    "management override": "A senior decision to proceed despite a control or finding, "
    "recorded with its reasoning and expiry so it cannot become "
    "invisible custom.",
    "repeat finding": "The same defect proved again after a verified fix, raised as a "
    "new finding and read as evidence about the system, not the "
    "individual.",
    "verification sample": "Post-fix cases a verifier examines, chosen from the full "
    "population of work since the change rather than from examples "
    "the owner presents.",
    "closure pack": "The indexed bundle of plan, criteria, sample, evidence, "
    "actions, and verification records filed when an audit closes.",
    "risk acceptance": "A named manager's dated decision to carry a known exposure, "
    "with a review point, instead of funding or fixing it now.",
    "supplier corrective action": "A formal demand on an external vendor whose service "
    "contributed to a defect, with response deadline and evidence "
    "tracked to verification.",
    "training effectiveness": "Whether training changed bench practice, shown by observed "
    "work and error rates, not by attendance records alone.",
    "document obsolescence": "Superseded SOPs, forms, or labels still physically present "
    "where work happens, ready to be followed by mistake.",
    "audit fatigue": "Declining cooperation after audits that bring findings without "
    "visible improvement, seen in slow evidence and defensive "
    "interviews.",
    "finding dispute": "A formal challenge to a finding's evidence or grading, decided "
    "on the record by the quality lead rather than negotiated at "
    "the bench.",
    "escalation ladder": "The named sequence of managers a finding climbs as it ages or "
    "recurs, agreed in advance so escalation is procedure, not "
    "personal.",
    "near-miss report": "A logged event that nearly caused loss or error -- a chamber "
    "alarm caught in time -- treated as free audit evidence.",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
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
    (
        "The finding owner has left the bank. Who owes the action now?",
        "A named successor, appointed promptly and recorded against the "
        "finding with the original due date unless renegotiated openly. "
        "The obligation belongs to the role and the process, so "
        "departure transfers it; it never deletes it, and closure "
        "checks look specifically for orphaned actions.",
    ),
    (
        "Two audits have raised the same defect. Do we run two actions?",
        "One corrective action, owned once, with both findings "
        "cross-referenced to it and verification evidence satisfying "
        "both. Duplicate actions split accountability and let each "
        "owner assume the other is fixing it. The second raising still "
        "counts toward repeat-area and recurrence reporting.",
    ),
    (
        "The fix needs funding that has been refused. Can we close the finding?",
        "Not as verified. Record the refusal, the interim containment "
        "that remains, and a named manager's dated risk acceptance with "
        "a review point. The finding stays visible in ageing and "
        "management review until the risk is funded, fixed another way, "
        "or formally carried.",
    ),
    (
        "The owner disputes the severity grading. Who decides?",
        "The quality lead, on the evidence and the severity "
        "definitions, with the reasoning recorded against the finding. "
        "Grading is by consequence to seed, data, or trust, so the "
        "dispute is settled by exposure facts, not by how difficult the "
        "corrective action will be.",
    ),
    (
        "The new practice works, but the SOP update is still in approval. Resolve?",
        "Only when the interim instruction is issued, trained, and the "
        "document change has a dated path through change control. "
        "Resolving against an unwritten procedure leaves verification "
        "nothing stable to test and the next new starter nothing "
        "authoritative to follow.",
    ),
    (
        "Evidence includes a partner's confidential agreement terms. " "Where does it go?",
        "Into the audit pack under restricted access, cited by clause "
        "rather than copied wholesale where possible. Findings must "
        "remain retestable, but confidentiality handling agreed at "
        "preparation governs who may read the pack and how long it is "
        "retained.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
