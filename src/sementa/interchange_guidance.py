"""Interchange guidance: checklists and questions for data exchange.

Passport data is the collection's public promise: a partner who
receives a package builds requests, safety duplication, and
research on the belief that institute codes, accession numbers,
taxon names, origins, and acquisition dates mean what they say.
Most exchange failures are therefore quiet ones -- a count that
never matched, a malformed country code nobody was shown, a
checksum taken from an earlier draft, a verdict chased so late
that the partner had already moved on. The checklists below
follow a package from agreement to archive so each exchange is
judged before it moves, and the questions answer what curators
ask when the first package comes back with findings.
"""

from sementa import guidance
from sementa.interchange_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "agreeing": (
        "Agree the standard and its version with the partner in writing.",
        "Declare the record count before any records are loaded.",
        "Name a contact on each side who can answer for the contents.",
        "Settle which institute code identifies the sending collection.",
        "Agree how corrections will be exchanged if validation fails.",
        "Confirm the checksum method and who computes it, and when.",
        "Record direction plainly; sent and received are not synonyms.",
        "Set the verdict window so silence has an agreed meaning.",
    ),
    "preparing": (
        "Load records as prepared; do not tidy values before validation.",
        "Keep one row per accession, numbers unique inside the package.",
        "Carry the MCPD core fields even when some values are blank.",
        "Preserve malformed values so validation can surface them.",
        "Declare the manifest record count before validating anything.",
        "Name a contact who can answer for the package contents.",
        "Note the source extract and its date beside the package.",
        "Validate, then work the issue list with errors first.",
    ),
    "validating": (
        "Read findings by field; one broken field often repeats per record.",
        "Fix data and reload the record; resolve only what is truly fixed.",
        "Waive with a reason a partner auditor would accept without asking.",
        "Let warnings travel, and say so in the covering note.",
        "Re-validate after fixes so scores describe current values.",
        "Check the declared count against loaded records every run.",
        "Treat manual findings as seriously as automatic ones.",
        "Keep the validation date; stale validation attests to old data.",
    ),
    "correcting": (
        "Correct the source system first, then reload the record.",
        "Remove and reload a record rather than editing it silently.",
        "Re-run validation after every correction batch, not at the end.",
        "Watch for fixes that create new findings in neighbouring fields.",
        "Record who corrected what when the partner supplied the fix.",
        "Never resolve an automatic issue the data has not actually fixed.",
        "Keep waived findings waived only while their reason still holds.",
        "Tell the partner which records changed between versions.",
    ),
    "waiving": (
        "Waive only findings that were seen, judged, and reasoned.",
        "Write the reason for the auditor who reads it in five years.",
        "Never waive a count mismatch or a missing accession number.",
        "Review waivers when the standard or partner requirements change.",
        "Count waivers per package; many waivers are a quality signal.",
        "Tell the partner which findings were waived and why.",
        "Revisit waived warnings when better passport data arrives.",
        "Keep waiver authority with curators, not with data loaders.",
    ),
    "dispatching": (
        "Checksum the exact bytes being sent, not an earlier draft.",
        "Send only from validated, with no open error issues standing.",
        "Record the sent date the partner will quote back to you.",
        "Attach the covering note naming warnings that travel with data.",
        "Confirm receipt through the agreed contact, not by assumption.",
        "Chase the verdict once the verdict window passes.",
        "File acceptance or rejection with its reason, then archive.",
        "Keep the sent artefact identical to the checksummed artefact.",
    ),
    "receiving": (
        "Register the package before loading records, count declared.",
        "Load passport data as received, malformed values included.",
        "Validate before receipt; the checksum binds what arrived.",
        "Match against local accessions and read every discrepancy.",
        "Accept only with open errors settled or waived on record.",
        "Report findings to the partner in field order, with examples.",
        "Never import accessions as a side effect of acceptance.",
        "Archive the received artefact exactly as it arrived.",
    ),
    "matching": (
        "Match inbound records by accession number, exactly as written.",
        "Read taxon, origin, and status discrepancies one by one.",
        "Treat provisional matches as provisional until acceptance.",
        "Investigate numbers that match nothing local before deciding.",
        "Check for duplicates inside the package before matching outward.",
        "Record which discrepancies were accepted and which were not.",
        "Ask the partner about systematic mismatches, not single rows.",
        "Keep matching reports with the package they belong to.",
    ),
    "deciding": (
        "Preview acceptance: blockers, matching, and discrepancies.",
        "Preview rejection: records and issues it would strand.",
        "Decide once; a verdict is not revised, a new package is sent.",
        "Give rejection a reason the partner can act on directly.",
        "Archive decided packages so the ledger stays readable.",
        "Record the decision date and who made the decision.",
        "Tell the partner the verdict through the agreed contact.",
        "File the decision beside the checksum it was made on.",
    ),
    "archiving": (
        "Archive only decided or deliberately abandoned packages.",
        "Keep records, issues, and waivers with the archived package.",
        "Preserve the artefact and checksum that were actually exchanged.",
        "Record why an abandoned draft was abandoned, while it is known.",
        "Make archived packages findable by partner, standard, and year.",
        "Never edit an archived package; supersede it with a new one.",
        "Review the archive when standards change their requirements.",
        "Keep retention aligned with the agreements that created packages.",
    ),
    "partner_relations": (
        "Answer findings correspondence promptly and in field order.",
        "Share examples, not just counts, when reporting data problems.",
        "Agree correction turnaround before the next exchange begins.",
        "Thank partners whose packages arrive complete and checksummed.",
        "Escalate repeated count mismatches as a process problem.",
        "Keep contact names current; exchanges stall on departed staff.",
        "Record partner preferences beside their package history.",
        "Review acceptance rates together, without blame, each year.",
    ),
    "standards": (
        "State the standard and version on every package, every time.",
        "Map local fields to MCPD descriptors once, in one place.",
        "Treat Genesys, EURISCO, and Darwin Core as different claims.",
        "Re-validate open packages when a standard revises its core.",
        "Record biological status in the agreed vocabulary, not codes.",
        "Keep institute codes in the FAO WIEWS form partners expect.",
        "Date acquisition and collecting fields in ISO form only.",
        "Teach new staff the descriptors before they load a package.",
    ),
    "data_quality": (
        "Score completeness per record, not only per package average.",
        "Chase genus-only taxon names back to determination work.",
        "Replace unknown biological status with evidence or a waiver.",
        "Fill collecting numbers from field books where they survive.",
        "Fix country codes at source so every export improves together.",
        "Watch completeness bands for drift between exchanges.",
        "Publish quality findings to the team that owns the source data.",
        "Treat repeated warnings as a backlog, not as background noise.",
    ),
    "security": (
        "Exchange packages through the channels the agreement names.",
        "Verify checksums on receipt before loading any records.",
        "Keep partner contact details out of public package notes.",
        "Restrict verdict and waiver authority to named curators.",
        "Back up the exchange ledger with the collection database.",
        "Log who dispatched, decided, and archived every package.",
        "Never send passport data beyond the agreed partner and purpose.",
        "Review access to exchange records when staff change roles.",
    ),
    "record_keeping": (
        "Record partner, direction, standard, and count at registration.",
        "Date every validation, dispatch, verdict, and archive step.",
        "Write reasons beside waivers, rejections, and abandonments.",
        "Keep issue history even after findings are resolved.",
        "Spell partner and institute names one way everywhere.",
        "Correct the ledger by amendment, never by silent overwrite.",
        "Name the curator behind every manual finding.",
        "Reconcile the ledger against artefacts at least once a year.",
    ),
    "training": (
        "Walk new curators through a rejected package before a clean one.",
        "Teach the MCPD core fields and why each one is scored.",
        "Show what a checksum binds and what it cannot prove.",
        "Practise waiver reasons until an auditor would accept them.",
        "Explain why malformed data is loaded rather than refused.",
        "Pair first dispatches with a curator who knows the partner.",
        "Review matching discrepancies together before any acceptance.",
        "Record who was trained on interchange, and when.",
    ),
    "auditing": (
        "Sample archived packages and re-check their checksums.",
        "Review waivers for reasons that still hold today.",
        "Compare declared counts against records in closed packages.",
        "Check verdict windows were chased, not merely recorded.",
        "Verify no acceptance imported accessions by side effect.",
        "Read rejection reasons for actionability, not politeness.",
        "Confirm standards claimed match the fields actually carried.",
        "Report audit findings to partner contacts where they matter.",
    ),
    "season_planning": (
        "Schedule exchanges around collecting and regeneration seasons.",
        "Agree package calendars with regular partners in advance.",
        "Budget curator time for validation findings, not just loading.",
        "Plan correction cycles before dispatch deadlines are promised.",
        "Review last year's acceptance rates before setting targets.",
        "Name package owners before the exchange season opens.",
        "Close the plan with archive and audit reviews due.",
        "Leave slack for partner verdicts that arrive late.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why load malformed passport data instead of refusing it?",
        "The malformed value is the finding. Refusing it at entry hides "
        "exactly what validation exists to surface, and the partner "
        "cannot fix what the register never showed them.",
    ),
    (
        "Can a package with warnings be sent or accepted?",
        "Yes. Warnings -- a genus-only name, an unknown biological "
        "status, a missing collecting number -- travel with the data. "
        "Only open error issues block dispatch and acceptance.",
    ),
    (
        "What does waiving an issue commit us to?",
        "That the finding was seen, judged acceptable, and reasoned on "
        "record. Waived findings are not re-raised by later validation, "
        "so the reason is the whole audit trail for that decision.",
    ),
    (
        "Does accepting an inbound package import its accessions?",
        "No. Interchange judges and reconciles passport data; matching "
        "reports what would reconcile. Creating local accessions stays "
        "a deliberate curatorial act in the registry, not a side effect.",
    ),
    (
        "Why must the declared count match before validation passes?",
        "A count mismatch means records were lost, duplicated, or never "
        "loaded. Passing validation on a partial package would attest "
        "to an exchange that did not happen as declared.",
    ),
    (
        "Why checksum before dispatch in both directions?",
        "The checksum binds the register to the artefact actually "
        "exchanged. Without it, later argument about what was sent or "
        "received has nothing solid to stand on.",
    ),
    (
        "Why is a verdict never revised?",
        "Acceptance and rejection are statements made on a checksummed "
        "artefact at a date. Changed data is a new package, so history "
        "keeps both the original judgement and its replacement.",
    ),
    (
        "Why score completeness over seven fields?",
        "The six required MCPD core fields plus the recommended "
        "collecting number are the smallest set a partner needs to "
        "identify, place, and trust a passport record.",
    ),
    (
        "Why do warnings lower the verdict but not the score?",
        "The score measures presence and correctness of scored fields; "
        "warnings mark judgement calls -- genus-only names, unknown "
        "status -- that a curator must see without distorting the count.",
    ),
    (
        "Why match only inbound packages?",
        "Matching reconciles a partner's records against our collection. "
        "Outbound records are ours already; the partner does their own "
        "matching and reports discrepancies back as findings.",
    ),
    (
        "Why keep rejected packages on record?",
        "Rejections teach both sides: which fields failed, how often, "
        "and whether the next package improved. Deleting them deletes "
        "the evidence that the gate works.",
    ),
    (
        "Why register a package before loading its records?",
        "Partner, direction, standard, and declared count are the frame "
        "records are judged inside. Loading first and framing later "
        "invites counts and standards to be fitted to whatever arrived.",
    ),
    (
        "Why are manual issues kept apart from automatic ones?",
        "Automatic findings regenerate with validation; a curator's own "
        "finding must survive re-validation untouched, or judgement "
        "would be silently overwritten by the next scoring run.",
    ),
    (
        "Why chase stale validated packages?",
        "Validation attests to data at a date. A package validated and "
        "left undispached drifts from the collection it describes, so "
        "dispatch later needs fresh validation, not old confidence.",
    ),
    (
        "Why preview acceptance and rejection?",
        "Previews show blockers, matching, and stranded records before "
        "the decision is recorded, turning an irreversible verdict "
        "into a considered one.",
    ),
    (
        "Why name a contact for every package?",
        "Findings, corrections, and verdicts need a person who can "
        "answer. Packages addressed to institutions stall; packages "
        "addressed to named curators move.",
    ),
    (
        "Why record the standard on every package?",
        "MCPD, Genesys, EURISCO, and Darwin Core make different claims "
        "about the same fields. The standard named is the contract "
        "validation judged the package against.",
    ),
    (
        "Why fix source data instead of package records?",
        "A package corrected only in the register diverges from the "
        "collection system, and the next export reintroduces every "
        "finding the curator just cleared.",
    ),
    (
        "Why archive abandoned drafts?",
        "An abandoned package records an exchange that was considered "
        "and not made, with its reasons. The next curator deserves "
        "that context instead of rediscovering it.",
    ),
    (
        "Why review partner acceptance rates?",
        "Rates by partner show where standards, training, or source "
        "data need work on either side, and they make improvement "
        "visible when correction cycles start to pay off.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
