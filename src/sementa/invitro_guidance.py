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
    ),
    "subculture": (
        "Work the overdue list oldest first.",
        "Count vessels before opening any of them.",
        "Transfer healthy shoots; record contaminated vessels separately.",
        "Count vessels after and reconcile against the before count.",
        "Note medium changes rather than silently switching recipe.",
        "Clean the hood between lines, not only between sessions.",
    ),
    "rooting": (
        "Move only vigorous shoots to rooting medium.",
        "Record the rooting medium and hormone regime in notes.",
        "Check roots before acclimatisation, not after potting.",
        "Return failed rooting lines to multiplication with a reason.",
        "Do not pot unrooted shoots to meet a planting date.",
    ),
    "acclimatisation": (
        "Wash agar from roots before potting; it feeds mould in soil.",
        "Harden plantlets under humidity that steps down over days.",
        "Record greenhouse location for every batch.",
        "Count survivors at completion, not at potting.",
        "Fail a batch honestly when nothing survives.",
        "Established means surviving outside sterile conditions.",
    ),
    "contamination_response": (
        "Isolate contaminated vessels from the clean shelf immediately.",
        "Record the organism appearance in the subculture notes.",
        "Check whether other lines on the same medium batch are affected.",
        "Review sterilisation timing before blaming the accession.",
        "Rescue valuable lines from clean tissue, as a new line.",
        "Autoclave contaminated vessels before disposal.",
    ),
    "media_preparation": (
        "Weigh components for the batch size actually needed this week.",
        "Check pH before autoclaving; record it on the batch label.",
        "Pour plates and vessels in the hood, not on the open bench.",
        "Label every vessel with medium, batch, and pour date.",
        "Hold one blank vessel per batch as a sterility control.",
        "Discard medium stored past its stated shelf life.",
        "Record hormone additions separately from the basal recipe.",
    ),
    "vessel_inspection": (
        "Inspect against light for turbidity, slime, or fungal threads.",
        "Check shoot colour: pale or glassy shoots need attention.",
        "Confirm vessel labels match the line record before transfer.",
        "Separate suspect vessels from the clean shelf immediately.",
        "Photograph unusual growth for the protocol file.",
        "Never open a contaminated vessel in the clean hood.",
    ),
    "distribution_from_culture": (
        "Confirm identity against the accession record before dispatch.",
        "Ship plantlets in vessels, not bare-rooted, unless agreed.",
        "Include the medium recipe so the receiver can maintain them.",
        "Record the material transfer terms with the dispatch.",
        "Keep a duplicate line at home until arrival is confirmed.",
        "Tell the receiver the subculture interval the line expects.",
    ),
    "record_keeping": (
        "Enter transfers the same day; memory invents vessel counts.",
        "Record contamination where seen, never at month end.",
        "Name the operator on every line and transfer.",
        "Keep loss reasons specific enough to learn from.",
        "Review overdue and coverage reports weekly with the team.",
        "Archive protocol changes with dates and reasons.",
    ),
    "virus_cleaning": (
        "Start from meristems small enough to exclude virus.",
        "Apply thermotherapy before excision where protocol allows.",
        "Index regenerated lines before multiplying them widely.",
        "Keep cleaned lines physically separate from untested stock.",
        "Record every indexing test and date on the line.",
        "Distribute only lines with current negative indexing.",
    ),
    "cryo_preparation": (
        "Select vigorous shoot tips from multiplying lines.",
        "Preculture on osmotic medium by the species protocol.",
        "Encapsulate or vitrify exactly as the validated method states.",
        "Label cryovials with line code and freezing date.",
        "Thaw a test vial before committing the whole line.",
        "Record recovery rate; it is the protocol's report card.",
    ),
    "field_transfer": (
        "Harden plantlets fully before field planting dates.",
        "Plant with line codes on durable labels in the plot.",
        "Record plot position so identity survives staff changes.",
        "Water establishment plantings through the first dry spell.",
        "Score survival in the field, not only in the glasshouse.",
        "Feed field performance back into protocol choices.",
    ),
    "protocol_trial": (
        "Change one variable per trial: medium, hormone, or explant.",
        "Replicate vessels enough that one contamination is not a result.",
        "Use a known responsive line as the trial control.",
        "Record outcomes by vessel, not by impression.",
        "Adopt changes into the checklist only after a full cycle.",
        "Archive failed trials; they stop repeated experiments.",
    ),
    "inventory_audit": (
        "Count vessels shelf by shelf against the register.",
        "Reconcile label codes with line records before moving anything.",
        "Flag lines with no vessels and no loss record immediately.",
        "Check slow-growth shelves monthly even without transfers.",
        "Report audit discrepancies as record corrections, not edits.",
        "Sign the audit with date and auditor name.",
    ),
    "training": (
        "New technicians shadow a full transfer round first.",
        "Practice sterile technique on surplus material, not accessions.",
        "Review contamination records together weekly.",
        "Pair operators for valuable or difficult lines.",
        "Assess technique by outcomes over a season, not one day.",
        "Update checklists when training reveals a better sequence.",
    ),
    "mother_plant_care": (
        "Keep mother plants labelled, fed, and pest-free.",
        "Prune to force vigorous shoots before initiation rounds.",
        "Test mother plants for virus before taking meristems.",
        "Record which mother plant each line came from.",
        "Replace ageing mother blocks before vigour collapses.",
        "Never strip a mother plant bare for one initiation.",
    ),
    "dispatch": (
        "Pack vessels upright with cushioning against shock.",
        "Include medium recipe and subculture interval in the parcel.",
        "Dispatch early in the week, avoiding weekend warehouses.",
        "Confirm receipt and vessel condition with the receiver.",
        "Keep the duplicate line until confirmation arrives.",
        "Record dispatch under the material transfer terms.",
    ),
    "season_planning": (
        "Plan initiations against field material availability.",
        "Order medium components before the transfer peak.",
        "Schedule acclimatisation to greenhouse space, not hope.",
        "Review coverage gaps when setting initiation priorities.",
        "Budget technician hours from vessel forecasts.",
        "Close the season with an audit and protocol review.",
    ),
    "troubleshooting": (
        "Browning explants need antioxidants or faster transfer.",
        "No growth after initiation suggests dormancy or wrong medium.",
        "Excess callus points at hormone balance, not the accession.",
        "Repeated contamination from one operator needs technique review.",
        "Vitrified shoots need ventilation or lower cytokinin.",
        "Weak rooting often follows too many multiplication cycles.",
    ),
    "waste_disposal": (
        "Autoclave contaminated vessels before they leave the lab.",
        "Separate chemical waste from biological waste streams.",
        "Record discarded lines before disposing of their vessels.",
        "Never compost material from quarantine cultures.",
        "Clean spills of medium promptly; sugar feeds mould.",
        "Audit waste logs against discarded line records.",
    ),
    "equipment_care": (
        "Certify hoods on schedule and log the certificates.",
        "Calibrate balances used for medium components.",
        "Check autoclave performance with biological indicators.",
        "Replace scalpel blades before they tear tissue.",
        "Service growth-room lights before output fades unevenly.",
        "Keep spare vessels so shortages never force reuse.",
    ),
    "slow_growth": (
        "Stretch the subculture interval on the line record itself.",
        "Reduce temperature or light by protocol, not by neglect.",
        "Inspect monthly even when transfers are quarterly.",
        "Return lines to normal intervals before distribution.",
        "Note growth retardants so recovery time is planned.",
    ),
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why keep living lines when seed storage is cheaper?",
        "Recalcitrant seed dies when dried, so for those accessions "
        "a living line is the storage, not an alternative to it.",
    ),
    (
        "How overdue is too overdue for subculture?",
        "Past the interval plus the grace days the line is critical; "
        "vigour loss compounds and contamination risk rises.",
    ),
    (
        "A line contaminated completely. Can it be rescued?",
        "The line is lost; rescue means a new line from clean tissue "
        "of the same accession, with its own history.",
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
        "Yes, in vessels with the recipe and transfer terms, keeping "
        "a duplicate line until arrival is confirmed.",
    ),
    (
        "Why do shoots turn glassy?",
        "Hyperhydricity from excess humidity or hormone imbalance; "
        "such shoots rarely establish and should not be potted.",
    ),
    (
        "How is virus freedom assured?",
        "Meristem culture plus indexing tests; the line record should "
        "say which tests were run and when.",
    ),
    (
        "How many vessels should a line hold?",
        "Enough that one contamination event cannot end the line, "
        "few enough that transfers stay inside the rota.",
    ),
    (
        "What does a falling multiplication rate mean?",
        "Ageing tissue, exhausted medium, or wrong hormones; review "
        "before the line stalls completely.",
    ),
    (
        "Should established plants be fingerprinted?",
        "Where identity matters, yes: culture is exactly where "
        "labels can drift between vessels.",
    ),
    (
        "How often should mother plants be replaced?",
        "When vigour or health declines; foundation stock is renewed "
        "on a schedule, not after it fails.",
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
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
