"""Climate screening checklists: bench discipline as data.

Most screening failures are procedural, not biological: controls
unpaired, intensities drifted, replicates mislabelled. These
checklists state the discipline for each phase of a run in the
order it is performed, served through the CLI so the bench copy
and the register copy cannot drift apart.

How to use this module in practice:

- Print the planning checklist when a protocol is proposed, and
  attach the completed copy to the protocol record notes.
- Pin the sowing checklist at the bench for the first run under
  any new protocol, when label discipline is still forming.
- Read the scoring checklist aloud at scorer calibration, where
  paired-control discipline is agreed before plants are touched.
- Work the completion checklist before pressing complete; the
  register refuses unpaired scores, but reasons are cheaper here.
- Quote the interpretation checklist in distribution paperwork
  wherever a tolerance index is cited to recipients.
- Consult trait guidance when a trait is scored for the first
  time in a season, not after its scores look inconsistent.
- Consult environment guidance when moving a protocol between
  chamber, greenhouse, field, and laboratory settings.
- Consult failure-mode guidance at the moment something goes
  wrong, while discard-versus-fail decisions are still honest.
- Teach the glossary to new operators before their first run,
  so index, band, and parity mean the same to everyone.
- Answer recurring questions from the FAQ and add new ones here
  when the same question is asked a second season running.
"""

from sementa.errors import ValidationError
from sementa.store import Store

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "planning": (
        "Confirm the protocol is active and its intensity bounds fit the target environment.",
        "Name the control accession before sowing, not after scores look odd.",
        "Check the lot has enough seed for every replicate plus a resowing margin.",
        "Book bench capacity for the protocol duration plus the overdue grace period.",
        "Record the operator who will own scoring, not just sowing.",
        "State the planned date and the environment in the run record.",
        "Verify the accession is live and not quarantined before committing seed.",
        "Agree which traits will be scored and on which scale direction.",
    ),
    "sowing": (
        "Label every replicate plot with run code and replicate number before filling.",
        "Sow control plots interleaved with test plots, never on a separate bench.",
        "Record the sowing date the same day; backdating breaks score validation.",
        "Note seed lot provenance on the run even though seed is not deducted.",
        "Photograph the bench layout if the facility allows it.",
        "Check irrigation lines reach every replicate equally.",
        "Confirm the applied intensity setting against the protocol bounds.",
        "Start the run in the register so scoring is unlocked.",
    ),
    "scoring": (
        "Score test and paired control plots in the same session, in random order.",
        "Use the protocol scale exactly; do not rescale damage scores mid-run.",
        "Record scorer identity for every score, not just the run operator.",
        "Discard misread scores with a reason instead of overwriting them.",
        "Score every replicate for every planned trait before completing.",
        "Pair every score with its control value or expect completion refusal.",
        "Note bench incidents in run notes while memory is fresh.",
        "Rescore a replicate only after discarding the misread entry.",
    ),
    "completion": (
        "Verify every replicate is covered and every score control-paired.",
        "Read the tolerance index against the bands before announcing results.",
        "Check trait contributions for a single trait carrying the index.",
        "Compare against repeat runs for repeatability before quoting.",
        "Record the finished date as the scoring-off date, not data entry date.",
        "Fail or cancel with a reason rather than leaving runs running forever.",
        "File the screening certificate with any seed distribution claim.",
        "Update the priority queue: coverage gaps move after every scored run.",
    ),
    "interpretation": (
        "Quote the index with its protocol, intensity, and control context.",
        "Never read the index as percentage survival or yield.",
        "Label analogue-inferred tolerance as inference, not measurement.",
        "Label single-intensity predictions as extrapolation when applied elsewhere.",
        "Check evidence quality grade before using a claim in a crossing plan.",
        "Treat sensitive results as information, not failure of the accession.",
        "Remember bands compare against this control, not an absolute standard.",
        "Screen again when repeatability is poor instead of averaging disagreement away.",
    ),
}


