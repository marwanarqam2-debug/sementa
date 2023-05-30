"""Expansion-era migrations: longevity through distribution feedback.

Migrations 22-26, split from schema_current.py by era so no file
carries the whole history. Append-only: never edit a released
migration; new migrations land in schema_current.py.
"""

from sementa.schema_types import Migration

EXPANSION_MIGRATIONS: tuple[Migration, ...] = (
    (
        22,
        "seed longevity assessments",
        (
            """
            CREATE TABLE longevity_assessments (
                id INTEGER PRIMARY KEY,
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                assessed_date TEXT NOT NULL,
                method TEXT NOT NULL CHECK (method IN
                    ('ellis_roberts','probit_fit','comparative','expert')),
                initial_viability_percent REAL NOT NULL
                    CHECK (initial_viability_percent > 0
                        AND initial_viability_percent <= 100),
                sigma_years REAL NOT NULL
                    CHECK (sigma_years > 0 AND sigma_years <= 500),
                threshold_percent REAL NOT NULL
                    CHECK (threshold_percent > 0 AND threshold_percent < 100),
                predicted_threshold_date TEXT NOT NULL,
                monitoring_interval_years REAL NOT NULL
                    CHECK (monitoring_interval_years > 0),
                storage_temperature_c REAL
                    CHECK (storage_temperature_c BETWEEN -30 AND 40),
                seed_moisture_percent REAL
                    CHECK (seed_moisture_percent BETWEEN 0 AND 30),
                confidence TEXT NOT NULL DEFAULT 'medium'
                    CHECK (confidence IN ('low','medium','high')),
                assessor TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (threshold_percent < initial_viability_percent)
            )
            """,
            "CREATE INDEX idx_longevity_lot" " ON longevity_assessments(lot_id, assessed_date)",
            "CREATE INDEX idx_longevity_threshold"
            " ON longevity_assessments(predicted_threshold_date)",
        ),
    ),
    (
        23,
        "cryopreservation units and events",
        (
            """
            CREATE TABLE cryo_units (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                material_type TEXT NOT NULL CHECK (material_type IN
                    ('seed','embryo','pollen','shoot_tip','callus','dormant_bud')),
                protocol TEXT NOT NULL, vessel TEXT NOT NULL,
                position TEXT NOT NULL DEFAULT '',
                vials INTEGER NOT NULL CHECK (vials >= 0),
                propagules_per_vial INTEGER CHECK (propagules_per_vial >= 1),
                stored_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'stored'
                    CHECK (status IN ('stored','thawed','discarded','lost')),
                next_check_date TEXT,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE cryo_events (
                id INTEGER PRIMARY KEY,
                unit_id INTEGER NOT NULL REFERENCES cryo_units(id),
                event_date TEXT NOT NULL,
                kind TEXT NOT NULL CHECK (kind IN
                    ('thaw','viability_check','inventory','transfer')),
                vials_used INTEGER NOT NULL DEFAULT 0 CHECK (vials_used >= 0),
                counted_vials INTEGER CHECK (counted_vials >= 0),
                viability_percent REAL CHECK (viability_percent BETWEEN 0 AND 100),
                performed_by TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_cryo_units_accession ON cryo_units(accession_id, status)",
            "CREATE INDEX idx_cryo_events_unit ON cryo_events(unit_id, event_date)",
        ),
    ),
    (
        24,
        "community seed banks and seed loans",
        (
            """
            CREATE TABLE community_banks (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL, country TEXT NOT NULL,
                region TEXT NOT NULL DEFAULT '',
                contact_name TEXT NOT NULL DEFAULT '',
                contact_email TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','suspended','closed')),
                founded_year INTEGER CHECK (founded_year BETWEEN 1900 AND 2100),
                member_households INTEGER CHECK (member_households >= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE seed_loans (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                bank_id INTEGER NOT NULL REFERENCES community_banks(id),
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                lot_id INTEGER REFERENCES seed_lots(id),
                quantity_seeds INTEGER NOT NULL CHECK (quantity_seeds >= 1),
                returned_seeds INTEGER NOT NULL DEFAULT 0
                    CHECK (returned_seeds >= 0),
                loan_date TEXT NOT NULL, due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'outstanding'
                    CHECK (status IN ('outstanding','returned','written_off')),
                purpose TEXT NOT NULL DEFAULT 'planting'
                    CHECK (purpose IN
                        ('planting','multiplication','conservation','education')),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (due_date >= loan_date)
            )
            """,
            "CREATE INDEX idx_loans_bank ON seed_loans(bank_id, status)",
            "CREATE INDEX idx_loans_due ON seed_loans(status, due_date)",
        ),
    ),
    (
        25,
        "field trials and observations",
        (
            """
            CREATE TABLE field_trials (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                site_name TEXT NOT NULL, country TEXT NOT NULL,
                season_year INTEGER NOT NULL CHECK (season_year BETWEEN 1950 AND 2100),
                purpose TEXT NOT NULL DEFAULT 'evaluation'
                    CHECK (purpose IN
                        ('characterization','evaluation','regeneration_support')),
                replicates INTEGER NOT NULL DEFAULT 3
                    CHECK (replicates BETWEEN 1 AND 100),
                plot_size_m2 REAL CHECK (plot_size_m2 > 0),
                isolation TEXT NOT NULL DEFAULT 'distance',
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN
                        ('planned','sown','growing','harvested','failed','cancelled')),
                sowing_date TEXT, harvest_date TEXT,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (harvest_date IS NULL OR sowing_date IS NULL
                    OR harvest_date >= sowing_date)
            )
            """,
            """
            CREATE TABLE trial_observations (
                id INTEGER PRIMARY KEY,
                trial_id INTEGER NOT NULL REFERENCES field_trials(id),
                observation_date TEXT NOT NULL,
                emergence_percent REAL CHECK (emergence_percent BETWEEN 0 AND 100),
                flowering_percent REAL CHECK (flowering_percent BETWEEN 0 AND 100),
                pollinator_visits_per_hour REAL
                    CHECK (pollinator_visits_per_hour >= 0),
                seed_set_percent REAL CHECK (seed_set_percent BETWEEN 0 AND 100),
                yield_grams REAL CHECK (yield_grams >= 0),
                plant_count INTEGER CHECK (plant_count >= 0),
                observer TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_trials_accession ON field_trials(accession_id, season_year)",
            "CREATE INDEX idx_observations_trial"
            " ON trial_observations(trial_id, observation_date)",
        ),
    ),
    (
        26,
        "distribution feedback reports",
        (
            """
            CREATE TABLE distribution_feedback (
                id INTEGER PRIMARY KEY,
                request_id INTEGER NOT NULL
                    REFERENCES distribution_requests(id),
                reported_date TEXT NOT NULL,
                stage TEXT NOT NULL DEFAULT 'arrival'
                    CHECK (stage IN ('arrival','growing','final')),
                condition TEXT NOT NULL DEFAULT 'good'
                    CHECK (condition IN
                        ('good','damaged','poor','not_received')),
                germination_percent REAL
                    CHECK (germination_percent BETWEEN 0 AND 100),
                plants_established INTEGER CHECK (plants_established >= 0),
                use_outcome TEXT NOT NULL DEFAULT 'not_yet_used'
                    CHECK (use_outcome IN
                        ('not_yet_used','research','breeding','conservation',
                         'education','commercial','failed')),
                satisfaction INTEGER CHECK (satisfaction BETWEEN 1 AND 5),
                reporter TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_feedback_request" " ON distribution_feedback(request_id, stage)",
        ),
    ),
)
