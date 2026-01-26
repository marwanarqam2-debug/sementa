"""Grow-out guidance: contracting discipline in compact form.

Checklists follow one season from negotiating terms to settling
payment; the glossary fixes the words growers and curators most
often use differently; the questions are the ones asked at the
first contracting meeting. Data only -- payload shapes live in
the shared guidance module.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "contracting": (
        "Match grower type to supervision: farms get visits, institutes report.",
        "Agree payment terms before seed moves; per-kilo makes weight financial.",
        "Check isolation distance from other flowering crops of the species.",
        "Record a working contact email; harvest calls cannot wait on post.",
        "Set the season year to the sowing year, even for late harvests.",
        "Draft plantings against the draft contract to size the acreage.",
        "Sign before dispatch: activation stamps the date sowing relies on.",
        "Confirm the grower can store bulk seed dry until return.",
        "Agree who bears loss from drought, flood, and theft in writing.",
        "Check the grower's other crops for cross-pollination risk.",
        "Price isolation and roguing labour into the contract.",
        "Name who decides harvest timing when weather threatens.",
        "Verify grower identity documents before signing.",
        "State the currency and payment date in the contract.",
        "File signed copies where auditors can find them.",
        "Set the minimum population and the harvest rule together: "
        "enough mother plants to hold the accession's diversity, with "
        "seed bulked equally per mother, because a large harvest from a "
        "handful of dominant plants is a genetic bottleneck wearing a "
        "good yield.",
        "Specify isolation by mating system, not by habit: distance for "
        "wind- and insect-pollinated crops, cages or bagging where "
        "distance cannot be had, or flowering-time separation, with "
        "neighbouring crops of the species mapped before signing.",
        "Agree roguing stages and who may condemn off-types, diseased "
        "plants or a whole contaminated plot, and how the grower is "
        "paid if the bank orders destruction; unpaid destruction is "
        "destruction that quietly does not happen.",
        "List required and prohibited inputs: herbicides that could "
        "select or damage, insecticides forbidden during flowering to "
        "protect pollinators, minimum irrigation at seed fill, and any "
        "seed dressing the returned lot must not carry.",
        "Settle ownership in writing: the grower keeps, sells and "
        "replants none of the seed, surplus is returned or destroyed as "
        "directed, and material-transfer terms travel with the "
        "foundation seed to the field.",
    ),
    "seed_dispatch": (
        "Weigh foundation seed out and record grams sent per grow-out.",
        "Label packets with grow-out code and accession number together.",
        "Send sowing rate and row spacing for the contracted area.",
        "Confirm the grower received the seed; silence is not receipt.",
        "Keep a retained sample of what was sent for identity disputes.",
        "Note any seed treatment applied before dispatch in the notes.",
        "Plan the return route now: who ships, who pays, which border papers.",
        "Dispatch close to sowing so seed does not age in transit.",
        "Record courier or vehicle and the date seed left the bank.",
        "Send the grow-out code on paper inside the packet as backup.",
        "Treat foundation seed only as agreed; record any dressing.",
        "Split dispatch if sowing is staggered across fields.",
        "Confirm receipt with the grower the day seed arrives.",
        "Keep dispatch weights reconciled with store records.",
        "Note packet condition on the dispatch record.",
        "Germination-test the foundation lot before dispatch and set "
        "the sowing quantity by viable seeds needed for the target "
        "population, not by weight alone; old seed sent at a standard "
        "rate produces the thin, drift-prone stand everyone then "
        "regrets.",
        "Hold a safety reserve of the same foundation lot at the bank "
        "and consider split shipments, so a lost parcel, customs delay "
        "or failed first sowing can be repeated from identical material "
        "rather than a substitute accession.",
        "Clear phytosanitary certificates, import permits and "
        "seed-treatment declarations before seed moves, and pack free "
        "of soil and plant debris; a consignment seized or fumigated at "
        "a border loses viability and the season with it.",
        "Pack moisture-proof and cushioned, protect from heat in "
        "transit, and use a temperature logger on long journeys; "
        "foundation seed cooked in a vehicle or soaked in a warehouse "
        "arrives as a germination problem misattributed to the grower.",
        "Send the protocol in the grower's language with photographs of "
        "the accession and its common off-types, the isolation map, and "
        "the dates reports are due at emergence, flowering and harvest, "
        "so expectations are checkable in the field.",
    ),
    "sowing": (
        "Sow only under an active contract; unsigned paper grows nothing.",
        "Record the actual sowing date, not the planned one.",
        "Check sowing sits before the expected harvest it must produce.",
        "Confirm isolation held at sowing: neighbouring crops change.",
        "Photograph the plot marker with the grow-out code visible.",
        "Report emergence; mark the planting growing once it is up.",
        "Flag thin stands early while re-sowing is still possible.",
        "Sow a border row to absorb edge effects and pollen drift.",
        "Keep sowing depth and spacing as briefed for the crop.",
        "Note soil moisture at sowing for later failure analysis.",
        "Mark plot corners so harvest crews cannot mix accessions.",
        "Record emergence percentage a fortnight after sowing.",
        "Photograph the sown plot with its marker visible.",
        "Record seed rate actually used, not only planned.",
        "Keep a spare marker ready if weather takes the first.",
        "Sow excess seed and thin to the target stand across the whole "
        "plot, keeping a representative spread of plants; thinning to "
        "only the earliest, tallest seedlings selects for vigour traits "
        "the accession was never meant to be filtered by.",
        "Lay out border or guard rows of the same accession around the "
        "harvested area and exclude them from the seed bulk, since edge "
        "plants catch foreign pollen first and suffer the most uneven "
        "water, light and harvest mixing.",
        "Record field history before sowing: previous crop and its "
        "volunteers, persistent herbicide residues, soil-borne disease "
        "and drainage, any of which can mimic accession failure or "
        "contaminate the harvest with volunteer seed.",
        "Sow the plot in one pass where possible so plants flower "
        "together and mate at random; a plot sown in patches weeks "
        "apart mates assortatively by sowing date and quietly narrows "
        "the returned gene pool.",
        "Arrange pollination deliberately: hive placement and timing "
        "for insect-pollinated crops, no insecticide through flowering, "
        "and alternative forage considered, because poor pollinator "
        "service shows up as low seed set on exactly the plants "
        "furthest from the hive.",
    ),
    "crop_care": (
        "Ask for crop reports at flowering, the last roguing chance.",
        "Rogue off-types before pollen shed, not after harvest.",
        "Record drought, flood, or pest damage as it happens.",
        "Keep the contracted area separate from the grower's own crop.",
        "Watch the expected harvest date; renegotiate it openly if it slips.",
        "Fail a lost planting with its reason while memory is fresh.",
        "Visit at least once mid-season for farm and individual growers.",
        "Irrigate per agreement; thirst is a quality defect too.",
        "Scout for pests weekly and report outbreaks the same day.",
        "Protect flowering plots from grazing animals with fencing.",
        "Remove volunteer plants of the same species early.",
        "Keep irrigation records; drought stress affects germination.",
        "Report hail, flood, or theft within a day of discovery.",
        "Keep neighbouring crop flowering dates in the file.",
        "Log every field visit with date and observer.",
        "Rogue in passes at seedling, pre-flowering and flowering "
        "stages using the accession's descriptor traits, removing "
        "off-types before pollen shed and bagging any already "
        "flowering; a single late roguing after anthesis removes the "
        "plant but not its pollen.",
        "Scout pests and disease on a schedule, record every spray with "
        "active ingredient and date, and protect pollinators through "
        "flowering; an unrecorded spray explains dead hives, residue "
        "questions and seed-health results nobody can interpret.",
        "Maintain isolation actively through the season: check "
        "neighbouring fields and volunteers of the species as they "
        "approach flowering, remove or agree destruction within the "
        "isolation distance, and repair cage mesh before anthesis, not "
        "after.",
        "Irrigate at the stages that decide the lot -- establishment, "
        "flowering and seed fill -- and record it; drought through seed "
        "fill shrivels seed, cuts germination and lets a few "
        "deep-rooted plants dominate the harvest.",
        "Tag or count mother plants and track deaths through the season "
        "so the harvest plan can equalise family contribution; "
        "discovering at threshing that half the plot died leaves a "
        "bottleneck that bulk weight conceals.",
    ),
    "harvest_return": (
        "Weigh the bulk harvest in the grower's store before cleaning.",
        "Dry and clean to the agreed moisture before shipping back.",
        "Return within the grace period; stored bulk loses viability.",
        "Returned weight never exceeds harvested weight; query any excess.",
        "Measure germination on the returned lot before banking it.",
        "Below the floor needs a waiver reason, recorded beside the figure.",
        "Keep harvest and return weights separate; the gap is information.",
        "Harvest at maturity, not by the calendar alone.",
        "Thresh gently; cracked seed germinates poorly.",
        "Bag returned seed by grow-out, never bulked across lots.",
        "Clean threshing equipment between accessions.",
        "Seal returned bags and label inside and outside.",
        "Dry bulk seed before bagging for return transport.",
        "Weigh returned bags at the bank gate on arrival.",
        "Keep transport covered against rain and dust.",
        "Harvest on maturity indicators and seed moisture for the "
        "species, in multiple passes where ripening is uneven, ahead of "
        "shattering, lodging and bird loss; a single calendar-date "
        "harvest mixes immature, ripe and shed seed in one lot.",
        "Harvest and discard border rows separately, and clean "
        "combines, threshers, trailers and bags between accessions, "
        "discarding the first flush through the machine; machinery "
        "carry-over is a classic source of other-accession seed in a "
        "returned lot.",
        "Keep maternal or sublot identity through threshing where equal "
        "contribution is required, then bulk equal quantities per "
        "mother after cleaning; bulking in the field hands the lot to "
        "the most fecund plants.",
        "Dry bulk seed slowly with ventilation to the agreed moisture, "
        "avoiding heat damage to embryos, and monitor stored bulk for "
        "mould and storage insects; seed dried too hot or held damp "
        "loses germination before it reaches the bank.",
        "Sample the cleaned return for germination, purity, "
        "thousand-seed weight and seed health before acceptance and "
        "banking, retaining a reference sample; acceptance on weight "
        "and appearance alone banks contaminated or dead lots as if "
        "they were regeneration.",
    ),
    "settlement": (
        "Pay per the contracted terms against returned, accepted weight.",
        "Review multiplication and germination before recontracting a grower.",
        "Read failure notes before trusting the same field next season.",
        "Complete the contract only when every planting has ended.",
        "Terminate early with reasons rather than letting paper drift.",
        "Compare seasons whole: failures beside returns, not hidden.",
        "Thank growers whose lots came back clean, heavy, and viable.",
        "Settle promptly; late payment loses good growers.",
        "Share germination results with the grower in plain terms.",
        "Agree next season's acreage while the harvest is fresh.",
        "Document deductions for cleaning or moisture openly.",
        "Close the season file with the reliability reading attached.",
        "Pay by traceable means; cash leaves no audit trail.",
        "Record grower feedback beside the settlement.",
        "Confirm bank details before the payment run.",
        "Pay a base that covers protocol work -- isolation, roguing, "
        "reporting -- with any quality element tied to returned purity "
        "and germination, and do not penalise weather failure where the "
        "protocol was followed, or growers will hide failures instead "
        "of reporting them.",
        "Review the effective population actually harvested, isolation "
        "breaches, off-type rate and timeliness beside yield before "
        "recontracting; a heavy return from few mothers or a breached "
        "isolation is a failed regeneration at a good price.",
        "Debrief the grower's local knowledge -- pest timing, soil "
        "behaviour, flowering neighbours, what the protocol got wrong "
        "for that field -- and feed it into next season's terms while "
        "the season is still memorable.",
        "Confirm no seed is retained on farm and agree how volunteers "
        "in the field will be monitored and destroyed next season, so "
        "the accession does not reappear as a contaminant in the "
        "grower's own crop or a neighbour's isolation zone.",
        "Archive the season file whole: signed contract, isolation map, "
        "field photographs, spray and irrigation records, harvest "
        "moisture and weights, so the returned lot's genealogy can be "
        "audited years later when its seed is distributed.",
    ),
    "quality_control": (
        "Sample the returned lot before cleaning hides its true state.",
        "Compare returned seed colour and size against the retained sample.",
        "Check for weed seed and other-crop contamination by hand lens.",
        "Measure moisture on arrival; wet bulk goes to drying, not storage.",
        "Run germination on the cleaned lot, not the grower's estimate.",
        "Record below-floor waivers with the name of who accepted the risk.",
        "Quarantine lots with visible disease until health testing clears them.",
        "Reject mixed lots openly rather than blending them into stock.",
        "Feed quality results back to the grower before settlement.",
        "Keep the identity chain: grow-out code on every bag and form.",
        "Compare thousand-seed weight against foundation seed.",
        "Hold suspect lots apart until identity is settled.",
        "Retain a reference sample from every returned lot.",
        "Compare seed health results with field reports.",
        "Record who sampled the returned lot and how.",
        "Run purity analysis for other-crop seed, weed seed and inert "
        "matter, and compare seed morphology against the retained "
        "foundation sample; where identity is doubtful, grow out a "
        "sample and score descriptor traits rather than arguing from "
        "seed appearance.",
        "Test seed health for the fungal, bacterial and viral pathogens "
        "and quarantine pests relevant to the species and origin, and "
        "decide treatment, rejection or restricted use on results, not "
        "on how clean the lot looks.",
        "Measure germination with dormancy-breaking appropriate to the "
        "species, using tetrazolium or a retest after after-ripening "
        "where fresh seed is dormant, so a sound lot is not condemned, "
        "or a dead one waived through, on a misleading first test.",
        "Verify moisture on the cleaned lot and let it equilibrate "
        "before sealing for storage; seed bagged warm or above safe "
        "moisture moulds and heats in the packet however good its "
        "germination was at the gate.",
        "Judge genetic integrity from evidence -- off-type counts at "
        "roguing, isolation records, population census and, where "
        "contamination is suspected, marker or descriptor comparison -- "
        "and choose rejection or re-regeneration openly rather than "
        "blending doubt into stock.",
    ),
    "records": (
        "Every state change carries its date; undated work did not happen.",
        "Weights are grams at dispatch, harvest, and return, never mixed units.",
        "Failure reasons name the cause, not only the outcome.",
        "Contract notes record isolation and terms reasoning for auditors.",
        "Contact details are checked each season, not inherited blindly.",
        "Season summaries state failures beside returns for honest comparison.",
        "Waivers sit beside the germination figure they excuse.",
        "Open plantings on terminated contracts stay visible until ended.",
        "Grower reliability reads returns, germination, and timeliness together.",
        "Archive the signed contract with the season's grow-out codes.",
        "Back up season records before contracts are archived.",
        "Keep grower correspondence with the contract, not in inboxes.",
        "Index season files by grower and accession together.",
        "Review open plantings at every operations meeting.",
        "Close season files only after settlement clears.",
        "Keep the genealogy unbroken: foundation lot to grow-out to "
        "returned lot, with generation number incremented, so users of "
        "the seed know how many multiplications separate it from the "
        "original collection.",
        "File isolation evidence, not assertions: field coordinates, "
        "neighbouring crops of the species with their flowering dates, "
        "cage inspection dates and any breach and its handling.",
        "Census the population at sowing, emergence, flowering and "
        "harvest with causes of loss, because effective population size "
        "is decided by the smallest of those numbers, not by seed "
        "weight returned.",
        "Record weather, degree-days, irrigation and every input with "
        "dates, so yield, maturity and germination can be interpreted "
        "against the season the crop actually grew in.",
        "Log deviations -- late roguing, a spray in flowering, a torn "
        "cage, a missed report -- with who decided what and the "
        "assessed impact on acceptance, while the facts are fresh "
        "enough to judge honestly.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "grow-out": "One accession planted by an outside grower under contract.",
    "grower contract": "One season's agreement: grower, terms, payment, signature.",
    "foundation seed": "The bank's seed sent out for multiplication.",
    "seed sent": "Grams dispatched to the grower, the multiplication denominator.",
    "isolation": "Distance or barrier keeping foreign pollen off the crop.",
    "roguing": "Removing off-type plants before they shed pollen.",
    "expected harvest": "The planned harvest date lateness is measured against.",
    "harvested grams": "Bulk weight in the grower's store, before cleaning.",
    "returned grams": "Cleaned weight actually received back at the bank.",
    "multiplication ratio": "Returned grams divided by grams sent.",
    "germination floor": "Minimum germination for banking a return without waiver.",
    "waiver": "A recorded reason for banking a below-floor lot anyway.",
    "grace period": "Days after harvest allowed for drying, cleaning, shipping.",
    "in-kind terms": "Payment settled in seed or produce rather than cash.",
    "retained sample": "Foundation seed kept back to verify returned identity.",
    "off-type": "A plant visibly unlike the accession, rogued before flowering.",
    "bulk harvest": "Uncleaned seed as threshed, chaff and moisture included.",
    "cleaning loss": "Harvested minus returned weight, stated not hidden.",
    "stranded planting": "Open grow-out whose contract ended around it.",
    "reliability score": "Grower blend of returns, germination, and timeliness.",
    "return deadline": "Harvest date plus grace; lateness counts from here.",
    "season year": "Sowing year a contract belongs to, harvest whenever.",
    "border row": "Edge planting absorbing pollen drift and harvest mixing.",
    "volunteer plant": "Self-sown plant of the same species, removed early.",
    "thousand-seed weight": "Identity and vigour check against foundation seed.",
    "emergence": "Seedlings established a fortnight after sowing, as percent.",
    "cleaning loss rate": "Share of bulk harvest removed before banking.",
    "late return": "Seed back after harvest plus the grace period.",
    "open planting": "Grow-out not yet returned, failed, or cancelled.",
    "settlement": "Payment closing a season, priced on returned weight.",
    "seed rate": "Grams sown per hectare, planned and actual both recorded.",
    "plot marker": "Physical sign tying a field plot to its grow-out code.",
    "reference sample": "Returned seed retained for identity comparison.",
    "gate weight": "Returned bags weighed on arrival at the bank.",
    "field report": "Grower account of season conditions and incidents.",
    "payment date": "Contracted day settlement is due to the grower.",
    "identity failure": "Returned seed that cannot be verified as the accession.",
    "season file": "Contract, plantings, weights, and settlement together.",
    "acreage": "Contracted area per planting, in hectares.",
    "dispatch weight": "Foundation seed grams leaving the bank store.",
    "cage isolation": "Mesh enclosure excluding foreign pollen and insects, with "
    "pollination done by hand or by introduced pollinators inside.",
    "temporal isolation": "Separating flowering in time from neighbouring crops of the "
    "species so pollen shed never overlaps.",
    "pollen contamination": "Foreign pollen fertilising the crop, invisible at harvest and "
    "detected only in the next generation's off-types.",
    "effective population size": "Number of parents actually contributing genes, usually far "
    "below plant count when contributions are unequal.",
    "genetic bottleneck": "Sharp narrowing of diversity when few plants parent the next "
    "generation, losing rare alleles by chance.",
    "maternal family": "Seed harvested from one mother plant, kept separate so "
    "families can be bulked in equal shares.",
    "bulk equalisation": "Mixing equal seed quantities per mother plant so fecund plants "
    "do not dominate the regenerated lot.",
    "detasselling": "Removing male flowers, as in maize, to control which plants "
    "supply pollen in a crossing or multiplication plot.",
    "emasculation": "Removing anthers before pollen shed so a flower can only "
    "receive chosen pollen in hand crossing.",
    "hand pollination": "Transferring pollen by brush or fingertip under controlled "
    "isolation, labour-intensive but genetically exact.",
    "physiological maturity": "Point where seed reaches maximum dry weight and germination "
    "capacity, before harvest moisture is safe.",
    "shattering loss": "Seed shed from ripe heads before or during harvest, selecting "
    "for non-shattering types if losses are heavy.",
    "lodging": "Stems falling flat before harvest, mixing plots, rotting seed "
    "and defeating mechanical harvesting.",
    "seed dormancy": "Viable seed refusing to germinate until after-ripening, "
    "chilling or scarification breaks the block.",
    "after-ripening": "Dry storage period after harvest during which dormancy fades "
    "and germination rises to its true level.",
    "volunteer control": "Destroying self-sown plants of the species in and around the "
    "plot before they flower into the crop.",
    "guard row": "Border planting of the same accession absorbing foreign pollen "
    "and edge effects, excluded from the seed bulk.",
    "seed health test": "Laboratory check for seed-borne pathogens and quarantine pests "
    "deciding treatment, acceptance or rejection.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Can plantings be planned before the contract is signed?",
        "Yes, against a draft contract, so acreage can be sized during "
        "negotiation. Sowing is the gated step: it needs an active "
        "contract.",
    ),
    (
        "Why are harvested and returned separate states?",
        "Bulk seed in a grower's store is still at risk and still "
        "losing viability. The gap between the weights is cleaning loss "
        "and delay.",
    ),
    (
        "Returned weight above harvested weight?",
        "Refused. Cleaning only removes weight, so an excess means a "
        "weighing or labelling error to resolve before banking.",
    ),
    (
        "Germination below the floor: is the lot lost?",
        "Not automatically. A waiver reason banks it as a deliberate "
        "decision, recorded beside the figure for the viability team.",
    ),
    (
        "When can a contract be completed?",
        "When every grow-out has ended: returned, failed, or cancelled. "
        "Open plantings block completion and are named individually.",
    ),
    (
        "What if a crop fails after harvest?",
        "Record it failed with the reason, such as mould in drying. "
        "Cancelling is only for deliberate stops before a harvest "
        "exists.",
    ),
    (
        "Does terminating a contract close its plantings?",
        "No. Seed in a terminated grower's field still needs "
        "accounting, and reports keep naming open grow-outs until each "
        "one ends.",
    ),
    (
        "Which weight does payment use on per-kilo terms?",
        "Returned, accepted weight. Harvest weight includes chaff and "
        "moisture the bank never receives, so it cannot price the lot.",
    ),
    (
        "How much seed should be sent per grow-out?",
        "Enough for the contracted area at the crop's sowing rate, plus "
        "a margin for emergence losses the grower cannot control.",
    ),
    (
        "Can one contract cover several accessions?",
        "Yes. Each accession is its own grow-out under the one season "
        "contract, so failures and returns stay attributable per lot.",
    ),
    (
        "What isolation does an outcrossing crop need?",
        "Distance, barrier, or flowering-time separation agreed at "
        "contracting and checked again at sowing and flowering.",
    ),
    (
        "When is a grower not recontracted?",
        "After repeated late returns, below-floor lots without cause, "
        "or identity failures -- reliability reports make the case.",
    ),
    (
        "Who decides harvest timing?",
        "Agreed at contracting; weather threats are escalated the same "
        "day so maturity and storm risk are weighed together.",
    ),
    (
        "Can returned seed be bulked across accessions?",
        "Never. Each grow-out returns in its own labelled bags so "
        "identity, germination, and payment stay attributable.",
    ),
    (
        "What if emergence is poor?",
        "Record it early; re-sowing, gap-filling, or failure is a joint "
        "decision while the season can still recover.",
    ),
    (
        "How are deductions explained to growers?",
        "Cleaning and moisture deductions are documented openly at "
        "settlement beside the returned weight they adjust.",
    ),
    (
        "A neighbour's crop of the same species will flower two weeks "
        "before ours. Is isolation safe?",
        "Only if flowering genuinely cannot overlap. Weather can "
        "advance your crop or delay theirs, and late tillers and "
        "volunteers flower outside the main flush. Record both "
        "flowering windows as they develop, agree removal or "
        "destruction of volunteers within the isolation distance, and "
        "if overlap becomes likely, cage, bag heads or accept that the "
        "lot's genetic integrity is in doubt and plan re- regeneration "
        "rather than banking it silently.",
    ),
    (
        "The stand is thin after poor emergence. Should we harvest what is there?",
        "Judge by effective population, not by whether some seed can be "
        "returned. If surviving mothers are too few or clustered in one "
        "corner of the field, the lot will bottleneck the accession "
        "however carefully it is harvested. Options are re-sowing from "
        "the reserve foundation seed, supplementing with a second plot "
        "of the same lot, or failing the planting honestly; harvesting "
        "a handful of plants and calling it regeneration is the worst "
        "outcome.",
    ),
    (
        "Heads ripen unevenly over three weeks. One harvest or several?",
        "Several passes where labour allows, taking ripe heads before "
        "they shatter and leaving green ones to fill, with each pass "
        "kept identified until cleaning. A single early harvest banks "
        "immature seed with poor germination; a single late one loses "
        "the earliest, often most vigorous, seed to shedding and birds "
        "and selects for late, non-shattering types the accession did "
        "not start with.",
    ),
    (
        "Rain is forecast through the harvest window. What matters most?",
        "Seed moisture and mould. Harvest at the first workable break "
        "if heads are mature, get bulk under cover with ventilation "
        "immediately, and dry slowly rather than sealing damp seed in "
        "bags where it heats. Record harvest moisture and any sprouting "
        "in the head; a lot that germinated in the field or moulded in "
        "the store should fail quality control openly, not be blended "
        "into acceptance.",
    ),
    (
        "Off-types were found already flowering at the last roguing. Is " "the lot ruined?",
        "Not automatically, but its pollen has already travelled. "
        "Remove and bag the plants, record how many flowered and for "
        "how long, and judge against the species' outcrossing rate and "
        "the proportion involved. A few late off-types in a largely "
        "selfing crop may be acceptable with the deviation logged; "
        "widespread flowering off- types in an outcrosser usually mean "
        "the return cannot be trusted as the accession.",
    ),
    (
        "The grower asks to keep part of the harvest as payment in " "kind. Can we agree?",
        "Only where the contract, material-transfer terms and any "
        "access and benefit-sharing conditions explicitly allow it, "
        "agreed before sowing rather than at the threshing floor. "
        "Unrecorded retained seed breaks ownership terms, risks the "
        "accession entering local seed channels under the wrong name, "
        "and leaves volunteers and future isolation disputes with no "
        "paper trail.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
