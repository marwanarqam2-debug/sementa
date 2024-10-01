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
        "Choose scope from evidence: repeat areas, overdue findings,"
        " and last year's outcomes outrank convenience.",
        "Name the auditor and confirm independence from the area"
        " under examination before dates are agreed.",
        "Set the scheduled date with the audited team present;"
        " surprise is for stock counts, not quality audits.",
        "Record the plan in the register the day it is agreed,"
        " so a slipped audit is visible rather than forgotten.",
        "Agree what evidence will be sampled: lots, records,"
        " distributions, or people, and how many of each.",
        "Check open findings from earlier audits in this scope;"
        " the new audit should test whether old fixes held.",
        "Schedule audits across the year so no area goes unexamined for long.",
        "Name the auditor and confirm they do not own the area being audited.",
        "Set the scheduled date with the area team, not at them.",
        "Decide internal, external, accreditation, or partner before scoping.",
        "Read the last audit of this area and its unverified findings first.",
        "Write scope reasoning in the notes while planning, not from memory later.",
    ),
    "preparation": (
        "Pull the register extracts the auditor will sample from"
        " and freeze them; evidence that moves mid-audit convinces nobody.",
        "Brief the audited team on scope, dates, and escort duties" " without rehearsing answers.",
        "Confirm access: vault keys, chamber logs, distribution"
        " paperwork, and the people who do the work daily.",
        "Read the previous audit of this area and its verified"
        " findings; recurrence is the first thing to test.",
        "Prepare finding codes and severity definitions so"
        " fieldwork notes land in the register the same day.",
        "Pull the records the audit will sample before fieldwork starts.",
        "Agree evidence access: chambers, packets, logs, and people.",
        "Brief the area team on scope, dates, and what findings mean.",
        "Prepare the finding severity definitions to share at opening.",
        "Check safety requirements for entering storage and facilities areas.",
        "Confirm how corrective actions will be owned and dated afterwards.",
    ),
    "fieldwork": (
        "Start the audit in the register on the day fieldwork"
        " begins; the conducted date anchors every due date after it.",
        "Sample against the frozen extract, and record what was" " sampled, not only what failed.",
        "Write each finding as observed fact: what was seen,"
        " where, and which procedure or standard it breaks.",
        "Grade severity by consequence to seed, data, or trust,"
        " never by how awkward the conversation will be.",
        "Agree owner and due date with the person who will do"
        " the work, checking procurement and season constraints.",
        "Raise findings during fieldwork while evidence is fresh;"
        " the report can add late findings, but memory decays.",
        "Record the conducted date the day fieldwork actually happens.",
        "Sample records the team did not choose for you.",
        "Follow one packet end to end through the area being audited.",
        "Interview the person who does the work, not only their manager.",
        "Note good practice as observations so it survives staff changes.",
        "Raise findings during fieldwork, not as surprises at closing.",
    ),
    "findings": (
        "Check every finding names one defect, one owner, and"
        " one due date; bundled findings verify badly.",
        "Confirm the area records where the defect lives, even"
        " when the audit scope was somewhere else.",
        "Test due dates against reality: a fix needing new"
        " equipment cannot land inside a fortnight.",
        "Read descriptions as the verifier will: could a stranger"
        " tell, from these words, whether the fix worked?",
        "Separate observations from minors honestly; inflating"
        " severity to get attention devalues the critical grade.",
        "Grade severity by risk to the collection, not by embarrassment.",
        "Write findings so a stranger could re-find the evidence.",
        "Set due dates by severity: critical first, observations last.",
        "Name one owner per finding; shared ownership means no ownership.",
        "Separate the finding from the corrective action it demands.",
        "Check repeat areas: a third finding in one area is a system problem.",
    ),
    "corrective_action": (
        "Start the finding when work begins, not when it ends;"
        " in_progress is how managers see the load moving.",
        "Fix the cause the finding proved, not only the instance" " the auditor sampled.",
        "Write the corrective action as what changed, where, and"
        " from when, so verification is a check, not an interview.",
        "Resolve with the date the fix actually landed; late and"
        " honest beats backdated and tidy.",
        "If the due date will slip, renegotiate with the auditor"
        " before it passes, while it is still a conversation.",
        "Fix the cause, not only the instance the auditor sampled.",
        "Record the corrective action text before marking resolved.",
        "Date resolution when the fix landed, not when it was promised.",
        "Tell the verifier what evidence shows the fix working.",
        "Escalate overdue actions before they quietly become normal.",
        "If the fix needs budget, say so in the action and chase the decision.",
    ),
    "verification": (
        "Verify as someone other than the owner; self-verification"
        " is the one shortcut the register refuses outright.",
        "Re-sample the evidence the finding cited; a procedure"
        " rewritten on paper is not yet a procedure followed.",
        "Check the fix survived contact with ordinary work, not" " only the week it was installed.",
        "Record the verified date when the check happened, even"
        " if the paperwork catches up later.",
        "If the fix failed, say so and raise a new finding;"
        " recurrence recorded honestly is how systems improve.",
        "Verifier must differ from owner; self-verification proves nothing.",
        "Verify against evidence, not against the owner's assurance.",
        "Check the fix held over time, not only on the day it landed.",
        "Record verified date at or after resolution, never before.",
        "Send failed verifications back with the gap named precisely.",
        "Close the loop with the auditor who raised the finding.",
    ),
    "closure": (
        "Complete the audit only with an outcome its unverified"
        " findings permit; the register enforces the gates.",
        "Append closing notes while the auditor's reasoning is"
        " still quotable; future audits will read them first.",
        "Confirm every finding has an owner and due date before"
        " the audit leaves the in_progress list.",
        "Share the outcome and findings with the audited team"
        " and management in the same week, not the same quarter.",
        "Diary the follow-up: conditional outcomes and major"
        " findings deserve a dated check that fixes landed.",
        "Record outcome honestly: pass, conditional, or fail.",
        "Pass requires no unverified major or critical findings standing.",
        "Conditional names what must still be verified and by when.",
        "Fail is information, not disgrace; hiding it is the disgrace.",
        "Share the outcome with everyone the findings touch.",
        "Schedule the follow-up audit before closing this one.",
    ),
    "management_review": (
        "Read the heatmap before the anecdotes: area and severity"
        " counts show where exposure actually sits.",
        "Interrogate repeat areas first; a second failure in one"
        " area is a system asking for redesign, not another promise.",
        "Review owner workload before assigning new findings;"
        " nine open actions on one curator is a staffing finding.",
        "Compare outcomes by audit type; internal passes beside"
        " external conditionals mean internal grading is drifting.",
        "Clear stale and overdue findings by escalation or honest"
        " renegotiation, never by quietly moving dates.",
        "Feed the next audit plan from this review, closing the"
        " loop the programme exists to close.",
        "Read severity by area as a heatmap, not a list of anecdotes.",
        "Review overdue findings with owners present and dates agreed.",
        "Compare outcomes by audit type for auditor calibration drift.",
        "Fund corrective actions that repeat across areas first.",
        "Track verification queue age; resolved is not the same as verified.",
        "Report audit health beside collection health, every quarter.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "quality audit": "a planned examination of one area of the bank's"
    " work by a named auditor, ending in a recorded outcome",
    "scope area": "what an audit set out to examine: storage,"
    " viability, documentation, distribution, safety, or facilities",
    "finding": "one defect an audit proved, with severity, owner,"
    " and due date; the unit corrective action is tracked in",
    "area": "where a finding's defect lives, which may differ from"
    " the scope of the audit that found it",
    "observation": "a weakness worth naming before it bites; blocks"
    " no outcome, but still tracked to verification",
    "minor finding": "a procedure not followed where seed, data," " and trust escaped harm",
    "major finding": "a procedure not followed where seed, data,"
    " or trust was put at risk; blocks a pass while unverified",
    "critical finding": "harm done or imminent; blocks pass and"
    " conditional outcomes alike while unverified",
    "corrective action": "what the owner changed to fix the cause,"
    " written so a verifier can check it without an interview",
    "owner": "the named person who owes the corrective action by"
    " the due date; a team is not an owner",
    "resolution": "the owner's claim that the fix landed, with its" " date; a claim, not closure",
    "verification": "an independent check, by someone other than"
    " the owner, that the corrective action actually worked",
    "segregation": "the rule that owner and verifier differ, so no" " one marks their own homework",
    "outcome": "the audit's judgement: pass, conditional on dated" " corrective actions, or fail",
    "conditional pass": "the scope met the bar subject to majors"
    " closing on schedule; never available beside a critical",
    "overdue": "unverified past the due date, resolved claims"
    " included; verification stops the clock, claims do not",
    "stale finding": "unverified long after the audit proved it,"
    " signalling escalation or quiet forgetting",
    "repeat area": "an area collecting findings across distinct"
    " audits, evidence of a system rather than an incident",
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
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not verify my own finding?",
        "Because verification is the independent check the whole"
        " programme rests on. The owner claims the fix at"
        " resolution; somebody else confirms it landed. The"
        " register refuses self-verification even by spelling.",
    ),
    (
        "The audit found a major problem but everything else was" " fine. Can it still pass?",
        "Not while that major finding is unverified. Record a"
        " conditional outcome with the corrective plan dated, or"
        " verify the fix first and then pass. A pass beside an"
        " open major is a contradiction the register will not keep.",
    ),
    (
        "I fixed the problem the same day. Must the finding still" " walk every status?",
        "Yes, but quickly: start it, resolve it with the corrective"
        " action in words, and have a colleague verify. The chain"
        " is the evidence; same-day dates make the story stronger,"
        " not weaker.",
    ),
    (
        "The auditor arrived a week before the scheduled date." " Is that allowed?",
        "Yes. Starting stamps the conducted date whenever fieldwork"
        " truly begins, early or late, and the scheduled date stays"
        " on record so plan-versus-actual variance remains readable.",
    ),
    (
        "A verified defect has happened again. Do I reopen the" " old finding?",
        "No. Verified is terminal, because reopening would erase"
        " the evidence that verification once passed. Raise a new"
        " finding; the repeat-area report is where recurrence"
        " becomes visible as a pattern.",
    ),
    (
        "My finding is resolved but still shows overdue. Why?",
        "Overdue means unverified past the due date. Resolution is"
        " your claim; until a verifier checks it, the promise of a"
        " verified fix by that date is still outstanding. Book the"
        " verifier, not an argument.",
    ),
    (
        "Can findings be added after the audit is completed?",
        "Yes. Late findings from the auditor's report attach to the"
        " completed audit, with due dates anchored to the conducted"
        " date. The recorded outcome does not change retroactively;"
        " the new finding carries its own owner and deadline.",
    ),
    (
        "What happens to findings if the audit is cancelled?",
        "They survive with owners and due dates intact. Cancelling"
        " the examination does not cancel corrective actions already"
        " proved necessary, and the dashboard keeps counting them.",
    ),
    (
        "Can an audit pass with findings still open?",
        "Pass is blocked by unverified major or critical findings. Minor findings and"
        "observations may remain, which is what conditional outcomes are for; the"
        "register enforces the gates as data.",
    ),
    (
        "Who may verify a corrective action?",
        "Anyone except the finding's owner, compared case-insensitively so spelling"
        "tricks fail. Verification checks evidence the fix works, not the owner's word"
        "that it does.",
    ),
    (
        "A finding is resolved but past due. Is it overdue?",
        "Yes. Overdue means unverified past the due date, including resolved findings"
        "awaiting verification. The queue exists so verification lag stays visible.",
    ),
    (
        "Can findings be raised after the audit completes?",
        "Yes, on in-progress or completed audits. Late evidence happens; planned audits"
        "refuse findings because fieldwork has not examined anything yet.",
    ),
    (
        "Why must completion come from in-progress?",
        "An audit that never started fieldwork has no outcome to record. Planned audits"
        "complete only by being conducted first, or cancelled with the reason kept.",
    ),
    (
        "Due date already past when raising a finding?",
        "Allowed, because some findings arrive late from external reports. The due date"
        "cannot precede the conducted date, which would be time travel rather than"
        "urgency.",
    ),
    (
        "What does conditional actually commit us to?",
        "Verifying the remaining minor findings by their due dates. Conditional is a"
        "promise with a list attached, not a softer word for pass.",
    ),
    (
        "How are repeat areas spotted?",
        "The repeat-areas report counts findings per scope area across audits. A third"
        "documentation finding is a system to fix, not three people to blame.",
    ),
    (
        "Can the auditor own a finding they raised?",
        "Ownership belongs to the area that must change. The auditor verifying their"
        "own finding's fix is allowed only when they are not the owner.",
    ),
    (
        "Why record schedule variance?",
        "Audits conducted late or early tell management whether the audit programme"
        "itself is healthy. Variance is derived from dates, never typed from memory.",
    ),
    (
        "What happens to cancelled audits?",
        "They stay on record with the reason appended to notes. A cancelled"
        "accreditation audit is evidence about capacity, and deleting it would flatter"
        "the programme.",
    ),
    (
        "Severity feels subjective. How is it kept honest?",
        "Definitions tie severity to collection risk, outcome gates make inflation"
        "costly, and management review compares outcomes by type to catch calibration"
        "drift between auditors.",
    ),
    (
        "Can one audit cover several scope areas?",
        "Scope names the primary area; findings carry their own area each. The heatmap"
        "reads finding areas, so cross-cutting audits still show where risk clusters.",
    ),
    (
        "Why does audit quality deduct for missing notes?",
        "Scope reasoning and closing context live in notes. Without them the next"
        "auditor re-derives intent from outcomes, and repeat findings lose their"
        "history.",
    ),
    (
        "Resolved date before conducted date?",
        "Refused. Corrective actions cannot predate the fieldwork that demanded them;"
        "backdating fixes is exactly the habit audits exist to break.",
    ),
    (
        "How often should each area be audited?",
        "Often enough that findings verify before the next audit of the same area. The"
        "dashboard's stale and overdue queues show when the cadence is failing.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
