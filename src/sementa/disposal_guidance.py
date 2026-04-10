"""Disposal guidance: how seed is condemned, ended, and proved gone.

The checklists follow one order from the moment somebody decides
seed must go to the review that asks why so much of it went. They
are written for the hands at each stage -- the curator raising the
request, the approver judging it, the crew staging packets, the
witness watching them burn or steam, the clerk chasing the
certificate. Destruction fails in predictable places: packets
pulled from the wrong shelf, approvals signed by the requester,
witnesses who arrived after the autoclave door closed, certificates
filed under the contractor's name instead of the order's. Each
phase names the small jobs that keep the proof intact.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "requesting": (
        "State the reason plainly: dead, infected, condemned, surplus, "
        "removed, or treatment-expired seed each follow a different "
        "path.",
        "Pair the method to the material; infected packets want heat, "
        "bulky clean surplus may suit burial or composting.",
        "Name every lot on the manifest with its seed count, checked "
        "against the register before the packets move.",
        "Segregate the condemned packets physically and label them so "
        "they cannot drift back into stock by mistake.",
        "Write the evidence into the notes: test result, quarantine "
        "notice, or deaccession decision behind the request.",
        "Propose a scheduled date the method and crew can truly meet.",
        "Check no lot on the manifest is the last viable copy of its "
        "accession unless that loss is the recorded decision.",
        "State the evidence: test dates, counts, and who judged viability.",
        "Check safety duplicates before condemning a whole accession.",
        "Name the method the material actually needs, not the nearest one.",
        "Photograph condemned packets before they leave the shelf.",
        "Confirm no distribution request still names the lot.",
        "Attach viability or quarantine evidence to the request.",
        "Check the accession's regeneration and safety-duplication "
        "status before condemning its last healthy lot in store.",
        "Separate seed needing quarantine-grade destruction from "
        "ordinary surplus, so one order never mixes two legal paths.",
        "Record packet condition and any treatment chemicals on the "
        "seed, since treated seed restricts burial and composting.",
        "State whether the whole lot or a counted part is condemned, "
        "and how the remainder will be identified afterwards.",
        "Check for pending germination, health, or distribution work "
        "that still needs this seed before asking to end it.",
        "Check the deposit terms before condemning: some depositors "
        "require return, consent, or notification before their seed is "
        "destroyed.",
        "Weigh and measure the bulk, not only the seed count, so "
        "incinerator, autoclave, and vehicle capacity can be judged "
        "honestly.",
        "Record packaging materials on the manifest; foil laminate, "
        "plastic, and metal tags behave differently in fire and steam.",
        "Ask whether a herbarium voucher, DNA sample, or teaching set "
        "should be retained before the last material is ended.",
        "Flag toxic, allergenic, or invasive seed explicitly, since it "
        "changes handling, transport, and where residue may go.",
    ),
    "approval": (
        "Judge as a second person: the requester cannot approve their "
        "own destruction, however routine it looks.",
        "Test the reason against its evidence before signing anything.",
        "Confirm the method suits the reason, especially for infected "
        "or quarantine-condemned material.",
        "Set or confirm the scheduled date; approval without a date is "
        "permission drifting without a plan.",
        "Check manifest quantities against current lot holdings.",
        "Ask what happens to the remainder of any partly destroyed lot.",
        "Reject with grounds recorded rather than leaving the request "
        "to age in the pending queue.",
        "Read the manifest against lot stock before signing approval.",
        "Confirm the scheduled date has crew, equipment, and witness.",
        "Refuse vague reasons; the certificate inherits the wording.",
        "Check quarantine notices against the stated reason.",
        "Agree the witness before the scheduled date arrives.",
        "Record approval reasoning beside the approver name.",
        "Verify the approver has authority for quarantine or regulated "
        "material, not only for routine surplus orders.",
        "Challenge any order condemning an accession's final copy: "
        "demand the duplication check and the recorded decision.",
        "Confirm the chosen method kills the named pest or pathogen, "
        "not merely the seed carrying it.",
        "Check chemical treatment on the seed against the method; some "
        "dressings forbid burial, composting, or open burning.",
        "Set a fallback date and witness at approval, so one absence "
        "does not strand condemned seed beside live stock for weeks.",
        "Confirm any required depositor consent or regulator "
        "notification is on file, not merely promised in "
        "correspondence.",
        "Set an approval expiry: if execution slips beyond it, stock, "
        "duplicates, and consent are rechecked before proceeding.",
        "Check the facility permit covers this material class and "
        "quantity on the scheduled date, including emissions limits.",
        "Require a recorded alternative-use check for unique material: "
        "transfer, research use, or voucher retention considered first.",
        "Declare conflicts of interest; an approver who collected or "
        "deposited the material should hand the decision to a peer.",
    ),
    "staging": (
        "Pull packets by code and count them against the manifest "
        "lines, one line per lot, before transport.",
        "Keep condemned material sealed and separate from live stock on "
        "every trolley, shelf, and vehicle it crosses.",
        "Brief the crew on the method: temperatures, dwell times, "
        "burial depth, or chemical contact the order assumes.",
        "Confirm the witness will be present from the first packet, not "
        "summoned once the process has started.",
        "Check contractor or facility paperwork names this order's "
        "code, so the certificate can be matched later.",
        "Add late lots only while the order is still approved; after "
        "execution the manifest is frozen history.",
        "Recount any lot whose holdings changed since approval.",
        "Seal condemned packets and label them away from live stock.",
        "Reconcile staged seed counts with the manifest at the door.",
        "Keep quarantined material sealed until the method starts.",
        "Use sealed, labelled containers for staged material.",
        "Stage away from intake benches and live collections.",
        "Count staged packets twice before sealing containers.",
        "Keep a chain-of-custody note from shelf to destruction point, "
        "signed at each handover of the sealed containers.",
        "Stage infected material in leak-proof sealed bags inside rigid "
        "containers, labelled with the hazard as well as code.",
        "Verify container seals and counts again after any transport "
        "leg; a broken seal means recount before proceeding.",
        "Keep condemned seed away from seed-cleaning and intake air "
        "flows, so dust and pests cannot reach incoming collections.",
        "Brief handlers on protective equipment for treated or infected "
        "seed before containers are opened or moved.",
        "Number every tamper seal and record seal numbers against "
        "container codes, so a swapped container cannot pass unnoticed.",
        "Sort containers into method batches within the equipment load "
        "limit; overfilled autoclave loads block steam penetration.",
        "Scan packet barcodes at the staging door and let the scan, not "
        "memory, confirm the manifest was pulled correctly.",
        "Keep staged infected seed cool and sealed for the shortest "
        "possible time, so pests do not emerge and disperse indoors.",
        "Remove batteries, silica sachets, and loose metal tags where "
        "the method requires it, logging what was taken out.",
    ),
    "execution": (
        "Witness from the start: the witness watches seed go in, not " "ash or steam coming out.",
        "Destroy exactly the manifest; extra packets need their own "
        "order, however convenient the fire looks.",
        "Record the true executed date, early or late against the "
        "schedule, never the date that was planned.",
        "Note deviations at once: a packet missing, a cycle repeated, a "
        "burial shallower than specified.",
        "Keep the witness independent of the requester, as the register "
        "enforces, and present in fact as well as name.",
        "Retain contractor receipts, autoclave printouts, or burial "
        "coordinates until the certificate reference is recorded.",
        "Tell the curator the same day so lot stock corrections can "
        "follow through their own recorded adjustments.",
        "Witness identity is checked before destruction begins.",
        "Record start and finish times beside the executed date.",
        "Inspect residue where the method leaves any to inspect.",
        "Keep bystanders clear of incinerator and autoclave work.",
        "Cool and inspect ash or residue before disposal.",
        "Announce start and finish to the witness on record.",
        "Have the witness call each manifest line aloud as its packet "
        "goes in, ticking the line only once seed is inside.",
        "Confirm autoclave temperature and dwell from the cycle "
        "printout, not the dial setting, before signing execution.",
        "For burial, record depth, site coordinates, and distance from "
        "water and cropping land while the witness is present.",
        "Stop and recount if a packet code does not match the manifest; "
        "destroying first and reconciling later proves nil.",
        "Decontaminate trolleys, containers, and the staging area after "
        "infected material, and note who did it and how.",
        "Place a biological indicator in the densest part of an "
        "autoclave load and read it before calling the cycle "
        "successful.",
        "Log incinerator chamber temperature through the burn, not only "
        "at ignition, and keep the trace with the order.",
        "For composting, probe the pile core temperature over the full "
        "thermophilic period; surface heat proves nothing.",
        "Macerate or grind hard-coated seed where heat alone may leave "
        "dormant embryos alive inside intact coats.",
        "Check wind direction and local burning restrictions on the day "
        "before any open burn, and postpone if either fails.",
    ),
    "certification": (
        "Obtain the certificate reference itself, not a promise that "
        "one exists somewhere in a contractor's office.",
        "Match the certificate to the order code, method, and date "
        "before recording it against the order.",
        "Record the reference promptly; executed-but-uncertified orders "
        "stay queued and ageing until it lands.",
        "File the underlying evidence where the reference points: "
        "quarantine notice, test result, contractor certificate.",
        "Append closing notes while the witness still remembers " "anything unusual about the day.",
        "Confirm partly destroyed lots have their remainders' fates "
        "recorded through lot adjustments or discards.",
        "Close the loop with whoever requested the destruction.",
        "File the certificate reference the day it arrives.",
        "Chase uncertified executions weekly, not at audit time.",
        "Match certificate quantities against the manifest lines.",
        "Store certificate copies with the order record.",
        "Report uncertified age at operations meetings.",
        "Verify certificate dates follow execution dates.",
        "Check the certificate names the order code, method, date, and "
        "seed quantity, not only the contractor's job number.",
        "Attach cycle printouts, burial coordinates, or contractor "
        "receipts behind the reference they support.",
        "Record who verified the certificate against the manifest, so "
        "proof-checking itself has a name attached.",
        "Escalate a certificate whose quantities differ from the "
        "manifest instead of filing it and hoping nobody compares.",
        "Confirm lot adjustments for destroyed and remainder seed are "
        "posted before the order is treated as fully closed.",
        "Send certificate copies to the depositor or regulator where "
        "deposit terms or the quarantine notice require it.",
        "Correct a wrong certificate by formal amendment referencing "
        "the original, never by quietly replacing the filed copy.",
        "Record the archive location and retention period for the "
        "certificate pack, matching funder and legal requirements.",
        "Link the certificate to accession history entries, so a future "
        "curator sees why the holding ended, not only that it did.",
        "Verify digital certificates carry a valid signature and open "
        "in the archive viewer before the order is closed.",
    ),
    "review": (
        "Read destruction by reason: contamination points at seed "
        "health, surplus at collecting discipline.",
        "Clear stale approvals first; condemned seed waiting beside "
        "live stock is the standing risk.",
        "Chase overdue executions before rebooking anything else; "
        "approval without action helps nobody.",
        "Age the uncertified queue and escalate the oldest proof gaps "
        "while witnesses can still be found.",
        "Compare methods used against reasons given; mismatches suggest "
        "habit rather than judgement.",
        "Feed repeat reasons back into viability monitoring, quarantine "
        "practice, and collecting targets.",
        "Report seeds destroyed by year beside seeds collected, so the "
        "collection's true turnover is visible.",
        "Read rejection reasons for requests that should not recur.",
        "Compare methods by seeds destroyed and failures together.",
        "Review requester patterns for training, not blame.",
        "Feed contamination reasons into seed-health practice.",
        "Archive closed orders by year for funder audits.",
        "Close the year with destroyed beside collected seed.",
        "Audit a sample of certified orders back to packets, witnesses, "
        "and certificates each year, not only open queues.",
        "Read destruction by accession to spot taxa repeatedly "
        "condemned, which may signal storage or collecting faults.",
        "Compare contractor and in-house methods on cost, failures, and "
        "certificate speed before renewing any arrangement.",
        "Review fallback dates that were used, to learn whether "
        "scheduling or witness availability is the real bottleneck.",
        "Feed burial sites and treated-seed restrictions into site "
        "records, so future orders inherit the constraints.",
        "Track vault space and shelf metres actually recovered by "
        "destruction, beside seed counts, to test capacity claims.",
        "Review near misses -- wrong packet pulled, seal broken, "
        "indicator failed -- with the same seriousness as failures.",
        "Count approvals that expired unused and ask whether requesting "
        "discipline or scheduling capacity caused the waste.",
        "Compare cost per kilogram destroyed by method and contractor, "
        "including staff time, transport, and certificate chasing.",
        "Forecast next season's destruction load from viability results "
        "and duplicate holdings, and book facility capacity early.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "destruction order": "the authorised record that seed will be ended, naming reason, "
    "method, people, and dates",
    "manifest": "the order's item lines: each lot and seed count that the "
    "destruction covers, frozen once executed",
    "non-viable": "seed that no longer germinates to any useful standard and "
    "cannot regenerate the accession",
    "quarantine condemned": "material a plant-health authority has ordered destroyed rather "
    "than released or treated",
    "devitalisation": "rendering seed incapable of germination by heat, burial, or "
    "chemical treatment, short of burning it",
    "approver": "the second person who authorises a destruction; never the "
    "person who requested it",
    "witness": "the independent person present while destruction happens; "
    "never the requester, and there from the start",
    "certificate reference": "the identifier of the document proving destruction, whose "
    "recording closes the order",
    "executed": "the physical act is done and witnessed, but the certificate " "may still be owed",
    "certified": "executed and proved on paper; the order is closed and its seed "
    "counts as destroyed with evidence",
    "pending approval": "a request ageing in the queue while condemned "
    "seed waits beside live stock",
    "overdue execution": "an approved order whose scheduled date passed with the seed "
    "still physically present",
    "schedule variance": "executed date minus scheduled date; the honest distance "
    "between plan and event",
    "duplicate excess": "surplus copies beyond any safety margin, destroyed to free "
    "vault space without risking the accession",
    "backlog": "open orders grouped by the wait each is stuck in",
    "adherence": "executions measured against their scheduled dates",
    "staging": "sealed condemned packets held apart from live stock",
    "residue": "what a method leaves behind, inspected where visible",
    "certified share": "destroyed orders whose proof has landed",
    "requester pattern": "one person's requests read across seasons",
    "incineration": "burning seed to ash under witnessed control",
    "autoclave": "steam sterilisation rendering seed non-viable",
    "deep burial": "burial below germination depth, site recorded",
    "condemned packet": "labelled material awaiting destruction",
    "proof gap": "executed destruction without its certificate",
    "manifest line": "one lot and seed count on an order",
    "second person": "approver or witness independent of requester",
    "vault door": "where condemned and live stock must not mix",
    "evidence pack": "tests and notices justifying a destruction",
    "approval reasoning": "why the second person authorised it",
    "sealed container": "closed staging vessel for condemned seed",
    "finish time": "when destruction ended, witnessed on record",
    "certificate date": "issue date, always after execution",
    "turnover": "seed destroyed read beside seed collected",
    "quarantine notice": "authority order condemning material",
    "viability evidence": "germination results behind a request",
    "crew booking": "scheduled people and equipment for execution",
    "ash inspection": "checking residue after incineration",
    "paper proof": "certificate closing an executed order",
    "spared seed": "manifest seed saved by cancellation",
    "ageing queue": "waits ordered by days outstanding",
    "method mismatch": "method habitually chosen over judgement",
    "collecting discipline": "surplus prevented at the source",
    "funder audit": "external proof reading of closed orders",
    "safety duplicate": "backup copy protecting an accession",
    "live stock": "viable seed condemned material must not touch",
    "chain of custody": "signed record of every handover of sealed condemned material "
    "from shelf to destruction point",
    "treated seed": "seed carrying chemical dressing, which can forbid burial, "
    "composting, or open burning as methods",
    "dwell time": "how long material stays at killing temperature in an autoclave "
    "or incinerator cycle, read from printout",
    "cycle printout": "autoclave record of temperature and time achieved, kept as "
    "evidence the seed was truly devitalised",
    "burial site record": "coordinates, depth, and surroundings of buried seed, kept so "
    "the site is never dug or cropped blindly",
    "fallback date": "second scheduled date agreed at approval if crew, witness, or "
    "equipment fails on the first",
    "decontamination": "cleaning trolleys, containers, and staging areas after "
    "infected material so pests do not spread",
    "manifest call-out": "witness reading each manifest line aloud as its packet enters "
    "destruction, ticking it only then",
    "final copy": "the last viable lot of an accession, whose destruction needs "
    "duplication checks and a recorded decision",
    "regulated material": "seed under plant-health law whose destruction needs authorised "
    "method, witness, and paperwork",
    "leak-proof bag": "sealed inner packaging for infected seed, carried inside a "
    "rigid labelled container to destruction",
    "protective equipment": "gloves, mask, or coveralls handlers wear for treated or "
    "infected seed, briefed before staging",
    "certificate verification": "named check that a certificate's code, method, date, and "
    "quantity match the manifest",
    "quantity mismatch": "certificate or manifest claiming seed counts the lot never "
    "held, escalated rather than filed",
    "remainder lot": "seed left after partial destruction, re-identified and "
    "adjusted so stock truth survives the order",
    "method efficacy": "whether a method kills the named pest or pathogen as well as "
    "the seed, judged at approval",
    "handover signature": "name recorded when sealed condemned material changes hands, "
    "closing gaps in custody",
    "site constraint": "recorded limit on a burial or burning site, such as water "
    "distance, inherited by future orders",
    "depositor consent": "permission from the institution or person who deposited seed, "
    "required by some agreements before destruction",
    "legal hold": "an instruction preserving material and records for a dispute "
    "or investigation, suspending any destruction",
    "biological indicator": "a spore test placed in an autoclave load whose death proves "
    "sterilising conditions were reached",
    "steam penetration": "steam reaching the centre of a dense load; blocked by "
    "overfilling, it leaves inner seed alive",
    "load density": "mass and packing of material per cycle, kept within limits so "
    "heat reaches every packet",
    "tamper seal": "a numbered single-use seal whose recorded number proves a "
    "container was not opened or swapped",
    "transport permit": "authorisation to move regulated or infected seed between sites "
    "under stated containment conditions",
    "emissions permit": "facility licence setting what may be burned, in what quantity, "
    "and what may leave the stack",
    "maceration": "grinding or crushing seed so no intact embryo survives, used "
    "where heat alone may fail",
    "thermophilic composting": "hot composting whose sustained core temperature devitalises "
    "seed and many pathogens within it",
    "herbarium voucher": "a pressed reference specimen retained to prove identity after "
    "the living seed is destroyed",
    "approval validity": "the window during which an approval may be executed before its "
    "checks must be repeated",
    "certificate amendment": "a formal correction referencing the original certificate, "
    "preserving both versions in the record",
    "retention period": "how long certificate packs and order records must be kept for "
    "audit and legal purposes",
    "near miss": "an error caught before harm, such as a wrong packet pulled, "
    "reviewed to prevent recurrence",
    "vault space recovered": "shelf or freezer volume freed by destruction, measured beside "
    "seed counts in capacity reviews",
    "invasive propagule": "seed capable of establishing a harmful population if it "
    "escapes during handling or disposal",
    "residue viability test": "germinating a sample of treated residue to confirm no seed "
    "survived the chosen method",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not approve my own destruction request?",
        "Because approval is the independent judgement the record rests "
        "on. The requester proposes; a second person tests the reason "
        "and method. The register refuses self-approval even when the "
        "name is spelt differently.",
    ),
    (
        "The lot holds fewer seeds now than my manifest line claims.",
        "Execution will refuse until the line matches reality. Stock "
        "moves between approval and destruction, so the quantities are "
        "checked again at execution; cancel and re-request with true "
        "counts rather than certifying seed that was never there.",
    ),
    (
        "Can I add one more packet on the day, while the fire is lit?",
        "Only if the order is still approved and the lot is not already "
        "on the manifest. Once execution is recorded the manifest "
        "freezes; extra packets need their own order, however "
        "convenient the flames look.",
    ),
    (
        "We destroyed the seed but the contractor certificate is late.",
        "Record the execution with its witness now and certify when the "
        "reference arrives. The order sits in the uncertified queue "
        "meanwhile, ageing visibly, which is exactly the pressure that "
        "gets paperwork chased.",
    ),
    (
        "Does executing an order reduce the lot's quantity?",
        "No. Lot quantities change through recorded adjustments and "
        "discards, which own stock truth. The order proves what was "
        "destroyed; the adjustment that follows keeps the register's "
        "holdings honest, including any remainder.",
    ),
    (
        "The destruction ran a week early. Is that a problem?",
        "No. Record the true executed date; the scheduled date stays on "
        "the order and the variance shows the week. Early, late, and on "
        "time are all recordable -- only a future date is refused, "
        "because it has not happened.",
    ),
    (
        "Can the witness be the person who requested it, if nobody else is available?",
        "No. The witness exists so somebody other than the requester "
        "saw the seed destroyed. Wait for a colleague; condemned seed "
        "kept one more day is a smaller risk than destruction nobody "
        "independent can attest.",
    ),
    (
        "We changed our minds after approval. What now?",
        "Cancel the order with the reason recorded. The manifest lines "
        "stay, showing what was spared and why, and the seed remains "
        "ordinary stock. Rejection is only for requests not yet "
        "approved; cancellation is the honest exit after.",
    ),
    (
        "Which queue should the morning start with?",
        "Stale approvals first: condemned seed beside live stock is the "
        "standing risk. Overdue executions next, then the oldest "
        "uncertified proof gaps.",
    ),
    (
        "What does schedule adherence actually judge?",
        "Planning honesty, not speed. Early and late both record; a "
        "pattern of lateness means scheduled dates are fiction.",
    ),
    (
        "The seed is chemically treated. Can it still be buried?",
        "Only if the dressing permits it. Some treatments forbid "
        "burial, composting, or open burning because residues move into "
        "soil and water. Record the treatment on the request and let "
        "approval match method to chemical, not habit.",
    ),
    (
        "What proves an autoclave run actually killed the seed?",
        "The cycle printout showing temperature and dwell time "
        "achieved, kept behind the certificate reference. A dial "
        "setting or a closed door proves intent; the recorded cycle "
        "proves the seed inside reached devitalising conditions.",
    ),
    (
        "A packet code does not match the manifest at the furnace.",
        "Stop and recount before anything burns. Destroying first and "
        "reconciling later leaves proof of neither packet. Resolve "
        "whether the wrong packet was pulled or the manifest is wrong, "
        "and record the deviation either way.",
    ),
    (
        "Can one order mix quarantine seed with ordinary surplus?",
        "No. Regulated material follows its own authorised method, "
        "witness, and paperwork; mixing paths makes the certificate "
        "prove neither cleanly. Raise separate orders so each "
        "destruction can be judged and evidenced on its own terms.",
    ),
    (
        "What must a burial record contain to be useful later?",
        "Depth, site coordinates, date, order code, and distance from "
        "water and cropping land, recorded with the witness present. "
        "Years later that record is what stops the site being dug, "
        "drained, or sown over in ignorance.",
    ),
    (
        "The certificate quantity differs from the manifest. File it?",
        "No, escalate it. A mismatch means seed was miscounted, left "
        "behind, or certified from another job. Filing it closes the "
        "order on false proof; resolve the difference with the "
        "contractor and witness while both remember the day.",
    ),
    (
        "The depositor now wants the seed returned instead. Can we?",
        "Yes, if execution has not happened and deposit terms allow "
        "return. Cancel the order with the reason recorded, confirm the "
        "material may legally travel, and document the handover. Once "
        "destruction is executed and witnessed, there is nothing to "
        "return, which is why consent is checked at approval.",
    ),
    (
        "The biological indicator survived the autoclave cycle. What now?",
        "Treat the load as not devitalised. Keep it sealed and "
        "quarantined, investigate load density and cycle settings, and "
        "re-run a corrected cycle with a fresh indicator. Do not "
        "certify the original run; the indicator exists precisely to "
        "catch cycles that looked fine on the dial.",
    ),
    (
        "Our approval expired before the facility slot arrived. Execute anyway?",
        "No. Expiry means stock, duplicates, consent, and permits may "
        "have changed since approval. Reconfirm those checks and obtain "
        "a renewed approval with a new date; executing on stale "
        "authority undermines the certificate even if the seed is truly "
        "dead.",
    ),
    (
        "A partner bank's safety duplicate died after we approved destruction.",
        "Pause execution and reassess. The approval rested on that "
        "duplicate protecting the accession; with it gone, your lot may "
        "now be the final copy. Record the change, seek a fresh "
        "decision, and consider regeneration or re-duplication before "
        "destroying anything.",
    ),
    (
        "Seed germinated from residue we thought was devitalised.",
        "Quarantine the residue and the site, notify the approver and "
        "any regulator the material class requires, and treat the "
        "method as failed for that batch. Re-treat by a stronger "
        "method, test again, and amend the certificate record rather "
        "than leaving false proof standing.",
    ),
    (
        "The contractor certificate names the wrong method. Does it matter?",
        "Yes. The certificate is the legal proof of how regulated seed "
        "ended; a wrong method may mean the wrong treatment actually "
        "happened. Query the contractor, establish what was done, and "
        "obtain a formal amendment referencing the original before "
        "closing the order.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