def checklist(store: Store, phase: str) -> dict[str, object]:
    """Ordered bench checklist for one phase of a screening run."""
    if phase not in _CHECKLISTS:
        raise ValidationError(f"phase must be one of {', '.join(sorted(_CHECKLISTS))}: {phase!r}")
    return {
        "phase": phase,
        "steps": [
            {"step": number, "instruction": instruction}
            for number, instruction in enumerate(_CHECKLISTS[phase], start=1)
        ],
        "step_count": len(_CHECKLISTS[phase]),
    }


def all_checklists(store: Store) -> dict[str, object]:
    """Every phase checklist, in run order, for training material."""
    return {
        "phases": list(_CHECKLISTS),
        "checklists": [checklist(store, phase) for phase in _CHECKLISTS],
        "total_steps": sum(len(steps) for steps in _CHECKLISTS.values()),
    }


_TRAIT_GUIDANCE: dict[str, tuple[str, ...]] = {
    "survival": (
        "Count living plants per replicate, not per plot impression.",
        "Record survival after recovery, not at peak stress.",
        "Dead controls invalidate the pairing; note it and resow.",
    ),
    "biomass": (
        "Harvest at the same growth stage across replicates.",
        "Dry weight separates tolerance from water content theatre.",
        "Weigh control biomass the same day as test biomass.",
    ),
    "height": (
        "Measure to the same anatomical point every time.",
        "Height under stress confounds vigour with escape.",
        "Record lodging separately from short stature.",
    ),
    "leaf_damage": (
        "Use the damage scale direction declared on the protocol.",
        "Score the same leaf position on every plant.",
        "Photograph anchor examples for each damage grade.",
    ),
    "chlorophyll": (
        "Calibrate the meter against the control plots daily.",
        "Measure at the same time of day across replicates.",
        "Avoid midrib readings that inflate greenness.",
    ),
    "germination": (
        "Count germination daily until the curve flattens.",
        "Distinguish delayed germination from failed germination.",
        "Keep seed lots for germination traits unprimed unless stated.",
    ),
    "yield": (
        "Yield under stress needs full-season runs; do not shortcut.",
        "Report yield components when total yield is too noisy.",
        "Harvest controls with identical moisture correction.",
    ),
    "root_length": (
        "Wash roots gently; breakage biases tolerant accessions downward.",
        "Measure longest root and total root mass separately.",
        "Root traits need destructive sampling planned in advance.",
    ),
    "wilting": (
        "Score wilting at peak daily stress, consistently timed.",
        "Recovery after watering is a separate, valuable score.",
        "Wilting scores drift with scorer; rotate and calibrate.",
    ),
    "flowering_delay": (
        "Record first flower date per replicate, not plot average guesses.",
        "Delay can be escape or damage; interpret with survival alongside.",
        "Photoperiod differences between benches ruin comparisons.",
    ),
}


def trait_guidance(store: Store, trait: str) -> dict[str, object]:
    """Scoring guidance for one trait, as bench instructions."""
    if trait not in _TRAIT_GUIDANCE:
        raise ValidationError(
            f"trait must be one of {', '.join(sorted(_TRAIT_GUIDANCE))}: {trait!r}"
        )
    return {"trait": trait, "instructions": list(_TRAIT_GUIDANCE[trait])}


_ENVIRONMENT_GUIDANCE: dict[str, tuple[str, ...]] = {
    "growth_chamber": (
        "Log chamber temperature and humidity at scoring, not just setpoints.",
        "Rotate tray positions to cancel shelf gradients.",
        "Chamber runs discriminate well but extrapolate cautiously to field.",
        "Keep door openings brief during heat treatments.",
    ),
    "greenhouse": (
        "Record shading and vent settings alongside applied intensity.",
        "Greenhouse benches near walls run colder; block replicates accordingly.",
        "Pest pressure in greenhouses can masquerade as stress sensitivity.",
        "Irrigation uniformity checks matter more than in chambers.",
    ),
    "field": (
        "Field runs carry weather noise; replication is the only cure.",
        "Record rainfall during the run from the nearest gauge.",
        "Soil variation across the plot needs blocking by replicate.",
        "Field tolerance claims still need control pairing per replicate.",
    ),
    "laboratory": (
        "Laboratory assays suit germination and early vigour traits.",
        "Solution concentrations drift; refresh on a stated schedule.",
        "Petri dish position effects are real; randomise shelf placement.",
        "Lab indices predict field behaviour weakly; label them as such.",
    ),
}


