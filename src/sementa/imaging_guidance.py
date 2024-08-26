"""Imaging guidance: bench discipline for camera and trait work.

The register can refuse a future date or an impossible mean, but
it cannot tell whether the scale bar was in frame, whether the
sample was stirred before drawing, or whether the colour card
had faded since spring. Those habits live here as checklists
ordered the way a sitting actually unfolds -- plan, set the
device up, capture, measure, analyse, then accept or reject --
with a review phase for the two readings (damage over the
ceiling, variation past the flag) that send work back to the
bench. The glossary fixes the words trait summaries use, so
"roundness" means the same index in every report, and the
questions answer what new imaging staff ask in their first
season beside the camera.

Two threads run through every phase. First, the sample must
represent the lot: drawn after mixing, spread without choosing
the photogenic seeds, and returned afterwards, because imaging
is non-destructive and the packet should lose nothing to being
looked at. Second, the numbers must remain traceable: checksum
recorded at capture, sample counts per trait rather than one
flattering total, re-measurement replacing openly while the
session is live and never after acceptance. A session that
follows the checklists produces evidence a curator can defend
to a breeder, an auditor, or the colleague who inherits the lot
in five years and wonders why its damage figure is what it is.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "State the purpose before booking the camera: sizing, colour, damage, "
        "purity, or identification decides which traits the sitting must yield.",
        "Check the lot's imaging history first; an open session over the same "
        "packet usually needs finishing, not a twin beside it.",
        "Choose a sample the lot can spare and the statistics can use: at "
        "least fifty seeds where quantity allows, never more than the lot holds.",
        "Confirm the device by its registry code or bench name, and check it "
        "is not retired or awaiting calibration before promising the sitting.",
        "Note anything the pictures should be read against -- a bruchid year, "
        "hard threshing, a suspect mixture -- while the person who knows is present.",
        "Plan the session for the day the sample is drawn; a plan dated ahead "
        "describes seed that may have left the lot by the time the shutter fires.",
        "Book the camera for a full batch of sittings, not one packet at a time.",
        "Decide which traits beyond the required three the purpose really needs.",
        "Check whether the lot is due distribution soon; damage evidence gates that.",
        "Agree who accepts or rejects before the sitting, not after the pictures.",
        "Reserve tray, scale bar, and colour card with the camera booking.",
        "Write the session code on the packet label before drawing the sample.",
    ),
    "device_setup": (
        "Fix the camera height and lens setting for the seed size in front of "
        "you, then leave them alone for the whole batch of sittings.",
        "Place the scale bar in the same plane as the seed, inside the frame, "
        "where segmentation will not mistake it for a very straight seed.",
        "Put the colour reference card under the same light as the sample; a "
        "card photographed yesterday calibrates nothing about today's lamp.",
        "Clean the tray and check for yesterday's seed in the corners -- one "
        "stray foreign seed becomes a purity finding nobody can reproduce.",
        "Take one test frame and inspect focus at full magnification; blur "
        "inflates area and roundness in ways no later correction can undo.",
        "Record which device and lighting the sitting used, by the name the "
        "throughput reports will group under, spelled the usual way.",
        "Warm the lamp up before the first capture; colour drifts while it settles.",
        "Check the tray background contrasts with the seed coat colour in frame.",
        "Set exposure so pale seed does not blow out against a pale tray.",
        "Confirm the scale bar units match the millimetre traits being recorded.",
        "Photograph the colour card alone once per batch for the record.",
        "Tape down cables; a nudged camera silently changes every measurement.",
    ),
    "capture": (
        "Mix the lot gently and draw the sample blind; seed picked by eye is "
        "a portrait of the operator's preferences, not of the accession.",
        "Spread the sample in a single layer with seeds touching as little "
        "as the tray allows, and re-spread rather than accept a piled corner.",
        "Count the seeds in frame against the planned sample before "
        "capturing; the register will hold you to that number trait by trait.",
        "Capture the full set, then view one frame at full size before the "
        "sample goes back -- retakes are free now and impossible later.",
        "Return the sample to its packet and reseal it; imaging borrows "
        "seed, it does not consume it, and the lot quantity must not drift.",
        "Hash the image set and record the checksum at capture, while the "
        "files are still the ones on the card in your hand.",
        "Label the tray with session code and lot code inside the frame edge.",
        "Capture a second spread if seeds touch heavily in the first frame.",
        "Keep hands and shadows out of frame; both segment as foreign objects.",
        "Check the frame edges: half-seeds at borders poison area means.",
        "Record seeds imaged from the frame count, not the plan, if they differ.",
        "Back up the image set before the sample returns to its packet.",
    ),
    "measurement": (
        "Segment with the settings recorded for this device and seed size; "
        "if you tune them, note the change on the session for the next reader.",
        "Read the sample count segmentation actually achieved per trait and "
        "record that count, not the number photographed, however it embarrasses.",
        "Sanity-check length against width before saving: width above length "
        "usually means the axes were swapped, not that the seed is unusual.",
        "Confirm min, mean, and max tell one story; a mean hugging the "
        "maximum with a wide stddev is a summary contradicting itself.",
        "Score damage by the agreed visible signs -- cracked coat, borehole, "
        "shrivelled kernel -- and not by a general feeling about the sample.",
        "Re-measure a trait openly when settings improve; the replacement "
        "is audited, and quiet correction after acceptance is not available.",
        "Compare area against length times width as a rough shape check.",
        "Flag roundness near 1.0 for elongated species as a settings error.",
        "Read colour score only against a card photographed in the same light.",
        "Separate cracked coats from boreholes in notes even though one trait counts both.",
        "Check stddev against the range; a huge stddev with tight min-max is impossible.",
        "Keep the analysis settings file with the image set it measured.",
    ),
    "analysis": (
        "Mark the session analysed only when at least one trait summary is "
        "on file; the status claims somebody read the pictures.",
        "Compare length, width, and area against the accession's accepted "
        "history and ask whether any jump is biology or a unit slip.",
        "Look at every uniformity flag before acceptance: wide variation "
        "may be a landrace being itself or two packets sharing one label.",
        "Read the damage mean beside the lot's health and viability "
        "records; visible damage and dead seed are cousins, not twins.",
        "Check thin traits -- a summary over a handful of seeds should be "
        "re-read from the images now, while re-measurement is still allowed.",
        "Write what the numbers mean for this lot in the notes, in words "
        "the curator accepting the session can argue with.",
        "Ask whether damage clusters in one part of the frame, suggesting handling.",
        "Compare colour against the accession's earlier accepted sessions for ageing.",
        "Check purity frames for foreign seed shapes the traits cannot name.",
        "Note segmentation attrition by trait; heavy loss is itself a finding.",
        "Decide whether a uniformity flag needs a second sample or a note.",
        "Write the reading in notes while the pictures are still on screen.",
    ),
    "acceptance": (
        "Confirm length, width, and damage are all present; area and colour "
        "enrich a session but cannot stand in for a missing required trait.",
        "Read the damage mean against the ten percent ceiling before "
        "accepting, and treat a waiver as a decision to sign, not a formality.",
        "Write any waiver reason for the reader who meets the damage figure "
        "cold in a distribution meeting, naming the cause you understood.",
        "Glance at the uniformity flags one last time; acceptance does not "
        "require narrow variation, but it does require having looked.",
        "Accept promptly once the evidence is sound -- an analysed session "
        "waiting weeks for a verdict is coverage the reports cannot claim.",
        "Remember acceptance freezes the numbers; better analysis later is "
        "a new session, so do not accept a sitting you intend to redo.",
        "Confirm length, width, and damage are all present before accepting.",
        "Read the damage mean against the ceiling out loud before clicking accept.",
        "Write waiver reasons that name the cause, not merely the decision.",
        "Check the checksum on file matches the image set being accepted.",
        "Tell distribution the lot now carries accepted imaging evidence.",
        "Freeze means freeze: later corrections are a new session, openly.",
    ),
    "rejection": (
        "Reject for trust, not for inconvenience: blurred frames, the wrong "
        "packet, a missing scale bar, a checksum that matches no files.",
        "Write the reason so the next operator can avoid the same sitting; "
        "'bad images' teaches nothing, 'scale bar out of frame' teaches plenty.",
        "Do not reject a session merely for high damage or wide variation -- "
        "unwelcome findings are findings, and rejection would bury them.",
        "Tell the lot's curator the same day, because a rejected session "
        "leaves the lot exactly as un-imaged as it was that morning.",
        "Book the replacement sitting while the sample and the story are "
        "fresh, and plan it as its own session with its own code.",
        "Keep the rejected record; its reason is the training material that "
        "stops the next blurred batch reaching analysis at all.",
        "Reject for untrustworthy pictures, never for unwelcome findings.",
        "Name the flaw precisely: blur, wrong packet, stale card, mixed sample.",
        "Keep rejected sessions on record; they explain gaps in coverage.",
        "Plan the replacement sitting before closing the rejected one.",
        "Check whether the flaw affects other sessions from the same batch.",
        "Tell the operator what to change, kindly and specifically.",
    ),
    "review": (
        "Work the damage queue worst first, and read each session beside "
        "its lot's cleaning and distribution plans before waiving anything.",
        "Separate captured damage readings from analysed ones: the first "
        "needs analysis finished, the second needs a verdict or a waiver.",
        "For every uniformity flag, decide which story fits -- mixed packet, "
        "maturity spread, segmentation trouble -- and note the decision.",
        "Chase stale plans and captures before they age past recall; the "
        "operator who knows the file path is part of the evidence chain.",
        "Read device and operator throughput for calibration and training "
        "signals, not league tables; small sittings are slow by nature.",
        "Check coverage by purpose as well as by lot: a year of sizing "
        "with no damage sessions before distribution season is a gap.",
        "Close the review by naming owners and dates for every queue item "
        "left standing; an unnamed queue is a queue nobody works.",
        "Read damage decisions weekly so waivers do not become habit.",
        "Compare device throughput for one camera quietly producing outliers.",
        "Review stale sessions monthly and finish or reject them honestly.",
        "Watch accepted coverage by crop; neglected crops hide in averages.",
        "Revisit the damage ceiling only with evidence, never to clear a queue.",
        "Audit a sample of accepted sessions against their image checksums yearly.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "imaging session": "One photographic sitting over a sample drawn from "
    "one lot, on one device, for one stated purpose; the unit every "
    "measurement and verdict attaches to.",
    "seeds imaged": "How many seeds were placed in frame for the session. "
    "It caps every trait's sample count and cannot exceed the lot quantity.",
    "sample count": "How many seeds one trait summary was actually read "
    "from, which may be fewer than were photographed when segmentation fails.",
    "image checksum": "The sha256 digest of the image set, recorded at "
    "capture so later analysis can prove it read the same pictures.",
    "purpose": "The question the sitting was booked to answer -- sizing, "
    "colour, damage, purity, or identification -- fixed at planning.",
    "length_mm": "Mean longest axis of the seed in millimetres, one of "
    "the three traits acceptance requires.",
    "width_mm": "Mean shortest axis across the seed in millimetres; read "
    "beside length, since either dimension alone flatters odd shapes.",
    "area_mm2": "Mean projected area the camera sees, in square "
    "millimetres; sensitive to blur and to seeds resting on edge.",
    "roundness": "Shape index from 0 to 1, where 1.0 is a circle; squat "
    "and elongated seed of equal area separate cleanly on this trait.",
    "colour_score": "Colour read against the session's reference card on "
    "a 0..100 scale; drifting scores can mean ageing seed or a fading card.",
    "damage_percent": "Share of imaged seed showing visible damage -- "
    "cracked coat, borehole, shrivelling -- as a mean percent of the sample.",
    "damage ceiling": "The mean damage share, ten percent, above which "
    "acceptance needs a recorded waiver reason instead of a quiet click.",
    "waiver": "A written reason accepting a session whose damage mean "
    "sits over the ceiling, kept in the notes beside the figure it excuses.",
    "coefficient of variation": "Stddev as a percent of the mean, the "
    "scale-free spread that lets a millimetre trait and a score be "
    "judged for uniformity on the same terms.",
    "uniformity flag": "Raised when a trait's coefficient of variation "
    "passes twenty-five percent; it asks for a look, it does not veto.",
    "required traits": "Length, width, and damage together -- the minimum "
    "evidence an accepted session must carry, whatever else it measured.",
    "stale session": "A planned or captured session older than thirty "
    "days, whose lot, operator, or file path may no longer match the record.",
    "coverage": "The share of live lots carrying an accepted session; "
    "pictures without a verdict count as awaiting, not as covered.",
    "accepted evidence": "Trait summaries a curator can cite, frozen at acceptance.",
    "attrition": "Seeds photographed but not read for a trait, kept visible per trait.",
    "bench camera": "An unregistered device named in plain text on the session.",
    "borehole": "Insect exit hole in the seed coat, counted as visible damage.",
    "colour card": "Reference card photographed in the same light as the sample.",
    "cracked coat": "Split seed coat from threshing or handling, counted as damage.",
    "device throughput": "Sessions and seeds imaged per device over a window.",
    "foreign seed": "Seed of another species or accession visible in the frame.",
    "frame": "One captured image; sessions hold a set hashed together.",
    "identification session": "Sitting building reference images for unknown packets.",
    "lot history": "Every session ever run over one lot, accepted or not.",
    "mean value": "Average of one trait over the seeds actually read for it.",
    "purity session": "Sitting hunting foreign seed in the sample frame.",
    "reference image": "Accepted picture staff compare unknown packets against.",
    "rejection reason": "Why pictures could not be trusted, kept on the session.",
    "sample": "Seed drawn from the lot for one sitting, returned afterwards.",
    "scale bar": "Ruler in frame, in the seed plane, anchoring millimetre traits.",
    "segmentation": "Software separating seed outlines from tray background.",
    "session code": "The sitting's name, written on tray label and record alike.",
    "shrivelled kernel": "Underfilled seed counted among visible damage signs.",
    "sizing session": "Sitting measuring dimensions for sowing-rate arithmetic.",
    "stale capture": "Pictures older than the stale window without trait summaries.",
    "stddev": "Spread of one trait around its mean, in the trait's own units.",
    "thin sample": "Fewer seeds than the small-sample floor; means earn less trust.",
    "trait summary": "Mean, min, max, stddev, and sample count for one trait.",
    "uniformity": "How alike seeds are on a trait, judged by variation percent.",
    "unit slip": "Millimetres recorded as centimetres or the reverse; jumps expose it.",
    "awaiting acceptance": "Analysed session still owing its accept or reject verdict.",
    "damage queue": "Sessions whose damage mean needs a waiver or cleaning decision.",
    "never imaged": "Live lots with no session at all, named in coverage reports.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can I not plan a session for next week?",
        "The session date must already have arrived. A plan records a "
        "sitting being set up over seed drawn today; dating it ahead would "
        "describe a lot that may change before the shutter fires, and in "
        "practice a future date is a typing slip far more often than a diary.",
    ),
    (
        "The camera is not in the equipment registry. Can I still image?",
        "Yes. The device name is text -- a registry code or a bench name -- "
        "and unregistered devices pass. A name that resolves to retired "
        "equipment is refused, because that is a certain error rather than "
        "an incomplete registry.",
    ),
    (
        "Segmentation only read 160 of my 200 seeds. What do I record?",
        "Record the trait with a sample count of 160. Sample counts are "
        "per trait precisely so attrition stays visible; claiming 200 "
        "would lend the mean confidence the pictures never earned, and "
        "the count can never exceed the seeds imaged.",
    ),
    (
        "I re-ran the analysis with better settings. Now what?",
        "Record the trait again while the session is captured or analysed; "
        "the new summary replaces the old row and the audit entry names "
        "the superseded mean. After acceptance the numbers freeze, and "
        "better analysis becomes a new session instead.",
    ),
    (
        "Damage came back at fourteen percent. Must I reject the session?",
        "No -- high damage is a finding, not a flaw in the sitting. "
        "Acceptance above the ten percent ceiling needs a waiver reason "
        "written on the session; reject only when the pictures or their "
        "reading cannot be trusted.",
    ),
    (
        "A trait is flagged non-uniform. Does that block acceptance?",
        "No. The flag means variation passed a quarter of the mean, which "
        "a landrace may do honestly. Look at it, decide whether the "
        "packet might be mixed, note the decision, and accept on the "
        "required traits and damage gate as usual.",
    ),
    (
        "Why does acceptance demand length, width, and damage specifically?",
        "Length and width together describe size -- either alone flatters "
        "elongated or squat seed -- and damage is the trait with cleaning "
        "and distribution consequences. Area, roundness, and colour "
        "enrich the evidence but cannot substitute for a missing one.",
    ),
    (
        "The lot was imaged last year. Why does coverage call it awaiting?",
        "Coverage counts accepted sessions. Pictures that were captured or "
        "analysed but never judged, or a session that was rejected, leave "
        "the lot without imaging evidence a curator can cite -- the "
        "awaiting list exists so that verdict backlog stays visible.",
    ),
    (
        "Can imaging replace a germination test?",
        "No. Imaging describes how seed looks; germination says whether it lives."
        "Cracked, shrivelled seed often fails, but plump seed can be dead, so the two"
        "evidences complement rather than substitute.",
    ),
    (
        "Why record the checksum if images live outside the database?",
        "The digest proves which pictures the trait summaries were read from. If files"
        "move or are re-exported, re-hashing shows whether analysis still describes the"
        "same evidence.",
    ),
    (
        "What sample size should I aim for?",
        "At least fifty seeds where the lot allows, more for damage and purity"
        "questions where rare events matter. The register caps the sample at lot"
        "quantity and grades thin samples down.",
    ),
    (
        "Damage is exactly ten percent. Waiver needed?",
        "No. The ceiling refuses acceptance only above ten percent mean damage. Exactly"
        "at the ceiling accepts cleanly, though the figure still deserves a reading in"
        "the notes.",
    ),
    (
        "Why are trait ranges enforced in the schema too?",
        "Domain checks give friendly refusals; schema checks stop any other writer"
        "storing a roundness of 4 or a negative length. Evidence tables defend"
        "themselves at both layers.",
    ),
    (
        "Can I measure more traits after analysis?",
        "Yes, while the session is captured or analysed. Recording a trait replaces its"
        "earlier summary openly; after acceptance the evidence freezes and new traits"
        "mean a new session.",
    ),
    (
        "The operator changed mid-batch. Does it matter?",
        "Record who ran each session honestly. Throughput and quality reports group by"
        "operator, and a new operator's first sittings deserve a second look at damage"
        "scoring.",
    ),
    (
        "Colour score dropped since last year. Is the seed ageing?",
        "Maybe, or the card faded or the lamp changed. Compare against the card"
        "photographed in the same light before blaming the seed; that is what the card"
        "is for.",
    ),
    (
        "Why does coverage count only accepted sessions?",
        "Because only accepted numbers can be cited in distribution and cleaning"
        "decisions. Captured or analysed sessions are work in progress, listed as"
        "awaiting so the backlog stays visible.",
    ),
    (
        "A purity session found foreign seed. Now what?",
        "Note it on the session, accept the evidence if the pictures are sound, and"
        "route the lot to cleaning or re-identification. Imaging found the problem; it"
        "does not fix the packet.",
    ),
    (
        "Can a discarded lot be imaged for the record?",
        "No. Discarded lots refuse new sessions; imaging seed that has left the"
        "collection creates evidence nobody can act on. Historical sessions remain"
        "readable.",
    ),
    (
        "What makes a session go stale?",
        "Thirty days planned or captured without progress. Context rots: operators move"
        "on, file paths change, lots get distributed. Finish it, reject it, or explain"
        "it in the quality queue.",
    ),
    (
        "Why is device name free text instead of a foreign key?",
        "Bench cameras exist outside the registry and should not block work. A name"
        "resolving to retired equipment refuses, catching the certain error without"
        "forcing registration first.",
    ),
    (
        "How are accession trait means weighted?",
        "By sample count, over accepted sessions only. A mean read from two hundred"
        "seeds outweighs one from fifty, and unaccepted numbers never enter the"
        "accession's evidence.",
    ),
    (
        "Segmentation keeps merging touching seeds. Accept anyway?",
        "Re-spread and recapture if the sample is still out. Merged outlines inflate"
        "area and length; accepting known-bad segmentation poisons every later"
        "comparison.",
    ),
    (
        "Who should accept a session: operator or curator?",
        "Whoever can defend the numbers. Small teams accept their own work with the"
        "gates as guardrails; damage waivers deserve a second pair of eyes where"
        "staffing allows.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
