"""Glasshouse guidance: bench discipline as checklists and answers.

Bench allocation fails socially before it fails arithmetically:
requests lodged in corridors, confirmations given from memory of
an empty room last month, maintenance scheduled over a quarantine
grow-out because the room status was read and the bookings were
not. These checklists follow a booking from ask to cleared bench
so the small jobs -- preview before confirming, activate inside
the window, complete when plants come off -- happen in the order
the records expect, and the questions answer what new glasshouse
staff ask first.

The recurring theme is that requested, confirmed, and active are
different kinds of truth. A request is a need stated; a
confirmation is a promise the arithmetic supports; activation is
plants physically on benches. Collapsing any two of them -- treating
a request as a reservation, or a confirmation as occupancy --
produces the double-promised bench and the room that is full on
paper and empty in fact. Every checklist below keeps the three
apart and names the report that reads each one.
"""

from sementa import guidance

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "compartment_setup": (
        "Count benches physically in the room; do not copy the plan.",
        "Measure total bench area and record it beside the count.",
        "Choose the climate zone the room actually holds, not the target.",
        "Note fixed obstructions: tanks, heaters, unusable bench ends.",
        "Create the compartment open only if confirmations may start.",
        "Check area per bench against similar rooms for record errors.",
        "Tell requesters the code; bookings name rooms by code in speech.",
        "Record bench area from measurement, not the building plan.",
        "Note shading, vents, and door swings in compartment notes.",
        "Photograph the empty room for the estate record.",
        "Record the water source and drainage for the room.",
        "Name the person who can declare the room closed.",
        "Check backup heating and alarms before first bookings.",
        "Record light levels where shade cloth changes the regime.",
        "Note bench height limits for tall crops in the room notes.",
        "Review the room record after any refit or bench removal.",
        "Map cold and hot spots with loggers at canopy height for a "
        "full day-night cycle before first use; a single wall sensor "
        "beside the heater can hide a frost pocket at the far bench end "
        "where seedlings actually sit.",
        "Test vent, shade, heating and fogging interlocks together, "
        "including what each does on power loss and restoration; vents "
        "that fail shut on a sunny morning cook a room faster than any "
        "booking error.",
        "Prove each irrigation zone separately for pressure, emitter "
        "uniformity and drainage, and check that runoff does not pool "
        "under benches, where standing water breeds shore flies and "
        "carries root pathogens bench to bench.",
        "Designate a quarantine bench end with its own tools, watering "
        "can, waste route and foot dip, physically separated from clean "
        "benches; shared tools walked from suspect material to "
        "regeneration plots undo the isolation the booking promised.",
        "Record light as plants receive it: glazing transmission, "
        "shade- cloth state and photosynthetically active radiation at "
        "bench level in winter and summer, not lamp wattage, so a "
        "photoperiod-sensitive crop is not promised daylength the room "
        "cannot deliver.",
    ),
    "requesting": (
        "State purpose honestly; trial work must not dress as regeneration.",
        "Name the accession when one accession is being grown.",
        "Ask for the benches the plot needs at final spacing, not sowing.",
        "Set start at sowing and end at bench clearing, both inclusive.",
        "Preview the request to see peak load and rival requested asks.",
        "Lodge the request even if the room is in maintenance.",
        "Tell the confirmer the start date; unconfirmed asks age quietly.",
        "State the purpose honestly; quarantine space is not overflow.",
        "Ask for the benches the crop needs at its largest, not sowing size.",
        "Name a requester who answers contention questions quickly.",
        "Say whether isolation from other accessions is required.",
        "Give a fallback window when the first choice is flexible.",
        "Warn the confirmer about quarantine separation needs early.",
        "State seed quantity so bench need can be sanity-checked.",
        "Ask early for regeneration; peak season fills months ahead.",
        "Withdraw stale requests instead of leaving them to age.",
        "State the environment, not only the zone: day and night "
        "temperature, humidity or vapour pressure deficit, photoperiod, "
        "any chilling or vernalisation requirement, and whether carbon "
        "dioxide enrichment is wanted or would distort the trial.",
        "Declare the pollination mode -- selfing, wind, insect or hand "
        "-- and whether mesh cages, bagged heads or separation from "
        "cross- compatible neighbours flowering at the same time are "
        "needed; pollen travels further than the bench plan suggests.",
        "Declare where incoming material came from, its seed treatment "
        "and pest history, and whether it needs quarantine inspection "
        "before joining the main benches; imported plants are the "
        "commonest route for whitefly, thrips and root disease.",
        "Give pot size and spacing at each transplant stage with "
        "expected dates, plus final height and trellising, so bench "
        "need grows on paper before canopies close and airflow, and "
        "with it botrytis risk, collapses.",
        "Say how seed will be taken: one destructive harvest, repeated "
        "picking of ripening heads, or bagging against shattering, "
        "since a crop picked daily for a month occupies staff and "
        "benches long after a single-harvest plot would clear.",
    ),
    "confirming": (
        "Read the contention queue before confirming anything new.",
        "Preview the confirmation: peak date, headroom, room status.",
        "Confirm in start-date order unless a decision says otherwise.",
        "Never confirm into maintenance or a closed compartment.",
        "If refused, offer a shifted window using the peak date named.",
        "Tell the requester the promise is made and activation is theirs.",
        "Re-check requested asks starting inside the warning window.",
        "Confirm against peak occupancy, never pairwise sums.",
        "Tell requesters the peak date when confirmation refuses.",
        "Reconfirm after any cancellation frees contested benches.",
        "Check the accession is not deaccessioned before confirming.",
        "Confirm quarantine bookings only into rooms that can isolate.",
        "Record who confirmed, so contention decisions have an owner.",
        "Warn requesters when headroom after confirming is zero.",
        "Re-preview after any neighbouring booking changes window.",
        "Never confirm a booking whose purpose the room cannot serve.",
        "Check neighbours for biological compatibility, not only bench "
        "arithmetic: cross-compatible accessions flowering together, "
        "shared pest hosts, and a spray programme on one bench that "
        "would kill pollinators or scorch the crop beside it.",
        "Refuse or relocate bookings whose environments conflict inside "
        "one room: humidity-loving seedlings beside arid succulents, or "
        "a short- day crop under supplementary lighting installed for "
        "its long-day neighbour, cannot both be honoured.",
        "Reserve the isolation consumables with the benches -- cages, "
        "insect mesh, head bags, sticky traps and dedicated tools -- "
        "and confirm they are not already promised to another plot "
        "flowering in the same weeks.",
        "Confirm staffing for the unglamorous peaks: weekend watering, "
        "daily hand-pollination during a short flowering window, and "
        "pest scouting through holidays; a confirmed bench with nobody "
        "to water it is not a confirmation.",
        "Agree the contingency before it is needed: which room takes "
        "the crop if heating fails or a pest outbreak forces a move, "
        "who may authorise moving quarantine material, and what must "
        "never be moved at all.",
    ),
    "activation": (
        "Activate on the day plants reach the benches, inside the window.",
        "Label benches with booking code, accession, and end date.",
        "Record isolation or quarantine separation in the booking notes.",
        "If sowing slips past the window, cancel and re-request honestly.",
        "Check neighbouring bookings for pollination or pest conflicts.",
        "Confirm watering and climate settings match the zone promised.",
        "Activate the day plants move in, not the planned start.",
        "Label benches with booking codes at activation.",
        "Record accession positions where several share a room.",
        "Count plants in against the accession sown.",
        "Photograph labels where several accessions share benches.",
        "Record bench positions for crossing or isolation plots.",
        "Tell the glasshouse team the expected clearing date.",
        "Check traps and pest monitoring are live in the room.",
        "Note any bench shortfall on day one, not at harvest.",
        "Inspect incoming plants before they join the benches: leaf "
        "undersides, growing points and roots for whitefly, thrips, "
        "scale and root rot, holding suspect material on the quarantine "
        "bench until it is cleared, not after it has shared air with "
        "the collection.",
        "Acclimatise plants moved from growth cabinets, field or "
        "another zone by stepping light, temperature and humidity "
        "toward room conditions over several days; abrupt transfer "
        "scorches leaves and checks growth in ways later blamed on the "
        "accession.",
        "Hang sticky traps at canopy height with trap identities and a "
        "dated zero baseline recorded, so later counts are a trend per "
        "bench rather than a guess about when an infestation arrived.",
        "Set watering from the substrate, not the calendar: weigh "
        "sample pots at container capacity and at the refill point, "
        "then set irrigation duration and frequency to a measured drain "
        "fraction instead of flooding every bench alike.",
        "Label twice, on the pot and buried in it, and map row "
        "positions where maternal lines or sublots share a bench; a "
        "single fallen label in a crossing block can orphan a whole "
        "family at harvest.",
    ),
    "occupancy_review": (
        "Read occupancy for today and the peak for the coming month.",
        "Name active bookings in maintenance or closed rooms out loud.",
        "Chase confirmed bookings past start that never activated.",
        "List overdue active bookings and agree clearing dates.",
        "Compare requested demand with free benches before new promises.",
        "Check requester load for one team quietly holding the house.",
        "Record decisions on the bookings, not in meeting memory.",
        "Walk rooms weekly against the occupancy report.",
        "Flag crowded peaks before isolation space disappears.",
        "Compare bench-days used against purpose mix each season.",
        "Compare requested demand with seasonal sowing plans.",
        "Name rooms where one purpose crowds out all others.",
        "Review utilization by climate zone, not only per room.",
        "Chase bookings active in closed rooms every week.",
        "Publish peak dates so requesters can plan around them.",
        "Reconcile bench counts after any room works finish.",
        "Read the climate log, not the setpoints: duration and depth of "
        "temperature and humidity excursions, night condensation events "
        "and alarm history, since seed set and disease pressure respond "
        "to what plants experienced, not what was intended.",
        "Scout weekly under leaves and in growing points and plot trap "
        "counts per bench over time; a rising count near doors and "
        "vents points to entry through screens, while a hotspot "
        "mid-room points to an infested plant.",
        "Watch canopy closure against the spacing promised: when leaves "
        "touch, airflow falls, humidity inside the canopy rises and "
        "botrytis and aphids move plant to plant, so spread to extra "
        "benches before disease makes the decision.",
        "Check feed and drain water for electrical conductivity and pH "
        "drift, blocked emitters and algae in lines and tanks; salt "
        "build-up in pots shows first as marginal leaf scorch that is "
        "easily misread as nutrient deficiency.",
        "Re-check flowering dates of neighbouring plots against the "
        "isolation plan as the season moves; a neighbour brought "
        "forward by a warm spell can shed pollen into a crossing block "
        "whose cages were timed for a later overlap.",
    ),
    "maintenance": (
        "List active and confirmed bookings before scheduling works.",
        "Set the compartment to maintenance so confirmations stop.",
        "Agree with each active requester: stay, move, or clear early.",
        "Never cancel growing bookings to make a works schedule tidy.",
        "Reopen only when climate control holds the zone again.",
        "Work the contention queue once the room reopens, oldest first.",
        "Book maintenance windows around active crops, not through them.",
        "Name active bookings in the works notice for the room.",
        "Reopen only after climate controls prove stable again.",
        "Agree pest treatment access while crops remain inside.",
        "Keep watering and alarms running for active bookings.",
        "Record the works reason in the compartment notes.",
        "Warn confirmed requesters their activation still stands.",
        "Inspect benches and drains before reopening the room.",
        "Clear the contention queue in start-date order on reopening.",
        "Deep-clean between occupants: remove algae and crop debris, "
        "disinfect benches and floors, replace capillary matting and "
        "clear drains, because resting spores and fungus-gnat larvae in "
        "wet debris carry straight into the next crop.",
        "Inspect insect screens, door seals and vent gaps as pest "
        "infrastructure, not building fabric; a torn screen or a door "
        "that does not self-close is an open invitation to whitefly and "
        "moths however good the booking records are.",
        "Calibrate temperature and humidity sensors against a reference "
        "instrument at canopy height, clean glazing and shade cloth, "
        "and replace ageing lamps on measured output, since drifted "
        "sensors and dim lamps quietly change the regime every booking "
        "assumed.",
        "Flush and descale irrigation lines, check backflow prevention "
        "and clean header tanks where biofilm builds up; contaminated "
        "irrigation water distributes Pythium and bacterial pathogens "
        "to every pot on the zone at once.",
        "Use empty periods deliberately for pest eradication: remove "
        "weed hosts under benches, consider a heat or fallow break, and "
        "keep traps running in the empty room so restocking waits until "
        "counts show the room is actually clean.",
    ),
    "completion": (
        "Complete the day benches are cleared, not at month end.",
        "Remove labels, compost, and suspect material with the plants.",
        "Note pest or disease findings against the accession grown.",
        "If the window elapsed unactivated, complete it as elapsed.",
        "Cancel instead when the need died; give the real reason.",
        "Check the contention queue: freed benches may fit a waiting ask.",
        "Complete bookings the day benches clear, not at month end.",
        "Record overrun reasons where the next requester can learn.",
        "Clean and disinfect benches between occupants.",
        "Harvest seed into labelled packets before clearing benches.",
        "Record final plant counts against the booking purpose.",
        "Report contamination or crossing incidents the same day.",
        "Leave benches empty and clean for the next occupant.",
        "Close the booking even when the crop failed entirely.",
        "Tell waiting requesters freed benches are available again.",
        "Harvest seed at maturity before shattering, lodging or mould "
        "takes it, bagging heads where seed sheds unevenly and keeping "
        "maternal plants separate where equal family contribution "
        "matters for the regenerated lot.",
        "Bag infested or diseased material sealed at the bench and "
        "remove it by the waste route, never through clean rooms to "
        "compost; note the pest against the room so the next occupant "
        "gets a fallow or treatment first.",
        "Reconcile final plant counts, losses and their causes, and "
        "seed yield per plant against the labels and packets leaving "
        "the bench; unexplained missing plants at clearing become "
        "identity doubts in the stored lot.",
        "Strip roots and substrate and check bench drains and floor "
        "cracks for volunteer seedlings, which otherwise emerge inside "
        "the next accession's pots as convincing, wrongly identified "
        "contaminants.",
        "Record the environment actually achieved -- degree-days, "
        "photoperiod, major excursions, pest treatments -- beside the "
        "harvest, so poor seed set or low germination can be read "
        "against conditions rather than blamed on the accession alone.",
    ),
    "contention": (
        "Read shortfall and peak date before discussing whose need wins.",
        "Try shifting the window past the peak before trimming benches.",
        "Try another compartment in the same climate zone.",
        "Split the plot across rooms only if isolation allows it.",
        "Decide rival requested asks openly; first-come is the default.",
        "Record the decision and tell every requester it affects.",
        "Leave losing asks requested; they are next season's evidence.",
        "Offer rival requesters alternative rooms before refusing.",
        "Split large asks across rooms only where crops allow.",
        "Date contention decisions so queues stay auditable.",
        "Publish the queue so requesters see their position.",
        "Prefer regeneration and quarantine over discretionary trials.",
        "Offer bench-days in a colder or warmer room only if suitable.",
        "Record refused asks; repeated contention justifies new space.",
        "Review contention monthly with the glasshouse team.",
        "Never resolve contention by quietly over-confirming.",
        "Rank rival asks by biological deadline as well as purpose: "
        "vernalised plants that must flower now, quarantine material "
        "with a release date, and seed lots whose viability will not "
        "survive another season cannot simply slip a month.",
        "Consider splitting a plot by growth stage, raising seedlings "
        "in a nursery room and moving only flowering plants into "
        "isolation, while pricing in transplant shock and the pest risk "
        "of carrying plants between rooms.",
        "Flatten peaks by staggering sowing dates within a booking "
        "where flowering synchrony allows, rather than confirming every "
        "bench from day one for plants that reach final spacing weeks "
        "apart.",
        "Treat a warmer or brighter room as a biological change, not a "
        "neutral swap: it can advance flowering into a neighbour's "
        "pollen shed, break a vernalisation requirement, or alter seed "
        "dormancy in the harvested lot.",
        "When a trial loses, record what the loss costs -- a season, a "
        "seed lot ageing past regeneration, a quarantine queue -- and "
        "offer real alternatives such as field cages, so repeated "
        "displacement becomes visible evidence, not quiet attrition.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "compartment": "One climate-controlled room with a fixed bench count.",
    "climate zone": "The regime a room holds: tropical, temperate, arid, cold.",
    "bench": "The unit of growing space bookings reserve, counted per room.",
    "bench area": "Total bench footprint in square metres, beside the count.",
    "booking": "Benches asked for or promised over one inclusive window.",
    "requested": "An ask lodged; it fences nothing until confirmed.",
    "confirmed": "A promise the peak-overlap arithmetic supports.",
    "active": "Plants physically on the benches inside the window.",
    "completed": "Benches cleared, or a confirmed window elapsed unused.",
    "cancelled": "Withdrawn or ended early, always with a recorded reason.",
    "fenced benches": "Benches held by confirmed and active bookings.",
    "peak occupancy": "The busiest single day of a window, by fenced benches.",
    "headroom": "Benches a further whole-window booking could still take.",
    "bench-day": "One bench for one day; the unit utilization counts in.",
    "utilization": "Committed bench-days over capacity bench-days, clipped.",
    "contention": "Requested asks that cannot confirm as things stand.",
    "overdue": "Active past the booked end; grace runs before escalation.",
    "warning window": "Days before a start when reports name it for preparation.",
    "bench-days": "Benches multiplied by days, the unit utilization is counted in.",
    "contention queue": "Requested bookings that cannot confirm against peak occupancy.",
    "crowded peak": "Peak occupancy at or over the crowded threshold, leaving no slack.",
    "free benches": "Bench count minus peak occupancy over a stated window.",
    "overdue active": "Booking still growing past its end date and grace.",
    "requester load": "Benches and bookings held per requester across the estate.",
    "activation window": "The booked days inside which a confirmed booking may start.",
    "bench count": "How many benches a compartment holds; the capacity unit.",
    "climate regime": "Temperature, humidity, and light a room is run to hold.",
    "confirmed promise": "Benches fenced for a window not yet activated.",
    "elapsed booking": "A confirmed window that passed without activation.",
    "estate": "All compartments together, read as one glasshouse.",
    "fencing": "Holding benches so no other confirmation can take them.",
    "grace period": "Days past end date before overdue bookings escalate.",
    "headroom after": "Benches still free on the peak day once a booking confirms.",
    "isolation": "Separation keeping accessions from crossing or infecting.",
    "peak date": "The day peak occupancy falls on; refusals name it.",
    "purpose mix": "Share of bench-days taken by each booking purpose.",
    "quarantine grow-out": "Isolated growing of material under quarantine rules.",
    "regeneration plot": "Plants grown to refresh a seed lot's viability.",
    "requester": "The person or team answerable for a booking.",
    "rival request": "A requested ask competing for the same benches and days.",
    "room status": "Open, maintenance, or closed; gates new confirmations.",
    "seasonal peak": "The busiest stretch of the sowing calendar each year.",
    "shortfall": "Benches a requested ask lacks on its peak day.",
    "starting soon": "Confirmed bookings beginning inside the warning window.",
    "utilization window": "The date range bench-days are clipped to for a report.",
    "awaiting activation": "Confirmed, start passed, plants not yet recorded in.",
    "bench clearing": "Removing plants and labels so benches return to the pool.",
    "over-confirmation": "Promising more benches than the peak day can hold.",
    "bench label": "Card on the bench naming booking, accession, and end date.",
    "clearing date": "Day benches are emptied and the booking completes.",
    "climate control": "Heating, venting, and shading holding a room's zone.",
    "contention decision": "Recorded choice between rival requested asks.",
    "crop failure": "A booking that grew nothing; still completed honestly.",
    "demand evidence": "Requested asks showing where space is short.",
    "double promise": "Two confirmations fencing the same bench-days.",
    "estate briefing": "Worst-first reading of every compartment's quality.",
    "final spacing": "Bench need at mature size, the honest request size.",
    "forgotten activation": "Confirmed start passed with no plants recorded.",
    "isolation distance": "Separation keeping pollen and pests between plots.",
    "nursery booking": "Young plants raised without a named accession.",
    "occupancy report": "Reserved, requested, and free benches for one day.",
    "overrun": "Active booking past its end date, inside or past grace.",
    "peak season": "Months when sowing demand contests every bench.",
    "plot": "The plants one booking grows on its benches.",
    "preparation list": "Upcoming starts needing benches and labels ready.",
    "quality grade": "Letter from published deductions, worst rooms first.",
    "refit": "Bench or equipment change that alters a room record.",
    "room notes": "Obstructions, shading, and quirks recorded per compartment.",
    "sowing date": "Day seed goes in; usually the booking start.",
    "stale request": "Requested ask nobody has decided for too long.",
    "whole-window fit": "Fitting every day of a window, not just today.",
    "works notice": "Maintenance announcement naming affected bookings.",
    "vapour pressure deficit": "Drying power of air at leaf temperature; drives transpiration "
    "and condensation risk better than relative humidity alone.",
    "dew-point margin": "Gap between leaf or glazing temperature and dew point; when it "
    "closes, water condenses on leaves and disease follows.",
    "thermal screen": "Retractable insulating layer under the roof that cuts night "
    "heat loss but can trap humidity against the crop.",
    "supplementary lighting": "Lamps extending daylength or topping up winter light; the two "
    "jobs need different intensities and timings.",
    "photoperiod": "Daylength a plant perceives, including night breaks; controls "
    "flowering in short-day and long-day species.",
    "carbon dioxide enrichment": "Raising CO2 above ambient to lift photosynthesis, wasted when "
    "vents stand open and pointless in low light.",
    "fertigation": "Feeding dissolved fertiliser through irrigation, judged by "
    "feed and drain conductivity rather than recipe alone.",
    "drain fraction": "Share of applied irrigation leaving the pot; too little "
    "accumulates salts, too much wastes feed and waterlogs roots.",
    "electrical conductivity": "Measure of dissolved salts in feed or drain water; rising "
    "drain values warn of fertiliser build-up in the substrate.",
    "sticky trap": "Coloured adhesive card at canopy height monitoring flying "
    "pests; counts are trends per trap-week, not absolute "
    "populations.",
    "biological control agent": "Predator, parasitoid or pathogen released against a pest, "
    "needing compatible sprays and time to establish.",
    "banker plant": "Non-crop plant sustaining biological control agents between "
    "pest outbreaks so predators are present when pests arrive.",
    "pest scouting": "Systematic inspection of leaf undersides and growing points on "
    "a fixed route, recorded by bench and date.",
    "hygiene lock": "Entry routine of foot dip, hand washing and tool change that "
    "stops pests and pathogens travelling on people.",
    "capillary matting": "Water-holding bench covering wicking moisture into pots; also "
    "a reservoir for algae, fungus gnats and root pathogens.",
    "ebb-and-flow bench": "Bench flooded then drained to water pots from below, efficient "
    "but able to spread root disease through shared water.",
    "insect mesh": "Screen over vents and cages excluding pests or pollen vectors; "
    "aperture must match the insect, and fine mesh cuts airflow.",
    "hand-pollination cage": "Mesh enclosure keeping foreign pollen and insects off a plot "
    "while staff pollinate by hand inside it.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Does a requested booking hold benches for me?",
        "No. A request states a need and shows as contention, but only "
        "confirmation fences benches. Until then another booking that "
        "fits may be confirmed ahead of yours, which is why starts "
        "inside the warning window are chased.",
    ),
    (
        "Why was my booking refused when the room looked half empty?",
        "Confirmation tests the busiest day of your whole window, not "
        "today. The refusal names the peak date; shifting the window "
        "past that peak or trimming benches usually fits.",
    ),
    (
        "Two bookings each overlap mine but never each other. Must both count?",
        "No. The peak is computed day by day, so neighbours on "
        "different days never stack. Pairwise sums would refuse "
        "bookings the room can genuinely hold.",
    ),
    (
        "The compartment went into maintenance with my plants inside. Now what?",
        "Active bookings keep growing and are named in the dashboard "
        "until they complete or cancel. Maintenance stops new "
        "confirmations; it does not evict plants or break promises "
        "already confirmed.",
    ),
    (
        "Can I activate before my start date if benches look free?",
        "No. Early activation fences days nobody promised you. Cancel "
        "and re-request with the real window, or wait for the start "
        "date; the record must match the benches.",
    ),
    (
        "My confirmed window passed and I never sowed. Complete or cancel?",
        "Complete it as elapsed once the window has fully passed; the "
        "record then says the promise lapsed unused. Cancel with a "
        "reason when the need itself died before the window.",
    ),
    (
        "Plants will overrun the end date by a few days. Is that a crisis?",
        "Overruns list as overdue immediately, but the dashboard "
        "escalates only beyond the grace period. Complete when benches "
        "clear; if the overrun grows, talk to whoever holds the next "
        "promise on those benches.",
    ),
    (
        "Why record bench area if capacity is counted in benches?",
        "Benches differ: wide benches take tall regeneration plots "
        "narrow ones cannot. Area per bench also exposes rooms whose "
        "records drifted from the physical house.",
    ),
    (
        "Why does confirmation use peak occupancy, not total benches booked?",
        "Bookings overlap on some days and not others. The peak day is "
        "the only day the room must actually hold; pairwise sums refuse "
        "bookings that never share a bench-day.",
    ),
    (
        "Can plants stay during maintenance?",
        "Active bookings keep growing and are named in the dashboard; "
        "maintenance refuses new confirmations, it does not evict "
        "crops. Confirmed promises made while open may still activate.",
    ),
    (
        "What happens to a confirmed booking nobody activates?",
        "Inside its window it must activate or cancel. Once the window "
        "has fully passed it may complete as elapsed, so forgotten "
        "activations stay visible instead of silently expiring.",
    ),
    (
        "Does bench area gate capacity?",
        "No. Benches are the capacity unit; area is recorded for "
        "plausibility and planning, and implausible area per bench "
        "costs quality points until the room is re-measured.",
    ),
    (
        "Can one booking span two compartments?",
        "No. A booking names one compartment, because peak occupancy is "
        "a per-roompromise. Split the plot into two bookings, one per "
        "room, and say in the notesthat they are one crop.",
    ),
    (
        "Why do requested bookings appear in occupancy at all?",
        "They show demand, not occupancy: reserved benches count "
        "confirmed and activeonly, while requested benches are reported "
        "beside them so contention isvisible before it becomes a "
        "refusal.",
    ),
    (
        "A room is closed but my confirmed start is tomorrow. Must I cancel?",
        "No. Closure stops new confirmations, not promises already "
        "made. You mayactivate inside your window; the dashboard names "
        "active bookings in closedrooms until they finish.",
    ),
    (
        "How are bench-days clipped in utilization?",
        "Only the overlap between a booking window and the report "
        "window counts,multiplied by benches reserved. A booking half "
        "inside the window contributeshalf its bench-days.",
    ),
    (
        "What makes a compartment record lose quality points?",
        "Implausible bench area, missing notes, bookings active in "
        "closed rooms, andstale requested asks all deduct. The quality "
        "report names each deduction sothe fix is obvious.",
    ),
    (
        "Can I extend a booking that is already active?",
        "Windows are fixed once confirmed, because other promises were "
        "made againstthem. Complete or cancel honestly and lodge a new "
        "request for the extra days;contention then decides fairly.",
    ),
    (
        "Why must the accession exist before I book for it?",
        "A booking for a deaccessioned or unknown accession grows seed "
        "nobody owns.Naming the accession ties benches to material and "
        "lets reports trace plotsback to lots.",
    ),
    (
        "Who decides when two requests contend for the last benches?",
        "The confirmer, openly, using start date, purpose, and "
        "isolation needs. Thequeue shows shortfall and peak date so the "
        "decision is arithmetic first andjudgement second.",
    ),
    (
        "Does cancelling free benches immediately?",
        "Yes. Cancellation removes the fence at once, and the "
        "contention queue shouldbe re-read the same day: a waiting ask "
        "may now confirm.",
    ),
    (
        "What is the difference between maintenance and closed?",
        "Maintenance is planned works with crops possibly inside; "
        "closed is out ofservice. Both refuse new confirmations, and "
        "both name active bookings untilthey clear.",
    ),
    (
        "Why record purpose if benches are benches?",
        "Purpose drives priority in contention and the purpose-mix "
        "report. Quarantineand regeneration cannot simply move rooms; "
        "trials usually can.",
    ),
    (
        "How far ahead should regeneration be requested?",
        "As soon as viability testing says a lot needs refreshing. Peak "
        "seasoncontention is decided months ahead, and late asks queue "
        "behind earlierpromises.",
    ),
    (
        "Why does the dashboard not escalate a full house?",
        "Fullness is the glasshouse working. Attention is reserved for "
        "decisionswaiting: contention, overdue benches, forgotten "
        "activations, and crops inclosed rooms.",
    ),
    (
        "Can a trial booking outrank regeneration in contention?",
        "Only by an open decision recorded with its reason. The default "
        "order is startdate and purpose, with regeneration and "
        "quarantine ahead of discretionarytrials.",
    ),
    (
        "What if my plants need fewer benches than confirmed?",
        "Complete or cancel honestly and re-request the smaller need. "
        "Holding fencedbenches you do not use blocks rivals the queue "
        "can see.",
    ),
    (
        "Why are windows inclusive at both ends?",
        "Plants occupy benches on the start and end days. Inclusive "
        "windows make sharedboundary days count for both neighbours, "
        "which is what the room experiences.",
    ),
    (
        "How is a compartment's quality grade decided?",
        "Published deductions: implausible area, missing notes, stale "
        "requests, activebookings in closed rooms. The portfolio report "
        "lists findings beside everygrade.",
    ),
    (
        "Can maintenance be scheduled over confirmed bookings?",
        "Works can be scheduled, but confirmed promises still activate. "
        "Name affectedbookings in the works notice and agree access for "
        "watering and pest control.",
    ),
    (
        "What does requested demand tell management?",
        "Where space is short, in which climate zone, and for which "
        "purpose. Repeatedcontention is the evidence base for new "
        "glasshouse space.",
    ),
    (
        "Why preview a request that cannot be refused?",
        "Requesting never refuses for capacity, but the preview shows "
        "peak load andrivals, so the ask can be shaped before it joins "
        "the queue.",
    ),
    (
        "A booking completed late. Does the overrun stay visible?",
        "Yes: overdue lists and quality deductions keep the history. "
        "Completing late ishonest; pretending the window fit would "
        "corrupt utilization.",
    ),
    (
        "Can two accessions share one booking?",
        "Only where isolation and labelling keep them distinct, "
        "recorded in the notes.Otherwise book separately so harvest and "
        "incidents trace to one accession.",
    ),
    (
        "What happens when bench count changes after a refit?",
        "Update the compartment record the same day. Confirmations made "
        "against the oldcount stand; new confirmations test against the "
        "new bench count.",
    ),
    (
        "Why name a requester on every booking?",
        "Contention decisions, activation chases, and overrun calls "
        "need a person.Anonymous bookings become nobody's job and age "
        "quietly in the queue.",
    ),
    (
        "Leaves are wet every morning although humidity stays at setpoint. Why?",
        "Condensation follows the dew point, not the humidity reading "
        "alone. At night leaves and glazing cool below the dew point of "
        "room air, especially under a closed thermal screen with still "
        "air. Heating slightly while venting, opening screens before "
        "dawn, spacing for airflow and watering early in the day all "
        "widen the dew-point margin; raising the humidity setpoint to "
        "help seedlings makes the wetting worse.",
    ),
    (
        "Whitefly appeared on one accession. Should the whole room be sprayed?",
        "Not first. Confirm the pest, inspect neighbours and trap "
        "counts to find the extent, isolate or remove the worst plants, "
        "and protect any pollinators and biological control already "
        "working. A blanket spray selects for resistance, kills "
        "predators that were holding other pests down, and may breach "
        "quarantine or seed-treatment rules; targeted treatment of the "
        "hotspot, repeated on the pest's life cycle, usually clears it "
        "with less collateral damage.",
    ),
    (
        "Can flowering plants move to a brighter room mid-booking?",
        "Only as a planned move, not a rescue. Check photoperiod and "
        "temperature change will not abort flowers or shift flowering "
        "into a neighbour's pollen, inspect for pests before carrying "
        "plants through clean rooms, acclimatise to higher light over "
        "days, and move the booking record with the plants so bench "
        "occupancy, labels and harvest identity stay aligned.",
    ),
    (
        "Why did supplementary lighting stop a crop flowering?",
        "Many species read daylength, not total light. Lamps installed "
        "to top up winter photosynthesis also extend the perceived day "
        "and can hold a short-day plant vegetative indefinitely, while "
        "a brief night break can do the same. Separate the jobs: "
        "low-intensity day- extension for photoperiod, high-intensity "
        "top-up for growth, and confirm which the accession actually "
        "needs before confirming the room.",
    ),
    (
        "Is carbon dioxide enrichment worth running all day?",
        "Only while light is strong enough for photosynthesis to use it "
        "and vents are mostly closed. Enriching under open vents or "
        "dull skies vents the gas straight outside, and high CO2 with "
        "low light can close stomata without growth benefit. Tie "
        "injection to measured light and vent position, and keep "
        "staff-safety alarms and limits in the room record.",
    ),
    (
        "Fungus gnats and algae appeared together. What connects them?",
        "Both signal persistently wet surfaces: overwatering, poor "
        "drainage, algae on capillary matting and standing water under "
        "benches. Adults are a nuisance, but larvae graze seedling "
        "roots and both gnats and shore flies carry root pathogens "
        "between pots. Dry the surface between waterings, clear drains, "
        "replace fouled matting and use traps to judge whether numbers "
        "fall before reaching for larvicides.",
    ),
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