def environment_guidance(store: Store, environment: str) -> dict[str, object]:
    """Bench guidance for one screening environment."""
    if environment not in _ENVIRONMENT_GUIDANCE:
        raise ValidationError(
            "environment must be one of "
            f"{', '.join(sorted(_ENVIRONMENT_GUIDANCE))}: {environment!r}"
        )
    return {"environment": environment, "instructions": list(_ENVIRONMENT_GUIDANCE[environment])}


_FAILURE_MODES: dict[str, tuple[str, ...]] = {
    "control_collapse": (
        "When controls die, the comparison dies with them; fail the run.",
        "Investigate bench causes before resowing the same protocol.",
        "Record control collapse distinctly from accession sensitivity.",
    ),
    "intensity_drift": (
        "Logged intensity is the applied intensity, not the setpoint.",
        "Drift beyond protocol bounds invalidates cross-run comparison.",
        "Recalibrate equipment before the next run under that protocol.",
    ),
    "label_swap": (
        "Suspected label swaps are discarded with reasons, never guessed back.",
        "A swapped replicate poisons pairing for the whole run.",
        "Resow rather than publish indices from doubtful identity.",
    ),
    "pest_outbreak": (
        "Pests are not the imposed stress; treat or fail the run.",
        "Note outbreak timing against scoring dates in run notes.",
        "Quarantine affected benches before neighbouring runs score.",
    ),
    "equipment_failure": (
        "Chamber failures during treatment are recorded with duration.",
        "Short excursions may be noted; long ones fail the run.",
        "Maintenance history belongs with the protocol record.",
    ),
}


def failure_mode_guidance(store: Store, mode: str) -> dict[str, object]:
    """What to do when a screening run goes wrong, by failure mode."""
    if mode not in _FAILURE_MODES:
        raise ValidationError(f"mode must be one of {', '.join(sorted(_FAILURE_MODES))}: {mode!r}")
    return {"mode": mode, "instructions": list(_FAILURE_MODES[mode])}


_GLOSSARY: dict[str, str] = {
    "tolerance_index": "Parity-100 comparison of accession against paired control.",
    "control_pairing": "Each score matched with a control value from the same session.",
    "dose_response": "Slope of tolerance index against applied stress intensity.",
    "coverage_gap": "Origin-relevant stress never screened for an accession.",
    "repeatability": "Agreement of indices across repeat runs of one accession.",
    "analogue": "Accession from a climatically similar origin site.",
    "discrimination": "How well a protocol separates accessions from each other.",
    "evidence_grade": "Quality score behind a tolerance claim, from replication and recency.",
    "scenario": "Bundle of target intensities describing a stated future climate.",
    "bench_capacity": "Replicate plots the facility can hold at one time.",
    "sensitive_crossing": "Intensity where fitted tolerance crosses into sensitive.",
    "breadth": "Number of stresses under which an accession reads tolerant.",
}


def glossary(store: Store) -> dict[str, object]:
    """Climate screening terms as used in this register."""
    return {"terms": [{"term": term, "meaning": meaning} for term, meaning in _GLOSSARY.items()]}


_FAQ: tuple[tuple[str, str], ...] = (
    (
        "Why is 100 parity rather than zero?",
        "Because the index compares against a living control, not absence of stress.",
    ),
    (
        "Can runs under different protocols be compared?",
        "Only through dose response or shared controls; raw indices assume one protocol.",
    ),
    (
        "What if the control outperforms every accession?",
        "Indices below 100 are honest results; check the control is not a different species.",
    ),
    (
        "How many replicates are enough?",
        "Three is the protocol default; evidence grading rewards more.",
    ),
    (
        "Does screening consume seed from the lot?",
        "No; the lot is provenance for the run, quantities are not deducted.",
    ),
    (
        "When should a protocol be retired?",
        "When its discrimination is weak or its treatment no longer matches targets.",
    ),
)


def frequently_asked(store: Store) -> dict[str, object]:
    """Questions every new screening operator asks, answered once."""
    return {"questions": [{"question": question, "answer": answer} for question, answer in _FAQ]}
