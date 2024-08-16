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
        "No. Early activation fences days nobody promised you. "
        "Cancel and re-request with the real window, or wait for "
        "the start date; the record must match the benches.",
    ),
    (
        "My confirmed window passed and I never sowed. Complete or cancel?",
        "Complete it as elapsed once the window has fully passed; "
        "the record then says the promise lapsed unused. Cancel "
        "with a reason when the need itself died before the window.",
    ),
    (
        "Plants will overrun the end date by a few days. Is that a crisis?",
        "Overruns list as overdue immediately, but the dashboard "
        "escalates only beyond the grace period. Complete when "
        "benches clear; if the overrun grows, talk to whoever "
        "holds the next promise on those benches.",
    ),
    (
        "Why record bench area if capacity is counted in benches?",
        "Benches differ: wide benches take tall regeneration plots "
        "narrow ones cannot. Area per bench also exposes rooms "
        "whose records drifted from the physical house.",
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
        "maintenance refuses new confirmations, it does not evict crops. "
        "Confirmed promises made while open may still activate.",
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
)

checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)

__all__ = ["checklist", "frequently_asked", "glossary"]
