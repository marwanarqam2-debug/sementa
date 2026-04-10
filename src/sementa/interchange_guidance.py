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
        "Agree which optional descriptors travel beyond the scored core "
        "-- donor, collecting site and date, coordinates, MLS status, "
        "DOI -- so an absent field is a choice, not a gap.",
        "Settle rights terms before data moves: SMTA and MLS status, "
        "embargo, restricted localities, and any redistribution or "
        "publication conditions attached to the records.",
        "Decide whether the exchange is a full snapshot of the holdings "
        "or a delta of records changed since the last package, and say "
        "which in the manifest.",
        "Agree how withdrawn or lost accessions are signalled, so a "
        "record absent from a snapshot is not read as still held.",
        "Settle the availability field: whether partners may request "
        "material, or the record is documentation only.",
        "Agree the language and transliteration for collector names and "
        "site text that were first written in another script.",
        "Fix a file naming convention carrying partner, direction, and "
        "date, so artefacts sort correctly in both archives.",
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
        "Carry donor institute and number and other accession numbers "
        "verbatim; they are the keys duplicate detection triangulates "
        "on, not decorative provenance.",
        "Export in UTF-8 and round-trip the file before loading; "
        "diacritics in collector and site names corrupted to mojibake "
        "will defeat matching on the partner's side.",
        "Strip spreadsheet artefacts before loading: trailing spaces, "
        "non-breaking spaces, and numbers coerced into dates by the "
        "sheet.",
        "Protect accession numbers with leading zeros from numeric "
        "coercion; 00417 and 417 are different keys to a matching "
        "routine.",
        "Check every INSTCODE against the current WIEWS register; a "
        "plausible-looking code for a defunct institute misdirects "
        "requests.",
        "Split a combined taxon string into genus, species, authority, "
        "and infraspecific rank before export, not after findings "
        "arrive.",
        "Exclude test, duplicate-working, and unaccessioned rows from "
        "the extract, and count what was excluded and why.",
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
        "Check coordinates against country of origin: a point far "
        "outside ORIGCTY flags transposed or sign-flipped latitude and "
        "longitude, which format checks alone never catch.",
        "Flag acquisition before collecting, collecting in the future, "
        "and partial dates padded with an invented day or month to "
        "satisfy an ISO field.",
        "Check elevation sign and units against the site: a collecting "
        "altitude of 4500 in a lowland delta is a feet-versus-metres "
        "slip.",
        "Flag coordinates of exactly zero, or a point in the ocean for "
        "a land collection, as placeholder values wearing real "
        "formatting.",
        "Test taxon names against the accepted-name list and report "
        "synonyms separately from misspellings; they need different "
        "remedies.",
        "Look for the same DOI on two records inside one package, which "
        "means identity was copied rather than minted per material.",
        "Check donor number without donor institute, and collecting "
        "number without collector, as half-keys that cannot triangulate "
        "anything.",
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
        "On reidentification keep the original determination traceable "
        "with determiner and date; partners may have cited the old name "
        "in work already published.",
        "Treat a wrong accession number as an identity correction: "
        "notify the partner explicitly and never renumber quietly and "
        "resend the record as if nothing changed.",
        "When a taxon authority changes but the name stands, correct "
        "SPAUTHOR alone and tell the partner it is nomenclatural, not a "
        "reidentification.",
        "Fix transposed latitude and longitude at the source with the "
        "field book open; swapping signs blindly can move a site across "
        "a border.",
        "Merge records proven to be one accession by retiring one "
        "number into other-numbers, never by deleting the retired "
        "record outright.",
        "After correcting ORIGCTY, re-check coordinates, collecting "
        "site text, and MLS eligibility, which were all judged against "
        "the old origin.",
        "Send corrections as a superseding package with a change list, "
        "not as loose amended rows the partner must splice in by hand.",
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
        "Never waive a rights mismatch: wrong MLS status or an "
        "unrestricted precise locality is legal and conservation "
        "exposure, not a data blemish a reason can absorb.",
        "A waiver for a historic country code names the modern "
        "successor mapping used for reporting, so dissolved-state "
        "origins stay interpretable in current summaries.",
        "Waive a missing collecting site only where the material is a "
        "bred line with no site to give, and say that in the reason.",
        "Time-limit waivers for data expected from a donor or "
        "expedition report, with a review date rather than an "
        "open-ended pass.",
        "Never waive a duplicated DOI or accession number; identity "
        "collisions are resolved by evidence, not absorbed by a reason.",
        "Record who else was consulted for a waiver touching rights or "
        "locality, so the judgement is visibly not one person's "
        "convenience.",
        "Re-open waivers granted under a superseded descriptor version "
        "when the package is reissued under the new one.",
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
        "Bundle the descriptor version and encoding declaration with "
        "the artefact, so the partner's parser is never guessing which "
        "MCPD revision shaped the columns.",
        "Confirm the partner can ingest DOI and other-number fields; "
        "fields silently dropped at import are duplicate evidence lost "
        "before matching ever runs.",
        "Mint or confirm GLIS DOIs before dispatch where the agreement "
        "promises them, so the sent artefact already carries stable "
        "identifiers.",
        "Run a final read of the covering note against the issue list; "
        "every waived error and travelling warning named there must "
        "still exist.",
        "Send through the channel that preserves bytes exactly; a mail "
        "system that rewraps or re-encodes text files breaks the "
        "checksum story.",
        "State the response the dispatch expects -- verdict, findings "
        "list, or acknowledgement only -- so the partner is not "
        "guessing the ask.",
        "Keep the dispatch receipt, message identifier, or upload "
        "confirmation filed with the checksum it carried.",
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
        "Load restricted locality and coordinate records "
        "access-controlled on receipt; precise collecting sites are "
        "never published by default while a verdict pends.",
        "Check the SMTA or MLS terms accompanying the data match the "
        "records claimed under them; passport data arriving without its "
        "terms is held undecided, not accepted.",
        "Quarantine inbound records from any public catalogue until the "
        "verdict, however complete they look on arrival.",
        "Check the artefact against the manifest before loading: file "
        "name, record count, standard, and encoding all as declared.",
        "Note records claiming our own institute code in an inbound "
        "package; they are either returns, errors, or someone else's "
        "claim on our identity.",
        "Hold records under embargo or restricted terms out of shared "
        "indexes from the moment of receipt, not from acceptance.",
        "Acknowledge receipt with the checksum received, so the partner "
        "knows the bytes that arrived are the bytes they sent.",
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
        "Triangulate beyond accession number: collecting number, taxon, "
        "site, and date together expose the same gathering held under "
        "different numbers at two institutes.",
        "Remember ACCENUMB is unique only inside INSTCODE; the same "
        "number under another institute code is a different accession "
        "until provenance evidence says otherwise.",
        "Normalise case, spacing, and punctuation only for candidate "
        "generation; confirm a match on the values exactly as written.",
        "Match on DOI first where both sides carry one, then fall back "
        "to institute-plus-number, then to collecting provenance.",
        "Treat a taxon mismatch on an otherwise exact number match as a "
        "possible reidentification to discuss, not as proof of "
        "non-identity.",
        "Look for one inbound record matching two local accessions, "
        "which exposes a local duplicate the exchange just did us a "
        "favour by finding.",
        "Record match confidence and the evidence used, so a later "
        "curator can see why two records were declared the same "
        "material.",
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
        "If only a subset of records is sound, reject and ask for a "
        "split package rather than accepting the whole; a verdict "
        "covers every record the checksum binds.",
        "Record which optional descriptors were actually received at "
        "acceptance, so later absence of donor or coordinate data is "
        "not blamed on the wrong side of the exchange.",
        "Check embargo, MLS, and locality restrictions one last time "
        "before acceptance makes the records ours to publish or share "
        "onward.",
        "Where acceptance depends on a partner promise -- a corrected "
        "file, missing terms -- reject or defer; do not accept on a "
        "promise.",
        "Name in the verdict which records, if any, are accepted for "
        "documentation only and not for distribution or safety "
        "duplication.",
        "If the partner disputes a rejection, answer from the archived "
        "artefact and findings, not from a re-extract of current data.",
        "Record the decision against the standard version judged, so a "
        "later revision does not retroactively make the verdict look "
        "lax.",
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
        "Archive the SMTA terms and embargo correspondence beside the "
        "artefact; passport data separated from its terms cannot be "
        "lawfully reinterpreted years later.",
        "Preserve superseded determinations and former numbers in the "
        "archived package, so citations to the old name or number still "
        "resolve to this exchange.",
        "Archive the field-mapping table and extract query beside the "
        "artefact, so the package can be reproduced or explained years "
        "later.",
        "Store the covering note, verdict correspondence, and "
        "acknowledgement with the package, not in a personal mailbox.",
        "Verify archived artefacts open and checksum correctly on a "
        "schedule; silent storage corruption is found by checking, not "
        "by hoping.",
        "Keep superseded packages linked to their successors in both "
        "directions, so following a citation lands on current data with "
        "history visible.",
        "Apply the retention period from the exchange agreement, and "
        "record any legal or donor condition that extends it.",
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
        "Share duplicate suspicions with the partner holding the same "
        "collecting number, and coordinate safety duplication instead "
        "of both sides regenerating the same gathering.",
        "Notify partners proactively when reidentification or "
        "renumbering touches records they already hold; do not leave "
        "them to discover it in the next package.",
        "Offer a small trial package before a first full exchange, so "
        "format and vocabulary problems surface on fifty records, not "
        "fifty thousand.",
        "Share the validation rules in advance; partners who can "
        "pre-check send packages that pass first time.",
        "Agree a named deputy contact for leave and departures, and "
        "test the address before a deadline depends on it.",
        "Report back what became of accepted records -- catalogued, "
        "duplicated for safety, requested -- so partners see the value "
        "of clean data.",
        "Raise a partner's systematic error once, with the pattern and "
        "examples, rather than annotating every affected record "
        "separately.",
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
        "Map numeric SAMPSTAT codes to the biological-status vocabulary "
        "losslessly; collapsing wild, weedy, and landrace into one "
        "label destroys what partners select on.",
        "Carry the GLIS DOI alongside ACCENUMB, never instead of it: "
        "the DOI identifies material across institutes, the local "
        "number identifies it on our shelves.",
        "Map COLLSRC collecting-source codes explicitly; a farm, a "
        "market, and a wild habitat imply different provenance and "
        "different rights.",
        "Carry CROPNAME and ACCENAME where they exist, since partners "
        "and farmers often search by the name the material is known "
        "under.",
        "Record storage type and safety-duplication site in DUPLSITE "
        "and STORAGE terms, so backup claims are checkable rather than "
        "asserted.",
        "Distinguish Genesys upload fields from MCPD exchange fields; a "
        "record valid for one can still be incomplete for the other.",
        "When Darwin Core is the claim, map occurrence terms honestly "
        "and do not dress a genebank accession as a wild observation.",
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
        "State georeference precision honestly: flag rounded "
        "coordinates and locality centroids as such, rather than "
        "publishing false precision for old collections.",
        "Chase missing donor and collecting provenance first for MLS "
        "and available material partners actually request; provenance "
        "effort follows demand, not alphabet order.",
        "Audit authority strings for inconsistent abbreviation, which "
        "splits one taxon into several apparent names in partner "
        "indexes.",
        "Replace placeholder values such as unknown, n/a, and a dash "
        "with true blanks, so completeness scoring measures absence "
        "honestly.",
        "Prioritise georeferencing records partners request most, using "
        "site text and collector itineraries before guessing from a "
        "map.",
        "Check acquisition dates against institute history; material "
        "acquired before the collection existed signals a copied or "
        "defaulted date.",
        "Track completeness by collecting mission and donor, so quality "
        "work targets the source cohort that produced the gaps.",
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
        "Generalise coordinates of rare or endangered taxa in public "
        "exports and release precise sites only under agreement; "
        "locality data can endanger the population.",
        "Verify institute code and contact domain before sending "
        "restricted records; a plausible partner name is not proof the "
        "requester holds that collection.",
        "Treat pre-release and embargoed passport data as confidential "
        "until the release date, including in screenshots and meeting "
        "slides.",
        "Limit bulk export rights to named roles and log large "
        "downloads of partner-supplied records.",
        "Redact precise localities of threatened taxa in every public "
        "view, and test the redaction after each catalogue release.",
        "Verify a changed partner contact or bank-detail-style "
        "instruction through a second channel before sending restricted "
        "data to a new address.",
        "Remove partner data from laptops and shared drives once the "
        "exchange closes, keeping only the archived artefact under "
        "access control.",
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
        "Log the descriptor-mapping version used for each package; the "
        "same local field mapped differently years apart explains "
        "discrepancies no curator remembers causing.",
        "Index DOI, donor number, and other numbers in the ledger, so "
        "duplicate queries are answerable without reopening every "
        "archived artefact.",
        "Log the extract date, query, and source-system version for "
        "each package, so drift between packages can be explained "
        "record by record.",
        "Record DOI minting and any DOI metadata updates against the "
        "package that first carried them.",
        "Keep a change log per accession for identity-bearing fields: "
        "number, taxon determination, origin, and rights status.",
        "File trial packages and failed uploads as attempts with "
        "outcomes, so a missing package in the sequence is explained, "
        "not suspicious.",
        "Reconcile the ledger against the public catalogue annually; "
        "records published but never exchanged, or exchanged but never "
        "published, both need reasons.",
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
        "Teach duplicate detection on real cases: one gathering, two "
        "institutes, different accession numbers, reconciled through "
        "collecting number, site, and date.",
        "Drill the awkward values -- historic country codes, partial "
        "dates, leading zeros, diacritics -- because clean examples "
        "never show where exchanges break.",
        "Have trainees validate a package seeded with known faults -- "
        "transposed coordinates, coerced numbers, a duplicated DOI -- "
        "and score what they catch.",
        "Teach the difference between a synonym, a misspelling, and a "
        "reidentification, with real examples from the collection's own "
        "history.",
        "Walk through an SMTA and an embargo letter beside the records "
        "they govern, so rights terms are read as data, not paperwork.",
        "Practise writing a rejection a partner can act on: field, "
        "example records, expected remedy, and what happens next.",
        "Pair a trainee with the curator who owns a partner "
        "relationship for one full correction cycle, start to verdict.",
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
        "Sample accepted packages and re-check that MLS and SMTA terms "
        "still match what was distributed or published from those "
        "records since the verdict.",
        "Audit public exports for restricted coordinates leaking past "
        "generalisation, and confirm embargo expiries were honoured on "
        "the date agreed, not eventually.",
        "Recompute completeness on a sample of archived packages and "
        "confirm the recorded scores reproduce from the artefacts.",
        "Check that records accepted under restriction never appeared "
        "in public exports, by searching the catalogue as an outsider "
        "would.",
        "Sample DOIs and confirm they resolve to metadata matching the "
        "accession they were minted for.",
        "Verify every dispatched package has a verdict, an open chase, "
        "or a recorded abandonment; silence is not a status.",
        "Audit waiver reasons for boilerplate: identical text across "
        "unlike findings means judgement was templated, not exercised.",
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
        "Time exchanges before safety-duplication and regeneration "
        "decisions, so known duplicate holdings shape what actually "
        "needs regenerating this season.",
        "Schedule DOI registration and Genesys or EURISCO uploads after "
        "verdicts settle, not before corrections land and the published "
        "record needs chasing.",
        "Sequence large exchanges after regeneration and viability "
        "results land, so availability statements in the data are "
        "current.",
        "Plan DOI minting and catalogue uploads in batches with the "
        "partner's release calendar, not against it.",
        "Reserve curator time for the correction cycle a first exchange "
        "with a new partner always needs, however clean the trial "
        "looked.",
        "Schedule the annual ledger-to-catalogue reconciliation and "
        "archive checksum verification in a quiet month, and protect "
        "the dates.",
        "Agree next year's exchange calendar with regular partners "
        "before collecting season fills every diary.",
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
        "a deliberate curatorial act in the registry, not a side "
        "effect.",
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
        "status -- that a curator must see without distorting the "
        "count.",
    ),
    (
        "Why match only inbound packages?",
        "Matching reconciles a partner's records against our "
        "collection. Outbound records are ours already; the partner "
        "does their own matching and reports discrepancies back as "
        "findings.",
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
        "the decision is recorded, turning an irreversible verdict into "
        "a considered one.",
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
        "and not made, with its reasons. The next curator deserves that "
        "context instead of rediscovering it.",
    ),
    (
        "Why review partner acceptance rates?",
        "Rates by partner show where standards, training, or source "
        "data need work on either side, and they make improvement "
        "visible when correction cycles start to pay off.",
    ),
    (
        "The same collecting number appears at two institutes. Are the " "accessions duplicates?",
        "Possibly, not certainly. Collecting number with matching "
        "taxon, site, and date is strong evidence of one gathering "
        "split between holders, but seed lots diverge through "
        "regeneration drift and selection. Record the suspicion, "
        "coordinate safety duplication, and keep both accessions until "
        "genetic or provenance evidence settles identity.",
    ),
    (
        "What country code serves material collected in a state that no " "longer exists?",
        "Keep the historic origin as collected and map it to modern "
        "successors for reporting, with the mapping named in any "
        "waiver. Rewriting ORIGCTY to a present-day code invents a "
        "collecting locality nobody visited and breaks comparison with "
        "the field book and donor records.",
    ),
    (
        "A taxon was reidentified after the partner accepted our " "package. What changes?",
        "The accepted artefact and verdict stand; the correction "
        "travels as a new package or formal notification naming old and "
        "new determinations, determiner, and date. The DOI persists "
        "across the name change, which is exactly why material identity "
        "must not rest on taxon alone.",
    ),
    (
        "A partner asks us to redact localities after acceptance. Can " "the record be edited?",
        "Future publication and onward sharing are restricted at once "
        "and the restriction is filed with the package, but the "
        "archived artefact and checksum are never rewritten. Redaction "
        "governs use from now on; it does not falsify what was "
        "exchanged and judged at the time.",
    ),
    (
        "Should an exchange be a full snapshot or a delta?",
        "A snapshot lets absence speak -- withdrawn accessions "
        "disappear visibly -- but costs more to validate. A delta is "
        "lighter yet needs tombstone records and a trusted baseline, or "
        "partners drift apart silently.",
    ),
    (
        "What do we do with records absent from a partner's new snapshot?",
        "Treat absence as a question, not a deletion. Confirm whether "
        "the accession was lost, merged, withdrawn from availability, "
        "or simply out of scope before retiring the local copy.",
    ),
    (
        "Why mint DOIs before dispatch rather than after acceptance?",
        "The DOI is part of the identity the partner validates and "
        "matches on. Minting afterwards changes the artefact that was "
        "judged and forces a second exchange to convey one identifier.",
    ),
    (
        "A record's coordinates fall in the sea. Waive or correct?",
        "Correct or blank them with a reasoned finding. Zero and ocean "
        "points are usually placeholders or sign errors, and publishing "
        "them sends collectors and modellers to a place the material "
        "never grew.",
    ),
    (
        "Why keep trial packages in the ledger?",
        "A trial explains the shape of the first real package: which "
        "vocabulary and format faults were found cheaply. Deleting it "
        "makes the partner's improvement look like luck and loses the "
        "training example.",
    ),
    (
        "Can documentation-only records be safety duplicated?",
        "Only if the terms say so. Availability for documentation is "
        "not availability for distribution or duplication; the verdict "
        "should name the permitted uses record by record.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
