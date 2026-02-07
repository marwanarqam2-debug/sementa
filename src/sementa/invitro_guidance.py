"""In-vitro guidance: checklists, glossary, and questions.

Bench discipline served as data: the sequence from initiation to
established plants, the words on vessel labels, and the questions
new technicians ask. Wording follows the operations guide so
training and tooling speak one vocabulary, and phases follow the
material rather than the org chart.
"""

from sementa import guidance
from sementa.invitro_glossary import _GLOSSARY

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "initiation": (
        "Confirm the accession is active and the tissue source is recorded.",
        "Surface-sterilise explants by the protocol for the species.",
        "Label every vessel with line code and initiation date.",
        "Record medium batch in the line notes for contamination tracing.",
        "Incubate and inspect daily for the first week.",
        "Discard contaminated initiations promptly; do not nurse them.",
        "Refuse tissue from a deaccessioned accession, however healthy "
        "the mother plant looks; culture cannot resurrect an identity "
        "the collection has formally retired.",
        "Record whether explants came from one plant or several, "
        "because a single-plant line represents that genotype while a "
        "bulk initiation represents the accession more broadly.",
        "Set the subculture interval at initiation from species "
        "evidence, between 1 and 365 days, rather than accepting the "
        "28-day default for material known to grow slower or faster.",
    ),
    "subculture": (
        "Work the overdue list oldest first.",
        "Count vessels before opening any of them.",
        "Transfer healthy shoots; record contaminated vessels separately.",
        "Count vessels after and reconcile against the before count.",
        "Note medium changes rather than silently switching recipe.",
        "Clean the hood between lines, not only between sessions.",
        "Check the event date against initiation and the previous "
        "transfer before recording; a backdated transfer rewrites the "
        "overdue history the rota is judged by.",
        "Never record more contaminated vessels than the line held "
        "before transfer; an impossible count means the before-count or "
        "the line identity is wrong.",
        "If no healthy vessels remain, record zero after only when "
        "every vessel contaminated; otherwise discard the line with a "
        "reason instead of disguising a decision as loss.",
    ),
    "rooting": (
        "Move only vigorous shoots to rooting medium.",
        "Record the rooting medium and hormone regime in notes.",
        "Check roots before acclimatisation, not after potting.",
        "Return failed rooting lines to multiplication with a reason.",
        "Do not pot unrooted shoots to meet a planting date.",
        "Move a line to rooting only from multiplying status, and plan "
        "the return path in advance: failed rooting goes back to "
        "multiplication with the reason stated, not into limbo.",
        "Grade shoots by stem thickness and leaf expansion before "
        "rooting, since thin etiolated shoots consume rooting medium "
        "and glasshouse space they rarely repay.",
        "Stagger rooting batches to the acclimatisation bench, because "
        "rooted plantlets held too long in vessels exhaust medium and "
        "lose the root quality rooting was for.",
    ),
    "acclimatisation": (
        "Wash agar from roots before potting; it feeds mould in soil.",
        "Harden plantlets under humidity that steps down over days.",
        "Record greenhouse location for every batch.",
        "Count survivors at completion, not at potting.",
        "Fail a batch honestly when nothing survives.",
        "Established means surviving outside sterile conditions.",
        "Start batches only from rooting or already acclimatising "
        "lines; plantlets taken straight from multiplication have no "
        "roots to survive the humidity step-down.",
        "Cap survivors at the number moved when completing a batch, and "
        "investigate any count above it as a labelling mix-up between "
        "batches sharing a bench.",
        "Treat a batch with zero survivors as failed with a stated "
        "reason, never as completed; the line stays acclimatising so a "
        "second batch can still establish it.",
    ),
    "contamination_response": (
        "Isolate contaminated vessels from the clean shelf immediately.",
        "Record the organism appearance in the subculture notes.",
        "Check whether other lines on the same medium batch are affected.",
        "Review sterilisation timing before blaming the accession.",
        "Rescue valuable lines from clean tissue, as a new line.",
        "Autoclave contaminated vessels before disposal.",
        "When every vessel of a line contaminates, close the line as "
        "contaminated with that reason; keeping it nominally alive "
        "inflates living coverage with material that no longer exists.",
        "Map contaminated vessels against operator, medium batch, and "
        "explant type together before acting, because each pattern "
        "indicts a different part of the system.",
        "Quarantine sister vessels from the same transfer session for "
        "one inspection cycle, since latent contamination often "
        "declares itself a week after the first vessel.",
    ),
    "media_preparation": (
        "Weigh components for the batch size actually needed this week.",
        "Check pH before autoclaving; record it on the batch label.",
        "Pour plates and vessels in the hood, not on the open bench.",
        "Label every vessel with medium, batch, and pour date.",
        "Hold one blank vessel per batch as a sterility control.",
        "Discard medium stored past its stated shelf life.",
        "Record hormone additions separately from the basal recipe.",
        "Match the recorded medium to the controlled vocabulary -- ms, "
        "half_ms, woody_plant, b5, n6, or custom -- and put any "
        "deviation from the named recipe in notes, not in a new "
        "informal name.",
        "Filter-sterilise heat-labile hormones and antibiotics after "
        "autoclaving the basal medium, adding them in the hood at a "
        "temperature that will not degrade them.",
        "Record the water source and any change of supplier for a "
        "batch; unexplained growth shifts after a water change are "
        "chemistry, not accession behaviour.",
    ),
    "vessel_inspection": (
        "Inspect against light for turbidity, slime, or fungal threads.",
        "Check shoot colour: pale or glassy shoots need attention.",
        "Confirm vessel labels match the line record before transfer.",
        "Separate suspect vessels from the clean shelf immediately.",
        "Photograph unusual growth for the protocol file.",
        "Never open a contaminated vessel in the clean hood.",
        "Inspect slow-growth and cold-room shelves on the same round as "
        "active shelves, because a contaminated vessel in storage seeds "
        "the room it shares with insured lines.",
        "Compare shoot number per vessel against the last transfer "
        "record, not against memory, so a quietly declining "
        "multiplication rate is caught while medium changes can still "
        "help.",
        "Check lids and seals for cracks and condensation pooling; a "
        "failed seal explains both drying medium and contamination that "
        "sterile technique gets blamed for.",
    ),
    "distribution_from_culture": (
        "Confirm identity against the accession record before dispatch.",
        "Ship plantlets in vessels, not bare-rooted, unless agreed.",
        "Include the medium recipe so the receiver can maintain them.",
        "Record the material transfer terms with the dispatch.",
        "Keep a duplicate line at home until arrival is confirmed.",
        "Tell the receiver the subculture interval the line expects.",
        "Cite the line code as provenance on every dispatch so the "
        "receiver, and any later fingerprint, can trace plantlets back "
        "to one explant source.",
        "Do not distribute callus-derived material as a conservation "
        "copy; somaclonal variation means it is research material and "
        "must be labelled as such to the receiver.",
        "Agree who bears the loss if vessels arrive contaminated, and "
        "what evidence -- photographs on arrival, before opening -- "
        "settles the claim without argument.",
    ),
    "record_keeping": (
        "Enter transfers the same day; memory invents vessel counts.",
        "Record contamination where seen, never at month end.",
        "Name the operator on every line and transfer.",
        "Keep loss reasons specific enough to learn from.",
        "Review overdue and coverage reports weekly with the team.",
        "Archive protocol changes with dates and reasons.",
        "Keep event dates in true sequence: initiation, each "
        "subculture, acclimatisation start, completion. A record that "
        "allows time travel cannot prove an interval was kept.",
        "Write loss reasons that distinguish contaminated from "
        "discarded; the two statuses carry different lessons and "
        "different quality deductions.",
        "Name the operator on subculture events as well as lines, "
        "because contamination concentrated in one pair of hands is a "
        "training finding, not a species finding.",
    ),
    "virus_cleaning": (
        "Start from meristems small enough to exclude virus.",
        "Apply thermotherapy before excision where protocol allows.",
        "Index regenerated lines before multiplying them widely.",
        "Keep cleaned lines physically separate from untested stock.",
        "Record every indexing test and date on the line.",
        "Distribute only lines with current negative indexing.",
        "Sequence therapy before indexing, not after: thermotherapy or "
        "meristem excision first, then test regenerated shoots, since "
        "indexing infected stock only confirms what was known.",
        "Keep a pre-therapy backup of the infected line until cleaned "
        "material indexes negative twice; therapy that kills the line "
        "must not kill the accession with it.",
        "Record which virus panel each indexing covered, because "
        "negative for one virus is not a general clean-stock claim a "
        "receiver can rely on.",
    ),
    "cryo_preparation": (
        "Select vigorous shoot tips from multiplying lines.",
        "Preculture on osmotic medium by the species protocol.",
        "Encapsulate or vitrify exactly as the validated method states.",
        "Label cryovials with line code and freezing date.",
        "Thaw a test vial before committing the whole line.",
        "Record recovery rate; it is the protocol's report card.",
        "Prove recovery on a test thaw before banking the whole line, "
        "and record the recovery percentage beside the freezing date so "
        "future thaws are planned on evidence.",
        "Split cryovials across two tanks or sites where possible; a "
        "single freezer failure should not be able to end a line that "
        "survived every biological risk.",
        "Refresh the living line after banking rather than discarding "
        "it immediately, until recovered plantlets have multiplied and "
        "shown they are true to type.",
    ),
    "field_transfer": (
        "Harden plantlets fully before field planting dates.",
        "Plant with line codes on durable labels in the plot.",
        "Record plot position so identity survives staff changes.",
        "Water establishment plantings through the first dry spell.",
        "Score survival in the field, not only in the glasshouse.",
        "Feed field performance back into protocol choices.",
        "Hand established plants to the field genebank with the line "
        "code and acclimatisation batch cited, so field identity never "
        "rests on a handwritten plot label alone.",
        "Plant a reserve group under protection alongside the field "
        "group in the first season, so one storm, pest outbreak, or "
        "irrigation failure cannot erase the transfer.",
        "Score field survival at a fixed date after planting and "
        "compare it with glasshouse survival; the gap between the two "
        "is where hardening protocols succeed or fail.",
    ),
    "protocol_trial": (
        "Change one variable per trial: medium, hormone, or explant.",
        "Replicate vessels enough that one contamination is not a result.",
        "Use a known responsive line as the trial control.",
        "Record outcomes by vessel, not by impression.",
        "Adopt changes into the checklist only after a full cycle.",
        "Archive failed trials; they stop repeated experiments.",
        "Define the success measure before the trial starts -- "
        "multiplication rate, rooting percentage, or survival -- so a "
        "disappointing result cannot be re-scored as a different "
        "victory.",
        "Run trials on surplus or duplicate material first; an "
        "accession with one living line is insurance, not experimental "
        "stock, however interesting the question.",
        "Carry a promising trial through acclimatisation before "
        "adopting it, because a medium that multiplies shoots "
        "beautifully can still produce plantlets that die in soil.",
    ),
    "inventory_audit": (
        "Count vessels shelf by shelf against the register.",
        "Reconcile label codes with line records before moving anything.",
        "Flag lines with no vessels and no loss record immediately.",
        "Check slow-growth shelves monthly even without transfers.",
        "Report audit discrepancies as record corrections, not edits.",
        "Sign the audit with date and auditor name.",
        "Reconcile vessel counts against the last subculture "
        "after-count for each line, and treat any drift as unrecorded "
        "transfer, loss, or contamination until explained.",
        "Flag lines alive 180 days or more without establishing as "
        "ageing, and force a decision -- protocol change, distribution, "
        "or honest discard -- at the audit.",
        "Check that established lines still counted as coverage have "
        "living plants somewhere, not merely a historical survival "
        "count from a batch long since lost.",
    ),
    "training": (
        "New technicians shadow a full transfer round first.",
        "Practice sterile technique on surplus material, not accessions.",
        "Review contamination records together weekly.",
        "Pair operators for valuable or difficult lines.",
        "Assess technique by outcomes over a season, not one day.",
        "Update checklists when training reveals a better sequence.",
        "Sign technicians off per task -- initiation, subculture, "
        "meristem excision, acclimatisation -- because competence at "
        "transfers does not imply competence at dissection.",
        "Teach the refusal rules as part of technique: no subculture "
        "for acclimatising lines, no completion for zero-survivor "
        "batches, no initiation from deaccessioned accessions.",
        "Review each trainee's contamination rate by explant and medium "
        "before judging it, so difficult material is not mistaken for "
        "poor hands.",
    ),
    "mother_plant_care": (
        "Keep mother plants labelled, fed, and pest-free.",
        "Prune to force vigorous shoots before initiation rounds.",
        "Test mother plants for virus before taking meristems.",
        "Record which mother plant each line came from.",
        "Replace ageing mother blocks before vigour collapses.",
        "Never strip a mother plant bare for one initiation.",
        "Keep mother plants under the same identity discipline as "
        "lines, with accession number and plant position recorded, "
        "since every explant inherits the mother's label errors.",
        "Schedule initiation rounds after a flush of new growth rather "
        "than stripping dormant or stressed plants, whose explants "
        "establish slowly and contaminate readily.",
        "Isolate newly arrived mother material through one quarantine "
        "growth cycle before taking explants, so imported pests and "
        "pathogens never reach the hood.",
    ),
    "dispatch": (
        "Pack vessels upright with cushioning against shock.",
        "Include medium recipe and subculture interval in the parcel.",
        "Dispatch early in the week, avoiding weekend warehouses.",
        "Confirm receipt and vessel condition with the receiver.",
        "Keep the duplicate line until confirmation arrives.",
        "Record dispatch under the material transfer terms.",
        "Check the receiving site can actually hold sterile culture "
        "before shipping vessels; plantlets sent where no hood exists "
        "are a delayed loss, not a distribution.",
        "Pack for the longest plausible transit, not the promised one, "
        "with temperature buffering matched to season and a heat or "
        "cold pack chosen for the route.",
        "Send the subculture due date with the parcel, calculated from "
        "the last transfer plus the interval, so the receiver's first "
        "transfer is scheduled on arrival.",
    ),
    "season_planning": (
        "Plan initiations against field material availability.",
        "Order medium components before the transfer peak.",
        "Schedule acclimatisation to greenhouse space, not hope.",
        "Review coverage gaps when setting initiation priorities.",
        "Budget technician hours from vessel forecasts.",
        "Close the season with an audit and protocol review.",
        "Forecast vessel numbers from recent multiplication rates over "
        "the next three rounds, and order medium and vessels against "
        "that forecast rather than last season's usage.",
        "Plan bench capacity around the critical threshold: lines more "
        "than 14 days past due need transfer before new initiations "
        "consume the same hands.",
        "Sequence initiations of uncovered recalcitrant accessions "
        "ahead of multiplying already-insured lines when glasshouse and "
        "hood time compete.",
    ),
    "troubleshooting": (
        "Browning explants need antioxidants or faster transfer.",
        "No growth after initiation suggests dormancy or wrong medium.",
        "Excess callus points at hormone balance, not the accession.",
        "Repeated contamination from one operator needs technique review.",
        "Vitrified shoots need ventilation or lower cytokinin.",
        "Weak rooting often follows too many multiplication cycles.",
        "Separate medium effects from accession effects by checking "
        "whether other lines on the same batch show the same symptom "
        "before changing a species protocol.",
        "Treat a multiplication rate below one as a shrinking line, not "
        "a slow one: healthy vessels after transfer fewer than before "
        "means the line is being lost by instalments.",
        "When browning follows excision within hours, shorten the time "
        "between cutting and medium and review antioxidant use before "
        "blaming the mother plant's health.",
    ),
    "waste_disposal": (
        "Autoclave contaminated vessels before they leave the lab.",
        "Separate chemical waste from biological waste streams.",
        "Record discarded lines before disposing of their vessels.",
        "Never compost material from quarantine cultures.",
        "Clean spills of medium promptly; sugar feeds mould.",
        "Audit waste logs against discarded line records.",
        "Bag contaminated vessels at the shelf where they were found, "
        "sealed, so spores are not carried through clean areas on the "
        "way to the autoclave.",
        "Dispose of hormone and antibiotic stock past its expiry "
        "through chemical waste, never by pouring it into medium to use "
        "it up on living lines.",
        "Reconcile discarded vessel counts with line loss records "
        "monthly; vessels leaving without a record are how identity "
        "leaks out of a collection.",
    ),
    "equipment_care": (
        "Certify hoods on schedule and log the certificates.",
        "Calibrate balances used for medium components.",
        "Check autoclave performance with biological indicators.",
        "Replace scalpel blades before they tear tissue.",
        "Service growth-room lights before output fades unevenly.",
        "Keep spare vessels so shortages never force reuse.",
        "Log growth-room temperature and light failures against the "
        "lines on affected shelves, so a later vigour collapse can be "
        "traced to the excursion that caused it.",
        "Calibrate pipettes used for hormone stock additions, where a "
        "small volumetric error is a large biological one across every "
        "vessel in the batch.",
        "Keep a dated spare-parts list for hood fans, autoclave "
        "gaskets, and light tubes, ordered before failure rather than "
        "after a shelf goes dark.",
    ),
    "slow_growth": (
        "Stretch the subculture interval on the line record itself.",
        "Reduce temperature or light by protocol, not by neglect.",
        "Inspect monthly even when transfers are quarterly.",
        "Return lines to normal intervals before distribution.",
        "Note growth retardants so recovery time is planned.",
        "Record the stretched interval on the line itself, up to the "
        "365-day ceiling, so stored lines read as managed rather than "
        "permanently overdue.",
        "Bring slow-growth lines back through one normal multiplication "
        "cycle before rooting or dispatch, because cold, dim storage "
        "produces shoots unready for either.",
        "Set a maximum storage duration per species and review lines "
        "approaching it, since indefinite slow growth quietly becomes a "
        "generation-limit problem.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why keep living lines when seed storage is cheaper?",
        "Recalcitrant seed dies when dried, so for those accessions a "
        "living line is the storage, not an alternative to it.",
    ),
    (
        "How overdue is too overdue for subculture?",
        "Past the interval plus the grace days the line is critical; "
        "vigour loss compounds and contamination risk rises.",
    ),
    (
        "A line contaminated completely. Can it be rescued?",
        "The line is lost; rescue means a new line from clean tissue of "
        "the same accession, with its own history.",
    ),
    (
        "Why count contaminated vessels instead of discarding quietly?",
        "Contamination by medium and explant is protocol evidence; "
        "quiet disposal destroys the pattern that would fix it.",
    ),
    (
        "When is a line established?",
        "When plantlets survive acclimatisation in soil, counted at "
        "batch completion, not when they look green in the vessel.",
    ),
    (
        "Does slow growth harm the accession?",
        "Managed slow growth is storage; unmanaged delay is neglect. "
        "The interval on the record distinguishes the two.",
    ),
    (
        "How long can a line stay in culture?",
        "Years, with disciplined subculture, but somaclonal variation "
        "risk grows; refresh from field material when possible.",
    ),
    (
        "What medium should a new species start on?",
        "The basal medium that worked for its relatives, piloted on a "
        "few vessels before committing the accession's tissue.",
    ),
    (
        "Can cultured plantlets be distributed directly?",
        "Yes, in vessels with the recipe and transfer terms, keeping a "
        "duplicate line until arrival is confirmed.",
    ),
    (
        "Why do shoots turn glassy?",
        "Hyperhydricity from excess humidity or hormone imbalance; such "
        "shoots rarely establish and should not be potted.",
    ),
    (
        "How is virus freedom assured?",
        "Meristem culture plus indexing tests; the line record should "
        "say which tests were run and when.",
    ),
    (
        "How many vessels should a line hold?",
        "Enough that one contamination event cannot end the line, few "
        "enough that transfers stay inside the rota.",
    ),
    (
        "What does a falling multiplication rate mean?",
        "Ageing tissue, exhausted medium, or wrong hormones; review "
        "before the line stalls completely.",
    ),
    (
        "Should established plants be fingerprinted?",
        "Where identity matters, yes: culture is exactly where labels "
        "can drift between vessels.",
    ),
    (
        "How often should mother plants be replaced?",
        "When vigour or health declines; foundation stock is renewed on "
        "a schedule, not after it fails.",
    ),
    (
        "What generation limit should lines observe?",
        "Species-dependent, but a stated limit with refresh from field "
        "material protects genetic fidelity.",
    ),
    (
        "Can one vessel hold several accessions?",
        "Never. Mixed vessels destroy identity and spread contamination "
        "between the accessions that matter most.",
    ),
    (
        "Why does contamination cluster after holidays?",
        "Transfers slip, vessels age, and rushed catch-up work breaks "
        "sterile technique; the rota is the protocol.",
    ),
    (
        "What records prove a line is what its label says?",
        "Initiation source, transfer history, and a fingerprint where "
        "identity carries distribution consequences.",
    ),
    (
        "When should a protocol be retired?",
        "When a better one is validated on the same material, or when "
        "its failure pattern is understood and unfixable.",
    ),
    (
        "How are priorities set with limited bench space?",
        "Uncovered recalcitrant accessions first, then lines nearest "
        "establishment, then multiplication of insured material.",
    ),
    (
        "Which accessions should enter culture first?",
        "Uncovered recalcitrant accessions, oldest material first, "
        "because they have no vault insurance at all.",
    ),
    (
        "Can I subculture a line that is acclimatising?",
        "No. Subculture is only for initiated, multiplying, or rooting "
        "lines. Once plantlets are hardening in soil, the batch record "
        "carries them; a further sterile transfer would need a new line "
        "from clean tissue.",
    ),
    (
        "Vessels after is zero but only half contaminated. Record it?",
        "No, that record is refused. Zero after is accepted only when "
        "every vessel contaminated. If healthy vessels were thrown "
        "away, discard the line with a reason so the decision is "
        "visible.",
    ),
    (
        "A batch lost every plantlet. Complete it with zero survivors?",
        "No. Completion requires at least one survivor and establishes "
        "the line. A zero-survivor batch is failed with a reason, and "
        "the line stays acclimatising for another attempt.",
    ),
    (
        "How is multiplication rate calculated when vessels contaminated?",
        "Vessels after divided by healthy vessels before -- the before "
        "count minus contaminated vessels. Contamination is not allowed "
        "to flatter or depress the growth rate it did not cause.",
    ),
    (
        "When does overdue become critical, and what does it cost?",
        "Past the due date a line is overdue; more than 14 days past it "
        "is critical. Quality grading deducts 15 points for ordinary "
        "overdue and 30 for critical, before contamination deductions.",
    ),
    (
        "Can an acclimatising line be overdue for subculture?",
        "No. Days overdue are zero while acclimatising, because the "
        "material has left sterile transfer. Its risk is survival at "
        "batch completion, not a missed transfer interval.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
