"""Chemical store guidance: how reagents are shelved, used, retired.

Six short checklists follow one bottle from delivery note to
hazardous-waste bin, written for the bench staff who actually
open the cabinets. They exist because chemical stores fail in
predictable places -- a flammable shelved wherever there was
space, an expiry date nobody read until the tetrazolium run
failed, a quarantined lot quietly drifting back into use. Each
phase names the small jobs that stop those failures cheaply.

The glossary fixes the words before argument starts: a product
is the substance, a batch is the bottle, quarantine is a hold
rather than a verdict, and expired means disposed of, never
"probably still fine". The questions are the ones new bench
staff ask first, answered the way the register enforces them.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "receiving": (
        "Check the delivery against the order: substance, grade, lot.",
        "Read the expiry date before signing; short-dated stock goes back.",
        "Confirm the product is registered and its cabinet has room.",
        "Record code, lot reference, quantity, received and expiry dates.",
        "Inspect seals and labels; damaged bottles go to quarantine.",
        "File the safety data sheet reference against the product.",
        "Shelve by hazard zone the same day, never on the bench overnight.",
        "Photograph damaged packaging before unpacking further.",
        "Check grade and concentration against the bench need.",
        "Reject unlabelled or relabelled bottles at the door.",
        "Verify cold-chain indicators on temperature-sensitive lots.",
        "Match lot reference to the delivery note exactly.",
        "Weigh or measure quantity where seals look disturbed.",
        "Register new substances before the first bottle shelves.",
        "Set reorder levels from actual bench consumption.",
        "Record supplier and order reference in notes.",
        "Quarantine suspect lots instead of shelving hopefully.",
        "Update the SDS file when formulation changes.",
        "Brief bench users when a substitute grade arrives.",
        "Clear receiving bench before the next delivery lands.",
        "Check transport pictograms match the SDS hazard class.",
        "Quarantine lots arriving warm, frozen, or with bulged caps.",
        "Verify the certificate of analysis names the delivered lot.",
        "Record the storage temperature range from the outer carton.",
        "Refuse peroxide formers lacking inhibitor or test evidence.",
    ),
    "storage": (
        "Flammables only in the flammables cabinet, acids only with acids.",
        "Keep oxidisers away from flammables and organic material.",
        "Cold-room and desiccator stock returns there after every use.",
        "Labels face out; expiry dates readable without handling bottles.",
        "Oldest usable lot to the front so rotation happens by reaching.",
        "Nothing decanted into unlabelled or food-grade containers, ever.",
        "Walk the cabinets monthly against the hazard-by-zone inventory.",
        "Separate acids from bases within the acids cabinet.",
        "Keep water-reactives away from sinks and sprinklers.",
        "Store gases upright and chained where cylinders live.",
        "Check desiccator seals and indicator colour weekly.",
        "Log cold-room temperatures with the chemical checks.",
        "Cap every bottle tightly; evaporation changes strength.",
        "Segregate waste containers from usable stock clearly.",
        "Keep spill kits stocked beside each cabinet.",
        "Review cabinet capacity before large deliveries.",
        "Remove withdrawn products from active shelves promptly.",
        "Label decanted working bottles with expiry copied over.",
        "Never store chemicals above eye level in glass.",
        "Audit zones against the inventory grid quarterly.",
        "Date peroxide formers on opening and mark the test date.",
        "Keep photosensitive reagents in amber bottles, out of light.",
        "Bond and earth drums before dispensing flammable solvents.",
        "Store pyrophorics under inert gas, away from water lines.",
        "Keep cabinet vents clear; boxes must not block airflow.",
    ),
    "opening_and_use": (
        "Open the oldest usable lot first; check expiry before the seal.",
        "Record the opened date the day the seal breaks, not later.",
        "Draw only from opened batches; unopened seals stay evidence.",
        "Record every draw so remaining quantity matches the bottle.",
        "Never return unused reagent to the bottle it came from.",
        "Wipe, reseal, and reshelve in the product's own zone.",
        "Flag the product when usable stock reaches its reorder level.",
        "Check the SDS before first use of a substance.",
        "Use the fume hood where the SDS demands it.",
        "Weigh hygroscopic reagents quickly and reseal fast.",
        "Record draws the same day, not from memory Friday.",
        "Use clean spatulas; contamination ruins whole bottles.",
        "Label working solutions with date and maker.",
        "Return cold stock before it warms and condenses.",
        "Stop and quarantine if appearance or smell changed.",
        "Plan draws to finish opened lots before expiry.",
        "Never top up an old bottle from a new lot.",
        "Clean spills by the SDS route, then record them.",
        "Check remaining quantity after every large draw.",
        "Hand over opened-lot state at shift changes.",
        "Test peroxide formers before distillation or evaporation.",
        "Let cold bottles equilibrate sealed before opening them.",
        "Check glove breakthrough time against the solvent in use.",
        "Set the fume-hood sash at its marked working height.",
        "Label aliquots with parent lot, date, and concentration.",
    ),
    "expiry_watch": (
        "Read the expiring-soon queue at every monthly stocktake.",
        "Plan bench work to use short-dated lots before they lapse.",
        "Reorder early enough that replacement lands before expiry.",
        "Expired bottles leave the usable shelf the day they lapse.",
        "Never open or draw from an expired batch, however full.",
        "Dispose of expired stock through the hazardous-waste route.",
        "Record disposal reasons; waste patterns fix ordering habits.",
        "Sort the expiring queue by days remaining weekly.",
        "Offer short-dated lots to other benches before lapse.",
        "Freeze ordering where cover already exceeds use.",
        "Check opened lots age faster than sealed ones.",
        "Re-test or retire opened reagents past stale days.",
        "Plan disposal collections before cabinets fill.",
        "Track waste value to challenge over-ordering.",
        "Confirm replacement lots before disposing old ones.",
        "Never extend expiry by relabelling a bottle.",
        "Read horizon quarters when setting annual budgets.",
        "Flag products whose only lot expires this quarter.",
        "Keep expired stock physically separate and labelled.",
        "Review expiry losses with whoever orders monthly.",
        "Flag peroxide formers by test date, not expiry alone.",
        "Review inhibitor depletion in stabilised solvents monthly.",
        "Schedule assays before reference standards lose certification.",
        "Escalate single-source reagents expiring with no successor.",
        "Inspect light-sensitive stock for fading before it lapses.",
    ),
    "quarantine_and_disposal": (
        "Quarantine damaged, recalled, or doubtful lots with a reason.",
        "Label held bottles so nobody draws from them by mistake.",
        "Review the quarantine queue until every hold is decided.",
        "Release only with a recorded clearance reason, back to stock.",
        "Re-open released lots deliberately; the first opened date stands.",
        "Dispose only of expired or quarantined batches, with reasons.",
        "Keep disposal quantities on record; waste is ordering evidence.",
        "Record who placed the hold and why.",
        "Notify bench users a lot is held the same day.",
        "Seek supplier guidance on recalled lots promptly.",
        "Test doubtful lots only under a written plan.",
        "Release holds only with evidence, not optimism.",
        "Dispose through licensed hazardous-waste collection.",
        "Keep waste transfer notes with disposal records.",
        "Never pour reagents to drain unless SDS allows.",
        "Separate incompatible wastes in labelled containers.",
        "Count disposed remainder as waste, not consumption.",
        "Review quarantine age at every stocktake.",
        "Clear withdrawn-product stock through disposal route.",
        "Close holds before annual audit, decided either way.",
        "Isolate bulged or hissing containers; do not open them.",
        "Get specialist advice before moving crystallised peroxides.",
        "Assign the waste code and hazard properties pre-collection.",
        "Label waste with contents, hazards, and accumulation date.",
        "File disposal certificates against batch traceability records.",
    ),
    "stocktaking": (
        "Count usable stock per product against its reorder level.",
        "Exclude quarantined lots from cover; they cannot feed the bench.",
        "Reconcile remaining quantities with what bottles actually hold.",
        "Check every cabinet against the hazard-by-zone grid.",
        "List withdrawn products still holding stock and clear them.",
        "Confirm each hazardous product carries an SDS reference.",
        "Order from the low-stock list, not from memory or habit.",
        "Count by cabinet, then reconcile by product.",
        "Weigh part-used bottles where quantity is doubtful.",
        "Check expiry dates while counting, not after.",
        "List lots with no draws since opening.",
        "Verify SDS references resolve to current sheets.",
        "Confirm reorder levels still match bench pace.",
        "Report cover multiples below one to management.",
        "Chase missing bottles before adjusting records.",
        "Record count date and counter for every cabinet.",
        "Compare consumption trend against ordering history.",
        "Flag hazard classes carrying expired weight.",
        "Plan next quarter orders from the horizon view.",
        "Sign off the stocktake with actions assigned.",
        "Reconcile controlled precursors against signed usage logs.",
        "Check peroxide test dates while counting each cabinet.",
        "Verify cabinet temperature alarms are tested and logged.",
        "Sample-check SDS revision dates against the supplier portal.",
        "Count retain samples separately from usable bench stock.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "chemical product": "the reagent substance itself: hazard, cabinet, unit, and "
    "reorder level, independent of any one bottle",
    "chemical batch": "one delivered lot of a product, with its own quantity, "
    "received date, and expiry clock",
    "CAS number": "the registry identifier for a substance, written as digits and "
    "hyphens; mixtures and media may have none",
    "hazard class": "the primary danger the safety data sheet leads with: "
    "flammable, corrosive, toxic, oxidising, and the rest",
    "storage zone": "the cabinet or room a product may live in; flammables and "
    "corrosives each have a mandated zone",
    "safety data sheet": "the supplier document for handling, storage, and spills; its "
    "reference is recorded per product",
    "lot reference": "the supplier's batch identifier on the label, kept so recalls "
    "can find every affected bottle",
    "reorder level": "usable quantity at or below which the product joins the "
    "low-stock list and somebody orders more",
    "usable stock": "in-stock plus opened batches; quarantined lots are present but "
    "never counted as cover",
    "opened date": "the day a batch's seal first broke; consumption is refused "
    "before it and expiry judged alongside it",
    "quarantine": "a reasoned hold on a suspect lot, out of use until released "
    "back to stock or sent for disposal",
    "expired": "past the expiry date and unusable for bench work, however much "
    "remains in the bottle",
    "depleted": "consumed to zero through recorded draws; the empty bottle's "
    "record closes itself",
    "withdrawn product": "a substance retired from bench use with a reason; its "
    "remaining stock awaits clearance, not use",
    "flammables cabinet": "Mandated home for flammable reagents.",
    "acids cabinet": "Mandated home for corrosive reagents.",
    "desiccator": "Dry cabinet for moisture-sensitive stock.",
    "cold room": "Refrigerated storage for temperature-sensitive lots.",
    "general store": "Shelf for unbound hazard classes.",
    "fume hood": "Ventilated workspace for volatile reagents.",
    "spill kit": "Absorbents and PPE beside each cabinet.",
    "hazardous waste": "Licensed route for expired or held stock.",
    "waste transfer note": "Paper trail for disposed chemicals.",
    "cover multiple": "Usable stock divided by reorder level.",
    "expiry horizon": "Usable lots grouped by expiry quarter.",
    "consumption trend": "Draws accumulated by receipt year.",
    "hazard risk": "Expired and held weight by hazard class.",
    "short-dated stock": "Lots expiring inside the warning window.",
    "opened stale days": "Age after which opened lots need review.",
    "expiry warning days": "Window when expiring-soon queueing starts.",
    "seal": "Evidence a bottle is untouched since delivery.",
    "grade": "Purity class the bench work requires.",
    "concentration": "Strength of a solution as supplied.",
    "working solution": "Diluted reagent made at the bench.",
    "decanted bottle": "Reagent moved to a smaller container.",
    "label": "Identity, hazard, lot, and expiry on a bottle.",
    "recall": "Supplier notice pulling a lot from use.",
    "blank failure": "Control result condemning a reagent lot.",
    "supplier lot": "Manufacturer batch behind our batch code.",
    "delivery note": "Paper matching lot and quantity received.",
    "cold chain": "Unbroken refrigeration from supplier to shelf.",
    "temperature indicator": "Card proving cold-chain conditions held.",
    "hygroscopic": "Absorbing moisture from air on opening.",
    "oxidiser": "Hazard feeding fire; kept from flammables.",
    "water-reactive": "Hazard reacting dangerously with water.",
    "toxic": "Hazard poisoning by exposure route.",
    "irritant": "Hazard inflaming skin, eyes, or airways.",
    "corrosive": "Hazard destroying tissue or materials.",
    "flammable": "Hazard igniting readily near ignition sources.",
    "environmental hazard": "Hazard harming drains and waterways.",
    "PPE": "Gloves, glasses, and coat for bench work.",
    "stocktake": "Count reconciling shelf against records.",
    "low stock": "Usable quantity at or below reorder level.",
    "reorder": "Ordering replacement before cover runs out.",
    "rotation": "Oldest usable lot used first, always.",
    "quarantine queue": "Held lots awaiting release or disposal.",
    "release": "Clearance returning a held lot to stock.",
    "disposal reason": "Why a batch was written off.",
    "withdrawal reason": "Why a product retired from bench use.",
    "remaining quantity": "What the bottle still holds after draws.",
    "received quantity": "What the delivery brought onto the shelf.",
    "consumed quantity": "Received minus remaining across draws.",
    "disposed quantity": "Remainder written off, never consumed.",
    "shelf life": "Days from receipt to expiry date.",
    "days to expiry": "Countdown until a lot lapses.",
    "zone inventory": "Hazard-by-cabinet grid of the whole store.",
    "product summary": "One substance with its batches and cover.",
    "dashboard": "Shelf health read in one view.",
    "briefing": "Narrative reading of chemical-store state.",
    "quality grade": "Deductions reading of one product.",
    "portfolio quality": "Every demanding product graded worst first.",
    "consume preview": "Rehearsal of a draw before it lands.",
    "dispose preview": "Rehearsal of a write-off before it lands.",
    "method notes": "Definitions and thresholds behind reports.",
    "checklist": "Bench steps for one store phase.",
    "glossary": "Plain words for chemical-store terms.",
    "receiving": "Booking deliveries onto the shelf gated.",
    "storage": "Keeping hazards in lawful cabinets.",
    "opening and use": "Seal-breaking and recorded bench draws.",
    "expiry watch": "Planning around lots about to lapse.",
    "bench": "Where reagents are actually used.",
    "cabinet": "Enclosed storage for one hazard family.",
    "shelf": "Open storage for unbound products.",
    "bottle": "Container a batch arrives and lives in.",
    "container": "Any vessel holding chemical stock.",
    "supplier": "Company delivering reagent lots.",
    "order": "Purchase request behind a delivery.",
    "delivery": "Lots arriving against an order.",
    "audit": "Checking shelf against records formally.",
    "inspection": "Walking cabinets looking for faults.",
    "training": "Teaching safe handling before bench work.",
    "competence": "Proven ability to handle a substance.",
    "incident": "Spill, exposure, or near miss recorded.",
    "exposure": "Contact with a hazardous substance.",
    "ventilation": "Airflow carrying vapours away safely.",
    "ignition source": "Flame, spark, or hot surface nearby.",
    "segregation": "Keeping incompatible hazards apart.",
    "compatibility": "Whether substances may share storage.",
    "stability": "How long a reagent keeps its strength.",
    "degradation": "Strength or purity lost over time.",
    "contamination": "Foreign material entering a bottle.",
    "purity": "Share of the named substance present.",
    "assay": "Test measuring reagent strength.",
    "calibration": "Checking instruments against standards.",
    "standard": "Reference material of known value.",
    "blank": "Control run without the analyte.",
    "analyte": "Substance a test measures.",
    "solvent": "Liquid dissolving other substances.",
    "media": "Growth substrate for cultures.",
    "mixture": "Blend with no single CAS number.",
    "solution": "Substance dissolved in a solvent.",
    "powder": "Dry reagent weighed at the bench.",
    "granule": "Coarse dry reagent form.",
    "crystal": "Ordered solid reagent form.",
    "liquid": "Pourable reagent measured by volume.",
    "gas": "Cylinder reagent measured by pressure.",
    "unit": "Measure quantities are recorded in.",
    "millilitre": "Volume unit for liquid reagents.",
    "gram": "Mass unit for dry reagents.",
    "litre": "Bulk volume unit for solvents.",
    "kilogram": "Bulk mass unit for media.",
    "milligram": "Small mass unit for potent reagents.",
    "microlitre": "Tiny volume unit for assays.",
    "percentage": "Strength expressed per hundred.",
    "molarity": "Concentration in moles per litre.",
    "normality": "Concentration in equivalents per litre.",
    "pH": "Acidity measure of a solution.",
    "buffer": "Solution resisting pH change.",
    "indicator": "Dye changing colour at endpoints.",
    "titration": "Measured addition to an endpoint.",
    "endpoint": "Colour change ending a titration.",
    "precipitate": "Solid forming from a solution.",
    "filtrate": "Liquid passing through a filter.",
    "residue": "Solid left after evaporation.",
    "distillate": "Condensed vapour collected pure.",
    "evaporation": "Solvent leaving as vapour.",
    "condensation": "Vapour returning to liquid.",
    "desiccant": "Material absorbing moisture in storage.",
    "humidity": "Water vapour in cabinet air.",
    "temperature": "Heat condition of storage space.",
    "freezer": "Sub-zero storage for sensitive lots.",
    "refrigerator": "Chilled storage above freezing.",
    "incubator": "Warmed cabinet for cultures.",
    "autoclave": "Steam steriliser for media and glass.",
    "sterile": "Free of living contamination.",
    "aseptic": "Technique keeping cultures uncontaminated.",
    "culture": "Living material grown in media.",
    "inoculum": "Starter material seeding a culture.",
    "agar plate": "Solid media in a petri dish.",
    "petri dish": "Shallow glass culture vessel.",
    "flask": "Narrow-necked bench vessel.",
    "beaker": "Open bench vessel for mixing.",
    "pipette": "Instrument measuring small volumes.",
    "burette": "Graduated tube for titration.",
    "spatula": "Tool transferring dry reagents.",
    "balance": "Instrument weighing reagents precisely.",
    "fume": "Vapour rising from volatile reagents.",
    "vapour": "Gas phase of a liquid reagent.",
    "aerosol": "Fine droplets suspended in air.",
    "dust": "Fine dry particles in air.",
    "respirator": "Mask filtering inhaled hazards.",
    "goggles": "Eye protection against splashes.",
    "gloves": "Hand protection matched to hazard.",
    "lab coat": "Body protection for bench work.",
    "apron": "Extra splash protection over coat.",
    "eyewash": "Station flushing chemical eye exposure.",
    "safety shower": "Deluge for body chemical exposure.",
    "fire extinguisher": "Cabinet-side fire response equipment.",
    "first aid": "Immediate care after chemical exposure.",
    "poison centre": "Expert advice line for exposures.",
    "antidote": "Treatment counteracting a poison.",
    "neutralisation": "Acid and base cancelling each other.",
    "dilution": "Reducing concentration with solvent.",
    "splash": "Liquid thrown onto skin or eyes.",
    "burn": "Tissue damage from corrosive contact.",
    "inhalation": "Breathing in hazardous vapour.",
    "ingestion": "Swallowing hazardous material.",
    "skin contact": "Chemical touching unprotected skin.",
    "eye contact": "Chemical reaching the eyes.",
    "decontamination": "Removing chemical from skin or kit.",
    "waste container": "Labelled vessel for chemical waste.",
    "sharps": "Broken glass and needles waste.",
    "glass waste": "Broken bench glass disposal route.",
    "plastic waste": "Contaminated disposable plastics route.",
    "drain": "Sink outlet never for hazardous waste.",
    "bund": "Tray containing cabinet leaks.",
    "drip tray": "Secondary containment under bottles.",
    "leak": "Reagent escaping its container.",
    "crack": "Glass damage condemning a bottle.",
    "chip": "Small glass damage at bottle rim.",
    "corrosion": "Chemical attack on cabinet or kit.",
    "rust": "Oxidation weakening metal storage.",
    "vent": "Opening releasing cabinet vapours.",
    "alarm": "Warning for gas or temperature faults.",
    "sensor": "Detector watching cabinet conditions.",
    "inspection log": "Dated record of cabinet walks.",
    "action list": "Findings assigned after stocktake.",
    "sign-off": "Named acceptance of stocktake results.",
    "flash point": "lowest temperature at which a liquid gives off vapour that can "
    "ignite near a flame",
    "vapour pressure": "pressure a liquid's vapour exerts in a closed container; high "
    "values mean fast evaporation",
    "peroxide former": "substance, such as an ether, that builds explosive peroxides "
    "on contact with air and light",
    "pyrophoric": "igniting spontaneously on contact with air, sometimes "
    "violently, without any ignition source",
    "deliquescent": "absorbing so much moisture from air that the solid dissolves "
    "in the water it has taken up",
    "photosensitive": "degrading under light, so storage needs amber glass or a dark "
    "cabinet to keep strength",
    "aliquot": "measured portion taken from a parent lot for bench use, "
    "labelled back to that lot and date",
    "headspace": "air gap above liquid in a container, where vapour collects and "
    "peroxide formation can start",
    "inert atmosphere": "nitrogen or argon blanket replacing air over a reactive "
    "reagent to stop oxidation",
    "glove breakthrough": "time a chemical takes to permeate glove material; work must "
    "finish well inside it",
    "face velocity": "air speed into a fume hood at the sash opening, proving "
    "vapours are captured, not escaping",
    "bonding": "connecting drums and receivers with a conductive lead so "
    "static charge cannot spark during dispensing",
    "GHS pictogram": "red-diamond hazard symbol on a label, such as flame, skull, or "
    "corrosion, read at a glance",
    "hazard statement": "standard label phrase naming the danger, for example that a "
    "liquid is highly flammable",
    "certificate of analysis": "supplier document reporting measured purity and test results "
    "for one named lot",
    "chain of custody": "signed record of who held a controlled or retained sample, and "
    "when, without gaps",
    "retain sample": "kept portion of a lot held for later testing, never counted as "
    "usable bench stock",
    "exposure limit": "maximum airborne concentration workers may breathe over a "
    "shift, set per substance",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not draw from an unopened bottle?",
        "Because the seal is evidence. Opening is recorded with its "
        "date, and every draw after that is measured against a known "
        "start. Open the batch first, then consume from it.",
    ),
    (
        "The batch expired yesterday but looks fine. Can I use it?",
        "No. Expired batches cannot be opened or consumed, however full "
        "or clear they look. Quarantine it if you must hold it, then "
        "dispose of it through the hazardous-waste route.",
    ),
    (
        "Where may a flammable reagent be stored?",
        "Only in the flammables cabinet, and corrosives only in the "
        "acids cabinet. Registration refuses any other pairing, so the "
        "mistake is caught before the bottle reaches a shelf.",
    ),
    (
        "A quarantined lot was cleared. What happens on release?",
        "It returns to in-stock with the clearance reason recorded. If "
        "it had been opened before the hold, the original opened date "
        "stands and re-opening is a recorded step.",
    ),
    (
        "Why does quarantined stock not count toward reorder cover?",
        "Because it cannot feed the bench. Counting a recalled lot as "
        "cover would silence the low-stock warning for exactly the "
        "reagent nobody is allowed to use.",
    ),
    (
        "Can I dispose of a batch that is still in date?",
        "Only if it is quarantined -- damaged, recalled, or doubtful. "
        "Live, in-date stock has no disposal route, so usable reagent "
        "cannot be written off by a shortcut or a slip.",
    ),
    (
        "The product has no CAS number. Is that allowed?",
        "Yes, for mixtures and media that genuinely have none. A CAS "
        "number that is recorded must match the registry pattern, so a "
        "mistyped identifier cannot point at another substance.",
    ),
    (
        "What happens when a product is withdrawn with stock left?",
        "The substance retires with its reason, takes no new batches, "
        "and its bottles cannot be opened or drawn from. Reports keep "
        "flagging it until the shelf is quarantined or cleared.",
    ),
    (
        "Can two products share one CAS number?",
        "Grades and concentrations differ, so products stay separate "
        "even whenthe registry number matches.",
    ),
    (
        "Why record lot reference separately?",
        "Our batch code is ours; the supplier lot is what recalls name, "
        "so both must be findable.",
    ),
    (
        "What if quantity remaining looks wrong?",
        "Weigh the bottle at stocktake and investigate draws; never " "silently adjust the record.",
    ),
    (
        "Can expired stock be used for training?",
        "No. Expired batches cannot open or draw; training uses in-date " "stock like real work.",
    ),
    (
        "Who may release a quarantine hold?",
        "Whoever holds clearance evidence, recording the reason; "
        "optimism alonenever releases a lot.",
    ),
    (
        "How often should cabinets be walked?",
        "Monthly against the hazard-by-zone inventory, weekly for " "desiccators and cold rooms.",
    ),
    (
        "What does cover multiple below one mean?",
        "Usable stock is under the reorder level; the next order is already due.",
    ),
    (
        "Can a withdrawn product return?",
        "Register a successor product openly; withdrawn records keep " "their retirement reason.",
    ),
    (
        "Why let a cold bottle warm up before opening it?",
        "A cold surface pulls moisture from room air. Opened at once, "
        "condensation wets the reagent, dilutes it, and can cake a "
        "powder. Equilibrate it sealed, then break the seal.",
    ),
    (
        "What makes a peroxide former dangerous with age?",
        "Ethers and similar solvents react with air and light to form "
        "explosive peroxides, worst when evaporated or distilled. Date "
        "it, test it, and retire it by the test date.",
    ),
    (
        "Can an expired reference standard do for rough checks?",
        "No. Its certified value is what makes a check mean anything, "
        "and certification ends at expiry. Rough work on a lapsed "
        "standard produces numbers nobody can defend.",
    ),
    (
        "Why bond drums when dispensing flammable solvent?",
        "Flowing liquid builds static charge, and a spark in solvent "
        "vapour ignites it. A bonding lead equalises drum and receiver "
        "so no spark can jump between them.",
    ),
    (
        "A container is bulged and hissing. What do I do?",
        "Do not open, move, or sniff it. Clear the area, isolate the "
        "cabinet if safe, and call the specialist route; pressure means "
        "gas is forming and the bottle may rupture.",
    ),
    (
        "How do I choose gloves for a solvent?",
        "From the SDS and the glove maker's breakthrough data for that "
        "solvent, not from habit. Thin nitrile fails fast in some "
        "solvents; change gloves well inside breakthrough.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
