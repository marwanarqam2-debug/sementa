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
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Can plantings be planned before the contract is signed?",
        "Yes, against a draft contract, so acreage can be sized during"
        " negotiation. Sowing is the gated step: it needs an active contract.",
    ),
    (
        "Why are harvested and returned separate states?",
        "Bulk seed in a grower's store is still at risk and still losing"
        " viability. The gap between the weights is cleaning loss and delay.",
    ),
    (
        "Returned weight above harvested weight?",
        "Refused. Cleaning only removes weight, so an excess means a"
        " weighing or labelling error to resolve before banking.",
    ),
    (
        "Germination below the floor: is the lot lost?",
        "Not automatically. A waiver reason banks it as a deliberate"
        " decision, recorded beside the figure for the viability team.",
    ),
    (
        "When can a contract be completed?",
        "When every grow-out has ended: returned, failed, or cancelled."
        " Open plantings block completion and are named individually.",
    ),
    (
        "What if a crop fails after harvest?",
        "Record it failed with the reason, such as mould in drying."
        " Cancelling is only for deliberate stops before a harvest exists.",
    ),
    (
        "Does terminating a contract close its plantings?",
        "No. Seed in a terminated grower's field still needs accounting,"
        " and reports keep naming open grow-outs until each one ends.",
    ),
    (
        "Which weight does payment use on per-kilo terms?",
        "Returned, accepted weight. Harvest weight includes chaff and"
        " moisture the bank never receives, so it cannot price the lot.",
    ),
    (
        "How much seed should be sent per grow-out?",
        "Enough for the contracted area at the crop's sowing rate, plus"
        " a margin for emergence losses the grower cannot control.",
    ),
    (
        "Can one contract cover several accessions?",
        "Yes. Each accession is its own grow-out under the one season"
        " contract, so failures and returns stay attributable per lot.",
    ),
    (
        "What isolation does an outcrossing crop need?",
        "Distance, barrier, or flowering-time separation agreed at"
        " contracting and checked again at sowing and flowering.",
    ),
    (
        "When is a grower not recontracted?",
        "After repeated late returns, below-floor lots without cause,"
        " or identity failures -- reliability reports make the case.",
    ),
    (
        "Who decides harvest timing?",
        "Agreed at contracting; weather threats are escalated the same"
        " day so maturity and storm risk are weighed together.",
    ),
    (
        "Can returned seed be bulked across accessions?",
        "Never. Each grow-out returns in its own labelled bags so"
        " identity, germination, and payment stay attributable.",
    ),
    (
        "What if emergence is poor?",
        "Record it early; re-sowing, gap-filling, or failure is a"
        " joint decision while the season can still recover.",
    ),
    (
        "How are deductions explained to growers?",
        "Cleaning and moisture deductions are documented openly at"
        " settlement beside the returned weight they adjust.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
