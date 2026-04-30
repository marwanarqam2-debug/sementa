"""Certification reference: glossary and frequently asked questions."""

GLOSSARY: dict[str, str] = {
    "seed certification": "the attested chain from parent seed through field inspection "
    "and laboratory testing to a labelled lot of a stated class",
    "certification scheme": "one authority's published standards and fees for pre-basic, "
    "basic, and certified seed of a crop group",
    "pre-basic seed": "the earliest multiplication class, strictest standards, white "
    "label with diagonal violet stripe",
    "basic seed": "the class multiplied from pre-basic or basic parents to "
    "produce certified seed, white label",
    "certified seed": "the commercial class multiplied for sowing, blue label, "
    "loosest of the three standards",
    "seed class": "a generation in the multiplication chain -- pre-basic, basic, "
    "certified -- each with its own standard",
    "class standard": "the field and laboratory bar for one class of one scheme: "
    "isolation, off-types, weeds, disease, purity, germination, "
    "moisture",
    "parent seed": "the seed sown to produce the crop under application; its class "
    "gates the class that may be requested",
    "multiplication chain": "the generation sequence breeder to pre-basic to basic to "
    "certified that certification attests",
    "application": "one lot or declared crop put forward for one class under one "
    "scheme, with applicant, field, and quantity stated",
    "applicant": "the person or organisation claiming certification and "
    "answerable for the declaration",
    "declared quantity": "kilograms of cleaned seed the application states; labels are "
    "capped against it",
    "isolation distance": "metres from the seed crop to the nearest contaminating pollen "
    "source, judged against the class minimum",
    "contaminating pollen": "pollen from another variety or crop that would cross into the "
    "seed crop and break varietal purity",
    "off-type": "a plant visibly not true to the variety description, counted "
    "per 10,000 plants examined",
    "variety description": "the published distinguishing characters against which "
    "off-types are judged in the field",
    "rogueing": "removing off-type and diseased plants from the seed crop "
    "before they shed pollen or seed",
    "volunteer": "a plant from seed shed by a previous crop, an off-type the rotation planted",
    "field inspection": "a timed walk of the growing crop judging isolation, off-types, "
    "weeds, and disease",
    "pre-flowering inspection": "the first walk, judging isolation and volunteers while both "
    "can still be remedied",
    "flowering inspection": "the walk at flowering, when off-types show their flowers, "
    "height, and maturity",
    "pre-harvest inspection": "the final walk for late weeds, disease, and lodging before the "
    "combine arrives",
    "plants examined": "the denominator of the off-type rate; the rate per 10,000 is "
    "only as true as this count",
    "weeds per square metre": "field weed burden in representative quadrats, judged against "
    "the class maximum",
    "seed-borne disease": "disease carried in or on the seed, scored in the field as "
    "percentage of plants showing symptoms",
    "border discard": "excluding seed from field borders nearest contamination, a "
    "remedy for marginal isolation",
    "laboratory test": "analysis of a representative sample of the cleaned lot for "
    "purity, germination, and moisture",
    "analytical purity": "percentage by weight of pure seed of the stated species in the "
    "working sample",
    "pure seed": "seed of the stated species, including immature and damaged "
    "seed that still counts as the species",
    "other crop seed": "seed of other cultivated species in the sample, stated "
    "separately from weed seed and inert matter",
    "weed seed": "seed of weed species in the cleaned lot, counted per kilogram "
    "against the class maximum",
    "inert matter": "non-seed material in the sample -- chaff, soil, broken "
    "fragments -- completing the purity arithmetic",
    "germination percent": "normal seedlings from the prescribed test conditions, judged "
    "against the class floor",
    "normal seedling": "a seedling with the essential structures to become a normal "
    "plant; the only kind the germination figure counts",
    "abnormal seedling": "a germinated seedling lacking essential structures, stated in "
    "notes and never counted as germinated",
    "dormancy": "viable seed that will not germinate under test conditions "
    "until its dormancy breaks; not death",
    "moisture percent": "water content of the seed as received, judged against the "
    "class ceiling for safe storage",
    "working sample": "the prescribed weight of seed drawn from the submitted sample for analysis",
    "retained sample": "the portion kept until decision and appeal window pass, so a "
    "disputed result can be rerun",
    "sample code": "the identifier tying the tested seed to the lot and "
    "application it represents",
    "verdict": "pass or fail, computed from figures against the snapshotted "
    "standard, never asserted",
    "failure reasons": "every standard a failing verdict missed, named with figures, "
    "empty exactly when the verdict passes",
    "snapshot standard": "the standard copied onto an inspection or lab test row, so "
    "later revisions never rewrite the verdict",
    "evidence": "inspections and lab tests together; only verified evidence " "carries a decision",
    "verification": "a second person's check of recorded evidence; the recorder "
    "never verifies their own figures",
    "supersede": "to retire a record in favour of a rerun or fresh decision, "
    "reason kept, history preserved",
    "decision": "certify, downgrade, or reject, taken on verified evidence and "
    "checked by a second person",
    "certify": "to award the class requested because the evidence passes its standard",
    "downgrade": "to award a lower class the evidence passes after honestly "
    "failing the class requested",
    "reject": "to refuse certification on verified evidence with a rationale "
    "the applicant can appeal",
    "awarded class": "the class a favourable decision grants; the requested class or "
    "one below it, never above",
    "decider": "the person taking the decision and signing its rationale",
    "checker": "the second person checking the decision; never the decider, "
    "enforced in the schema",
    "certificate number": "the unique number of a standing favourable "
    "decision, printed on its labels",
    "certificate expiry": "the date after which labels may no longer issue under a "
    "decision, 365 days by default",
    "official label": "authority-issued, class-coloured label attesting the lot's "
    "class and certificate",
    "supplier label": "a label printed under licence following the same counts and "
    "caps as official labels",
    "label batch": "one serial range of labels issued against one decision, "
    "counted issued, voided, used, remaining",
    "serial range": "the contiguous label numbers of a batch; its length is the "
    "issued count by schema check",
    "voided labels": "labels cancelled by count with a reason -- spoiled, surplus, "
    "or overturned -- never deleted",
    "used labels": "labels recorded on packed seed; they cannot later be voided",
    "remaining labels": "issued minus voided minus used, computed on every read",
    "labelled kilograms": "seed surviving labels can cover: issued minus "
    "voided, times package size",
    "package size": "kilograms per labelled bag, the multiplier in the label cap arithmetic",
    "label colour": "the class colour -- pre-basic white-violet, basic white, "
    "certified blue -- copied onto each batch",
    "appeal": "a lodged challenge to a decision inside its window, freezing "
    "label issue until resolved",
    "appellant": "the person lodging the appeal and stating its grounds",
    "grounds": "the specific basis of an appeal -- wrong standard, wrong "
    "sample, counting error, new evidence",
    "reviewer": "the fresh person reviewing an appeal; neither decider nor checker",
    "upheld": "an appeal outcome leaving the decision standing and unfreezing its labels",
    "overturned": "an appeal outcome superseding the decision, voiding remaining "
    "labels, and reopening the application",
    "decision due date": "submission plus the decision window, 30 days by default; "
    "overdue is judged by this date",
    "appeal window": "the 30 days from decision date in which an appeal may lodge",
    "review window": "the 45 days an open appeal may wait before it queues as overdue",
    "open application": "draft, submitted, or in progress: still owed an ending",
    "in progress": "an application with first evidence recorded and no decision yet",
    "withdrawn": "an application or appeal ended by its owner with the reason kept",
    "expired application": "a claim ended past its decision due date because the season outran it",
    "suspended scheme": "a scheme taking no new applications while the authority "
    "investigates, reason on record",
    "retired scheme": "a scheme closed once no open application depends on it",
    "fee snapshot": "the application fee copied from the scheme at creation, immune "
    "to later fee changes",
    "label fee": "per-label charge in cents, multiplied by issued count on each batch",
    "stale evidence": "verified evidence older than 180 days, deducting in quality "
    "grading until rerun",
    "quality grade": "the deduction-scored standing of an open application, worst "
    "first in the portfolio",
    "blockers": "every gate a previewed operation would fail, named before the "
    "attempt is committed",
    "census": "applications by class and status with every cell named at "
    "zero, so the grid never changes shape",
    "healthy dashboard": "no attention lines at all: nothing overdue, "
    "unverified, failed, or expired",
    "transect": "the systematic walk across a field on which plants are "
    "examined, chosen to represent the whole crop",
    "quadrat": "the measured square in which weeds are counted to give the "
    "per-square-metre figure",
    "bench sheet": "the analyst's raw counting record behind a lab test, kept by "
    "sample code for audit",
    "breeder seed": "seed produced under the breeder's direct control from which "
    "pre-basic multiplication starts",
    "maintainer": "the person or organisation responsible for keeping a variety "
    "true to its description across generations",
    "DUS testing": "examination of a variety for distinctness, uniformity, and "
    "stability before it may be marketed",
    "post-control grow-out": "plots sown from certified lots to check varietal purity after "
    "the seed has been sold",
    "hybrid seed": "seed from a controlled cross between two parental lines, "
    "certified for the cross, not for either parent",
    "male-sterile line": "a female parent that produces no viable pollen, so seed set on "
    "it must come from the male parent",
    "restorer line": "a male parent carrying genes that restore fertility in the "
    "hybrid plants grown from the seed",
    "detasseling": "removing tassels from female maize rows before pollen shed so "
    "they are pollinated only by male rows",
    "time isolation": "separation by flowering date rather than distance, claimed "
    "only with records proving the gap",
    "barrier crop": "a tall or dense crop planted between a seed crop and a "
    "contaminating source to intercept pollen",
    "adventitious presence": "unintended low-level presence of another variety, species, or "
    "trait in a seed lot",
    "varietal purity": "the proportion of plants or seed true to the stated variety, "
    "as distinct from physical purity by weight",
    "thousand seed weight": "weight of a thousand seeds, used to set sowing rates and to "
    "sanity-check a lot's identity",
    "vigour": "the seed's capacity to emerge rapidly and uniformly under "
    "field stress, beyond laboratory germination",
    "hard seed": "viable seed whose coat prevents water uptake, common in "
    "legumes, counted apart from dead seed",
    "fresh seed": "ungerminated seed that remains firm and apparently viable at "
    "the end of a germination test",
    "referee test": "a repeat analysis by an independent laboratory to settle a "
    "disputed result, usually on the retained sample",
    "tolerance table": "the permitted spread between replicate counts or repeat tests "
    "before a result must be rerun",
    "primary sample": "one portion drawn from one point in a lot; many primary "
    "samples composite into the submitted sample",
    "composite sample": "the mixed primary samples from a lot, divided down to the "
    "submitted and working samples",
    "maximum lot size": "the largest weight one sample may represent; larger quantities "
    "split into separate lots",
    "sealing": "closing a package so opening is evident, protecting the "
    "label's claim about the contents",
    "mass balance": "reconciliation of harvested, cleaned, discarded, and declared "
    "weights for one lot",
    "derogation": "a time-limited authorisation to market seed below the usual "
    "standard, typically in a shortage",
    "equivalence": "recognition that another country's certification meets the "
    "home scheme's requirements",
    "phytosanitary certificate": "the plant-health document for export, separate from the seed "
    "certificate and its label",
    "ergot": "a fungal disease replacing grain with dark sclerotia that are "
    "toxic and counted specifically in lots",
    "bolter": "a biennial plant flowering in its first year, betraying the "
    "bolting tendency in beet and similar crops",
    "revalidation": "extending an expired certificate after a fresh germination "
    "test on a newly drawn sample",
    "plant breeders' rights": "the breeder's legal right to authorise multiplication and sale "
    "of a protected variety",
    "seed health test": "laboratory examination for named seed-borne pathogens by "
    "blotter, agar, grow-out, or molecular method",
    "inspector accreditation": "formal recognition that an inspector meets competency criteria "
    "to gather evidence that carries decisions",
    "sampling intensity": "primary samples required per bag or per tonne, scaling "
    "representativeness with lot size",
    "public register": "the buyer-checkable list of certified lots, varieties, "
    "classes, and certificate status",
    "sanction ladder": "the scheme's graduated penalties for label misuse, false "
    "declaration, and unauthorised multiplication",
    "parent seed reconciliation": "checking parent seed held or bought against area sown and "
    "rate, so the crop's origin adds up",
    "residual herbicide": "herbicide persisting from previous cropping that can damage "
    "the seed crop or mimic off-types",
    "coexistence buffer": "separation required between a seed crop and a neighbouring "
    "genetically modified crop of the same species",
    "rotation interval": "years since the same species last occupied the field, "
    "governing volunteer risk",
    "nick": "the synchrony between male pollen shed and female receptivity "
    "in hybrid seed production",
    "pollinator placement": "hive numbers, siting, and timing where insect "
    "pollination sets the seed crop",
    "herbicide drift": "off-target spray movement damaging a seed crop in patterns "
    "that mimic disease or off-types",
    "proficiency ring test": "blind comparison of one sample across laboratories, exposing a "
    "drifting bench",
    "riffle divider": "the slotted divider that halves a sample representatively; "
    "biased or dirty, it biases every result",
    "germinator log": "the temperature and moisture record through a germination "
    "test, proving prescribed conditions held",
    "security printing": "label features such as holograms and controlled stock that "
    "make counterfeiting detectable",
    "label transfer": "moving unused labels to another lot, grower, or season, "
    "prohibited because labels belong to one decision",
    "precedent register": "appeal resolutions kept by ground and citable later, so like "
    "cases are decided alike",
}

QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why three classes and not one pass mark?",
        "Because seed multiplies in generations. Pre-basic and basic "
        "seed exist to produce the next generation true to variety, so "
        "their standards are stricter; certified seed is sown for a "
        "crop. One pass mark would either strangle multiplication or "
        "licence impurity.",
    ),
    (
        "Can certified seed produce basic seed next season?",
        "No. The parent class gates the requested class: basic grows "
        "from pre-basic or basic parents only. No decision promotes "
        "seed a generation, whatever its test figures.",
    ),
    (
        "My isolation is 40 metres and certified needs 50. Options?",
        "Border discard nearest the contaminating source, a different "
        "field, or rejection of that crop for certification. The "
        "inspection records the measured distance honestly; the decider "
        "weighs remedies stated in notes.",
    ),
    (
        "Off-types were exactly at the maximum. Pass or fail?",
        "Pass. Endpoints meet the standard for every figure -- "
        "isolation at the minimum, germination at the floor, off-types "
        "at the maximum.",
    ),
    (
        "Why count off-types per 10,000 plants?",
        "So the standard scales with the examination. Five off-types in "
        "500 plants and five in 50,000 are different crops; the rate "
        "says so, the raw count hides it.",
    ),
    (
        "The inspector also verified the inspection. Allowed?",
        "No. Verification is a second person, never the recorder, for "
        "inspections and lab tests alike. Unverified evidence carries "
        "no decision.",
    ),
    (
        "Germination is 84 and basic needs 85, but certified needs 80. What happens?",
        "If every other figure passes certified and the requested basic "
        "standard honestly fails, the decision downgrades to certified "
        "with blue labels. Downgrade is honest, not kind.",
    ),
    (
        "Everything passes basic but I applied for certified. Upgrade?",
        "The decision certifies the class requested. Awarding above the "
        "request is promotion by paperwork; apply for basic next "
        "generation from this seed if its parentage allows.",
    ),
    (
        "Why can't labels exceed the declared quantity?",
        "A label without seed behind it is the fraud certification "
        "exists to prevent. Issued minus voided labels times package "
        "size is capped at declared kilograms.",
    ),
    (
        "Labels spoiled in printing. Delete the batch?",
        "Void the spoiled count with the reason. Counts tell the story "
        "-- issued, voided, used, remaining -- and deleted serials "
        "break traceability.",
    ),
    (
        "Can I void labels already used on sold seed?",
        "No. Seed sold under a label stays sold; voiding reaches only "
        "remaining labels, and the operation refuses past them.",
    ),
    (
        "The certificate expired but seed remains. Issue more labels?",
        "No. Labels refuse after expiry. The lot needs a fresh "
        "application and decision, with fresh evidence, to certify "
        "again.",
    ),
    (
        "How long do I have to appeal?",
        "Thirty days from the decision date. After the window the "
        "decision is final and lodging refuses; seed moves on a season, "
        "not a grievance.",
    ),
    (
        "What happens to labels during an appeal?",
        "New issue freezes; labels already used stay used. The freeze "
        "is why overdue appeals queue with their age stated.",
    ),
    (
        "Who reviews my appeal?",
        "A fresh person -- neither the decider nor the checker. "
        "Reviewing your own decision is the failure appeals exist to "
        "catch.",
    ),
    (
        "The appeal was overturned. Is the old decision edited?",
        "Never. It is superseded, its remaining labels voided by count, "
        "and the application returns to in progress for a fresh "
        "decision on the same evidence.",
    ),
    (
        "Can I withdraw an application after a failing inspection?",
        "You can withdraw with a reason, but the verified failing "
        "evidence stands on the file and the withdrawal will be read "
        "beside it. Withdrawal ends the claim, not the record.",
    ),
    (
        "Why does rejection need evidence?",
        "An unevidenced rejection is an opinion. At least one verified "
        "inspection or lab test must stand, with a rationale the "
        "applicant can appeal.",
    ),
    (
        "Purity, other seed, and inert sum to 103 percent. Problem?",
        "Yes: the analysis does not close and recording refuses. "
        "Recheck the separation and weighing; percentages of one sample "
        "cannot exceed the sample.",
    ),
    (
        "Moisture is well below the ceiling. Extra credit?",
        "No. Moisture is a ceiling for safe storage, not a target; "
        "passing dry is passing, and over-drying has its own costs the "
        "register does not grade.",
    ),
    (
        "Germination low but tetrazolium says viable. Certify?",
        "The certified figure is the germination test the standard "
        "names. Tetrazolium belongs in notes as supporting evidence, "
        "especially where dormancy is suspected and a retest after "
        "dormancy breaks is the remedy.",
    ),
    (
        "Why snapshot the standard onto each test?",
        "Standards get revised. The snapshot freezes the bar the "
        "evidence actually faced, so a 2022 failure does not silently "
        "become a pass under 2028 figures.",
    ),
    (
        "The scheme standard changed mid-season. Which bar applies?",
        "Standards change only in draft; an active scheme's revision is "
        "a new scheme. Live applications keep the bar they were "
        "submitted under.",
    ),
    (
        "Two applications on one lot, different classes?",
        "One open application per lot. A second live claim refuses "
        "until the first is decided, withdrawn, or expired.",
    ),
    (
        "The crop is not harvested yet. Can I apply?",
        "Yes: name crop, variety, field, and parentage, and leave the "
        "lot empty until harvest gives it one. Field inspection needs "
        "the growing crop anyway.",
    ),
    (
        "What makes a decision overdue?",
        "Still open past its due date -- submission plus 30 days -- "
        "judged by date on the dashboard, longest overdue first.",
    ),
    (
        "Why is my application quality grade low with passing evidence?",
        "Stale evidence, an overdue decision, unverified records, "
        "missing field location or declared quantity all deduct. The "
        "findings name each deduction and its points.",
    ),
    (
        "Fees look estimated in the summary. Are they invoices?",
        "Application and label fees are as charged; inspection and "
        "laboratory figures are scheme rate times verified evidence, "
        "stated as estimates. Quote them as such.",
    ),
    (
        "A neighbour planted a contaminating crop after my application. Now what?",
        "Tell the inspector before flowering. Isolation is measured as "
        "found, and remedies -- border discard, downgrade, withdrawal "
        "-- are argued from the recorded distance, not from intentions.",
    ),
    (
        "Weeds failed in the field but weed seed passed in the lab. Contradiction?",
        "No: field burden per square metre and cleaned-lot "
        "contamination per kilogram are different findings. Cleaning "
        "removed the seed; the field standard still failed.",
    ),
    (
        "Disease showed in the field but the lab test passed. Which counts?",
        "Both. Field disease percentage and laboratory "
        "purity/germination answer different questions, and the "
        "decision weighs the whole verified evidence.",
    ),
    (
        "Can the decider check their own decision if staff are short?",
        "No; the schema refuses the same name as decider and checker. "
        "Short staffing is a scheduling problem, not a reason to halve "
        "the control.",
    ),
    (
        "Labels remain but the lot sold out. Void them?",
        "Yes, void the remaining count with that reason promptly. "
        "Unvoided surplus labels are tomorrow's mislabelled lot.",
    ),
    (
        "What proves a downgrade was honest?",
        "The blockers logic: evidence re-judged from raw figures fails "
        "the requested class and passes the awarded one. If it passed "
        "the requested class, downgrade refuses and certify is "
        "required.",
    ),
    (
        "When is certification 'current'?",
        "When no decision or appeal is overdue, no evidence unverified "
        "or failed, and no certificate expired standing -- the "
        "dashboard's healthy state, stated as attention lines when it "
        "is not.",
    ),
    (
        "Why keep superseded evidence at all?",
        "Because corrections must be auditable. A superseded inspection "
        "with its reason and a verified rerun tell a truer story than "
        "one edited row.",
    ),
    (
        "Is variety registration the same as certification?",
        "No. Registration, through DUS testing, establishes that the "
        "variety exists and is stable. Certification attests that this "
        "lot was multiplied true to that variety under inspection. A "
        "registered variety can still produce an uncertifiable lot.",
    ),
    (
        "Can flowering time replace isolation distance?",
        "Only where the scheme allows time isolation and the flowering "
        "gap is documented, not remembered. Weather compresses "
        "flowering dates, so the claimed gap needs margin and records "
        "from both crops.",
    ),
    (
        "Why were male rows ordered destroyed after pollination?",
        "So male-parent seed cannot be bulked into the hybrid lot at "
        "harvest. Once pollination ends the male rows have done their "
        "work and become a contamination risk standing in the field.",
    ),
    (
        "Replicates read 92, 90, 91, and 78. Average them?",
        "No. A spread beyond the tolerance table means the test "
        "conditions or the sample were not uniform, and the method "
        "requires a retest. Averaging hides the replicate that was "
        "trying to say something.",
    ),
    (
        "Hard seed is 12 percent in my clover. Is it dead?",
        "No. Hard seed is viable but impermeable, and much of it "
        "germinates in the field over time. It is reported separately "
        "from germination so the buyer sees both figures and sows "
        "accordingly.",
    ),
    (
        "The lot is bigger than the maximum lot size. Sample harder?",
        "Split it. Sampling intensity cannot stretch one sample over "
        "unlimited tonnage; each resulting lot is sampled, tested, and "
        "labelled on its own evidence.",
    ),
    (
        "Can I re-bag certified seed into smaller packs?",
        "Yes, as a labelling event: old labels are voided by count, new "
        "labels issue against the same certificate within the quantity "
        "cap, and packages are resealed so the new label's claim is "
        "protected.",
    ),
    (
        "Does the seed certificate cover export?",
        "Not by itself. Export usually needs an equivalence or OECD "
        "certificate for the seed and a phytosanitary certificate for "
        "plant health. The domestic label answers neither foreign "
        "authority.",
    ),
    (
        "A post-control grow-out failed. The seed is sold. Now what?",
        "Investigation of the parent multiplication, possible "
        "withdrawal of certification for remaining stock, and "
        "notification of buyers. The grow-out exists precisely to catch "
        "what field and laboratory missed.",
    ),
    (
        "Who chooses the referee laboratory on appeal?",
        "Neither party alone. The scheme names the route, the retained "
        "sample travels under seal, and the chain of custody is filed "
        "with the result so the retest settles the dispute instead of "
        "starting another.",
    ),
    (
        "Can an appeal turn a rejection into a downgrade?",
        "Yes, where the evidence supports a lower class. Partial "
        "success is a real outcome, and the resolution should state why "
        "that class passes and the requested class still does not.",
    ),
    (
        "Seed was sold while the appeal was pending. Is that allowed?",
        "Only if interim relief was granted and recorded. Label issue "
        "normally freezes during an appeal, because an overturned "
        "decision cannot unplant a buyer's field.",
    ),
    (
        "Parent seed invoices cover only half the area sown. Does it matter?",
        "Yes. Parent seed reconciliation is a pedigree check: seed that "
        "was never bought or held cannot have sown the crop, and the "
        "unexplained half has unknown identity.",
    ),
    (
        "A genetically modified crop of the same species neighbours the " "field. Now what?",
        "The coexistence buffer in the scheme governs, beyond ordinary "
        "isolation. Declare it at application, measure to that crop, "
        "and expect adventitious-presence testing where required.",
    ),
    (
        "Our laboratory scored poorly in a ring test. Are past results void?",
        "Not automatically, but they are questioned. Investigate the "
        "bias, retest retained samples from the affected period, and "
        "suspend decision-carrying work until proficiency is restored.",
    ),
    (
        "The code on a bag does not match the public register. Which is right?",
        "Treat the bag as unverified until reconciled. The register is "
        "the authority's record; a mismatched label may be a printing "
        "error, a transfer, or a counterfeit, and each has a different "
        "remedy.",
    ),
    (
        "Who pays for the referee test if my appeal fails?",
        "Whoever the scheme's cost rule states, declared before the "
        "test is ordered. Costs follow the published rule for each "
        "outcome, so neither side is surprised into silence.",
    ),
    (
        "Germination and purity pass, but seed health finds the named " "pathogen. Certify?",
        "No, where the scheme sets a health standard. Health is a "
        "separate gate: a lively, pure lot carrying the pathogen is "
        "exactly the lot certification must stop.",
    ),
)

__all__ = ["GLOSSARY", "QUESTIONS"]
