"""Certification method notes: how to read the reports honestly.

Split from certification_depth so the briefing logic stays
readable beside the notes it cites. Each note states a
denominator, a threshold, or a trap: what a queue counts, what
it cannot see, and which figure to quote when arguing for
inspector time, laboratory capacity, or a decision.
"""

from sementa import declarations
from sementa.store import Store

_NOTES: tuple[str, ...] = (
    "An application's standing is its latest verified inspection "
    "and latest verified lab test; recorded and superseded evidence "
    "never certifies anything.",
    "Awaiting inspection and awaiting lab test count open "
    "applications only; a draft application is paperwork, not a "
    "queue, until it is submitted.",
    "Awaiting decision means both verified evidences stand; it does "
    "not promise the decision will be favourable, only that nothing "
    "blocks taking one.",
    "Overdue decisions are judged by decision_due_date against "
    "today, longest overdue first; no status needs remembering to "
    "set it.",
    "The decision clock starts at submission and runs 30 days by "
    "default; evidence arriving late does not restart it.",
    "Expiry refuses before the due date, so it cannot be used to "
    "dodge a decision that is merely awkward.",
    "Unverified evidence sorts oldest recorded first across "
    "inspections and lab tests together, because verification delay "
    "is decision delay.",
    "A failed verdict names every standard missed in "
    "failure_reasons; a pass has empty failure_reasons by schema "
    "check, never by habit.",
    "Endpoints pass: isolation exactly at the minimum and "
    "germination exactly at the floor meet the standard.",
    "Off-types are judged per 10,000 plants examined, computed from "
    "the count and denominator on the row, so a small examination "
    "cannot hide behind a small count.",
    "Standards snapshot onto inspections and lab tests; revising a "
    "scheme standard never rewrites a past verdict.",
    "Scheme standards change only in draft; an active scheme's "
    "revision is a new scheme, not an edit under live applications.",
    "Parent class gates the multiplication chain: pre-basic grows "
    "only from pre-basic, basic from pre-basic or basic, certified "
    "from any earlier or equal class.",
    "One seed lot carries one open application; a second live claim "
    "on the same lot refuses until the first ends.",
    "An application may name no lot at all before harvest; the crop "
    "and variety then carry the claim until a lot exists.",
    "Certify requires verified passes at the requested class, "
    "re-judged from raw figures, not from snapshotted verdicts "
    "alone.",
    "Downgrade requires an honest failure at the requested class "
    "and a pass at the awarded class; evidence meeting the "
    "requested standard must be certified, not downgraded by habit.",
    "No decision promotes seed a generation: the awarded class is "
    "the requested class or one below it, always.",
    "Reject requires verified evidence and a rationale; an "
    "unevidenced rejection is an opinion and refuses.",
    "Every decision is checked by a second person, never the "
    "decider, enforced in the operation and again in the schema.",
    "Evidence verification is likewise a second person: the "
    "inspector and the analyst never verify their own figures.",
    "Certificate numbers are unique among standing decisions; a "
    "superseded decision's number may be reissued only because it "
    "no longer stands.",
    "A favourable certificate expires 365 days after decision by "
    "default; labels refuse after expiry even if seed remains.",
    "Labels issue only on a standing favourable decision: never on "
    "a rejection, never while an appeal freezes the decision, never "
    "on a superseded one.",
    "Label serial ranges are contiguous and their length is the "
    "issued count by schema check; gaps must be voided, not skipped "
    "silently.",
    "Issued minus voided labels, times package size, never exceeds "
    "the declared quantity; labels cannot outrun the seed.",
    "Voiding is by count with a reason; used labels cannot be "
    "voided because seed sold under them stays sold.",
    "Remaining labels are issued minus voided minus used, computed "
    "on every read; no stored counter can drift.",
    "A batch partly voided twice keeps one status and two audited "
    "count moves; the reason on the row is the latest.",
    "Exhausted means remaining reached zero through use, with or "
    "without voids along the way; voided means none were ever used.",
    "Label colour follows the class standard -- pre-basic white "
    "with violet stripe, basic white, certified blue -- and copies "
    "onto each batch.",
    "Appeals must lodge within 30 days of the decision date; after "
    "the window the decision is final however unhappy the "
    "applicant.",
    "An open appeal freezes label issue but not label use; seed "
    "already packed under issued labels is not recalled by an "
    "argument.",
    "Appeal review is a fresh person: neither decider nor checker " "reviews their own decision.",
    "Upheld restores the decision to issued and unfreezes labels; "
    "overturned supersedes it and voids every remaining label by "
    "count.",
    "Overturning returns the application to in_progress for a fresh "
    "decision on the same evidence; the losing decision is never "
    "edited back to life.",
    "Withdrawing an appeal restores the decision exactly as "
    "upholding does, with the withdrawal reason kept instead of a "
    "resolution.",
    "Open appeals older than 45 days are overdue; the queue states "
    "age so frozen labels have a visible cost.",
    "Decision outcomes count standing decisions only; a superseded "
    "decision is history, not a second vote in the season's totals.",
    "The census names every requested class and status at zero, so "
    "a season with no pre-basic work shows the empty row rather "
    "than hiding it.",
    "Fee summary states streams separately: application fees as "
    "charged, inspection and lab fees as scheme rate times verified "
    "evidence, label fees as issued.",
    "Inspection and lab fee figures are estimates from rates, not "
    "invoices; quote them as such when arguing capacity.",
    "Money is integer cents in every report; means are stated for "
    "days and percentages, never for money.",
    "Area and declared quantity are floats because agronomy states "
    "them so; labelled kilograms round to two decimals.",
    "Purity, other seed, and inert percentages must close to 100 "
    "within tolerance or the lab test refuses at recording.",
    "Moisture is a ceiling, not a target: seed dried far below it "
    "passes, and the report does not grade the drying.",
    "Germination below the class floor fails even when purity is "
    "perfect; the triad is judged together, never averaged.",
    "Disease percentage is plants showing seed-borne disease at "
    "inspection, not a laboratory health test; the two evidences "
    "answer different questions.",
    "Weeds per square metre and weed seeds per kilogram are "
    "different findings -- field burden versus cleaned-lot "
    "contamination -- and fail independently.",
    "Isolation is measured to the nearest contaminating pollen "
    "source the inspector found; the register cannot see the source "
    "nobody walked to.",
    "Quality grading deducts most for missing verified evidence, "
    "because every other judgement about that application is "
    "borrowed.",
    "Stale evidence -- verified more than 180 days ago -- deducts "
    "separately from failed evidence; one wants a rerun, the other "
    "wants a decision.",
    "An overdue decision deducts in quality grading even when the "
    "evidence passes; a late yes costs a sowing season like a no.",
    "Portfolio quality grades open applications worst first; "
    "decided applications are history and leave the call list.",
    "The briefing reading prioritises overdue decisions over "
    "overdue appeals, unverified evidence, failures, and awaiting "
    "queues, one sentence at a time.",
    "Dashboard attention includes failures and expired "
    "certificates, so a healthy dashboard means nothing is flagged, "
    "not merely nothing is late.",
    "Previews share blocker logic with the operations they "
    "rehearse; a preview saying ready and an operation refusing is "
    "a bug, never an opinion.",
    "Guidance checklists run six phases -- scheme and standards, "
    "applications, field inspection, laboratory testing, decisions "
    "and labels, appeals and records -- thirty steps each, in the "
    "order seed actually travels.",
    "Export-shaped rows state codes beside ids so a printed report "
    "stays attributable without the database open.",
    "Status reasons are present exactly where the lifecycle demands "
    "them -- suspended or retired scheme, withdrawn or expired "
    "application, superseded evidence or decision, voided labels, "
    "withdrawn appeal -- and empty elsewhere by schema check.",
    "Variety registration and seed certification answer different "
    "questions: DUS fixes the variety, certification attests the "
    "lot, and reports should never merge the two counts.",
    "Generation limits cap how far certified seed may stand from "
    "basic seed; a lot beyond the limit fails on pedigree however "
    "clean its laboratory figures.",
    "Hybrid lots carry two parental pedigrees, and a failure in "
    "either component -- shedding females or impure males -- is a "
    "failure of the hybrid lot.",
    "Time isolation is judged on documented flowering dates with "
    "margin for weather, never on the sowing dates the applicant "
    "intended.",
    "Post-control grow-out results arrive after sale by design; "
    "they audit the system and the parent multiplication, not the "
    "individual buyer's crop.",
    "Mass balance is a fraud control, not bookkeeping: declared "
    "quantity that the field area, sowing rate, and cleaning loss "
    "cannot explain deserves questions before labels.",
    "Replicate germination counts are judged against a tolerance "
    "table before averaging; an out-of-tolerance spread is a "
    "retest, not a wider average.",
    "Hard, fresh, and dead seed are separate endings to a "
    "germination test, and only the standard's stated combination "
    "of them forms the label figure.",
    "Dormancy-breaking treatment is part of the prescribed method, "
    "so a result without it on a dormant crop is an incomplete "
    "test, not a failing lot.",
    "Specific contaminant searches state the weight searched; a nil "
    "return from 100 grams and from a kilogram are different "
    "assurances.",
    "Varietal identity methods have different detection limits -- "
    "grow-out, electrophoresis, DNA markers -- and the method used "
    "belongs beside the result.",
    "Thousand seed weight is reported with purity because it "
    "converts a percentage into a sowing rate and exposes lots "
    "whose seed size contradicts the variety.",
    "Vigour tests support germination for stressful sowing "
    "conditions; they never replace the germination floor the "
    "standard names.",
    "Coated seed figures state their basis -- coated unit or seed "
    "within -- because coating weight inside pure seed inflates the "
    "percentage.",
    "Sealing protects the label after issue; label counts reconcile "
    "the register, seals reconcile the bags.",
    "Re-bagging, lot splitting, and revalidation are labelling "
    "events with counts both ways, never quiet repackaging under "
    "old serials.",
    "Revalidation after expiry rests on a fresh sample and a fresh "
    "germination test; it extends paper, not seed life.",
    "Derogations are time-limited and labelled as such, so "
    "emergency seed does not silently become the standard the "
    "market expects next season.",
    "Appeal statistics by ground are a training signal: recurring "
    "counting errors and misdrawn samples point at process, not at "
    "individual applicants.",
    "Published registers show lot, variety, and class; applicant "
    "personal data stays in the file, because the market needs the "
    "seed's identity, not the grower's address.",
    "Seed-health standards name pathogen and method together, "
    "because a nil result means only what the method could detect.",
    "Sampling intensity scales with lot size, so representativeness "
    "is a published table rather than an inspector's habit.",
    "Parent seed reconciliation tests pedigree arithmetically: "
    "area, sowing rate, and parent quantity must be able to "
    "coexist.",
    "Rotation interval and residual herbicide belong to field "
    "history, and both can defeat an otherwise isolated crop.",
    "Flowering nick is judged in hybrid fields because pollen shed "
    "mistimed against female receptivity fails seed set however "
    "pure the parents.",
    "Proficiency ring tests qualify the laboratory, not the lot; an "
    "outlying bench weakens every result it issued in the period.",
    "Divider condition is part of sampling validity, since a biased "
    "reduction step distorts purity and weed counts before analysis "
    "begins.",
    "Germinator logs convert prescribed conditions from an "
    "assertion into evidence that can be checked beside a disputed "
    "result.",
    "Remaining certified quantity is tracked beside remaining "
    "labels, because partial sales can exhaust seed while labels "
    "still stand.",
    "Precedent by appeal ground keeps like cases alike, and "
    "published cost rules keep retests from deterring valid "
    "challenges.",
)


def method_notes(store: Store) -> dict[str, object]:
    """Definitions, standards, and thresholds behind the reports."""
    _ = store
    return {
        "seed_classes": list(declarations.CERT_SEED_CLASSES),
        "label_colours": dict(declarations.CERT_LABEL_COLOURS),
        "default_standards": {
            seed_class: dict(standard)
            for seed_class, standard in declarations.CERT_DEFAULT_STANDARDS.items()
        },
        "decision_due_days": declarations.CERT_DECISION_DUE_DAYS,
        "appeal_window_days": declarations.CERT_APPEAL_WINDOW_DAYS,
        "appeal_review_days": declarations.CERT_APPEAL_REVIEW_DAYS,
        "certificate_validity_days": declarations.CERT_CERTIFICATE_VALIDITY_DAYS,
        "evidence_stale_days": declarations.CERT_EVIDENCE_STALE_DAYS,
        "notes": list(_NOTES),
    }


__all__ = ["method_notes"]
