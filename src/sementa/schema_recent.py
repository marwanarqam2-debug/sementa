"""Recent-era migrations: agreements through herbarium vouchers.

Migrations 15-27, split from schema.py by era so no file
carries the whole history. Append-only: never edit a released
migration; corrections are new migrations in schema_recent.py
until it too is split by era.
"""

from sementa.schema_types import Migration

RECENT_MIGRATIONS: tuple[Migration, ...] = (
    (
        15,
        "seed processing batches",
        (
            """
            CREATE TABLE processing_batches (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                lot_id INTEGER REFERENCES seed_lots(id),
                step TEXT NOT NULL CHECK (step IN
                    ('cleaning','drying','sorting','treatment','packaging')),
                status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN
                    ('planned','in_progress','completed','failed')),
                planned_date TEXT NOT NULL, started_date TEXT, completed_date TEXT,
                input_seeds INTEGER NOT NULL CHECK (input_seeds >= 1),
                output_seeds INTEGER CHECK (output_seeds >= 0),
                moisture_before REAL CHECK (moisture_before BETWEEN 0 AND 100),
                moisture_after REAL CHECK (moisture_after BETWEEN 0 AND 100),
                purity_before REAL CHECK (purity_before BETWEEN 0 AND 100),
                purity_after REAL CHECK (purity_after BETWEEN 0 AND 100),
                equipment TEXT NOT NULL DEFAULT '', operator TEXT NOT NULL DEFAULT '',
                failure_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK ((status = 'completed') = (completed_date IS NOT NULL)),
                CHECK ((status = 'failed') = (failure_reason != '')),
                CHECK (status = 'planned' OR started_date IS NOT NULL),
                CHECK (output_seeds IS NULL OR output_seeds <= input_seeds)
            )
            """,
            "CREATE INDEX idx_processing_status ON processing_batches(status, planned_date)",
            "CREATE INDEX idx_processing_accession ON processing_batches(accession_id, step)",
        ),
    ),
    (
        16,
        "equipment registry and calibrations",
        (
            """
            CREATE TABLE equipment (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                kind TEXT NOT NULL CHECK (kind IN
                    ('dryer','cleaner','sorter','balance','germinator',
                     'chamber_sensor','freezer','other')),
                location TEXT NOT NULL DEFAULT '',
                chamber_id INTEGER REFERENCES chambers(id),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','maintenance','retired')),
                acquired_date TEXT,
                calibration_interval_days INTEGER NOT NULL DEFAULT 365
                    CHECK (calibration_interval_days >= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE calibrations (
                id INTEGER PRIMARY KEY,
                equipment_id INTEGER NOT NULL REFERENCES equipment(id),
                calibrated_date TEXT NOT NULL, next_due_date TEXT NOT NULL,
                result TEXT NOT NULL CHECK (result IN ('pass','adjusted','fail')),
                performed_by TEXT NOT NULL DEFAULT '',
                certificate_reference TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (next_due_date > calibrated_date)
            )
            """,
            "CREATE INDEX idx_calibrations_equipment"
            " ON calibrations(equipment_id, calibrated_date)",
            "CREATE INDEX idx_equipment_status ON equipment(status, kind)",
        ),
    ),
    (
        17,
        "taxon synonyms",
        (
            """
            CREATE TABLE taxon_synonyms (
                id INTEGER PRIMARY KEY,
                taxon_id INTEGER NOT NULL REFERENCES taxa(id),
                genus TEXT NOT NULL, species TEXT NOT NULL,
                authority TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL DEFAULT 'heterotypic'
                    CHECK (kind IN ('homotypic','heterotypic','misapplied')),
                source TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (genus, species, authority)
            )
            """,
            "CREATE INDEX idx_synonyms_taxon ON taxon_synonyms(taxon_id)",
            "CREATE INDEX idx_synonyms_name ON taxon_synonyms(genus, species)",
        ),
    ),
    (
        18,
        "risk register and mitigation actions",
        (
            """
            CREATE TABLE risks (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL, category TEXT NOT NULL,
                scope_kind TEXT NOT NULL DEFAULT 'collection',
                scope_id INTEGER, likelihood INTEGER NOT NULL
                    CHECK (likelihood BETWEEN 1 AND 5),
                impact INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 5),
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','mitigating','monitored','closed')),
                owner TEXT NOT NULL DEFAULT '', review_date TEXT,
                mitigation TEXT NOT NULL DEFAULT '',
                contingency TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (scope_kind != 'collection' OR scope_id IS NULL)
            )
            """,
            """
            CREATE TABLE risk_actions (
                id INTEGER PRIMARY KEY,
                risk_id INTEGER NOT NULL REFERENCES risks(id),
                title TEXT NOT NULL, owner TEXT NOT NULL DEFAULT '',
                due_date TEXT, status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','done','dropped')),
                done_date TEXT, notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (status != 'done' OR done_date IS NOT NULL)
            )
            """,
            "CREATE INDEX idx_risks_status ON risks(status, review_date)",
            "CREATE INDEX idx_risk_actions_risk ON risk_actions(risk_id, status)",
        ),
    ),
    (
        19,
        "germplasm order shipments",
        (
            """
            CREATE TABLE shipments (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                request_id INTEGER NOT NULL REFERENCES distribution_requests(id),
                carrier TEXT NOT NULL DEFAULT '',
                tracking_reference TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'dispatched'
                    CHECK (status IN
                        ('dispatched','in_transit','delivered','returned','lost')),
                dispatched_date TEXT NOT NULL, expected_date TEXT,
                delivered_date TEXT,
                packages INTEGER NOT NULL DEFAULT 1 CHECK (packages >= 1),
                weight_grams REAL CHECK (weight_grams IS NULL OR weight_grams > 0),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (status != 'delivered' OR delivered_date IS NOT NULL)
            )
            """,
            "CREATE INDEX idx_shipments_request ON shipments(request_id)",
            "CREATE INDEX idx_shipments_status ON shipments(status, expected_date)",
        ),
    ),
    (
        20,
        "origin site environment profiles",
        (
            """
            CREATE TABLE site_profiles (
                id INTEGER PRIMARY KEY,
                accession_id INTEGER REFERENCES accessions(id),
                mission_site_id INTEGER REFERENCES mission_sites(id),
                elevation_m REAL CHECK (elevation_m BETWEEN -500 AND 9000),
                annual_rainfall_mm REAL CHECK (annual_rainfall_mm BETWEEN 0 AND 12000),
                mean_temp_c REAL CHECK (mean_temp_c BETWEEN -40 AND 50),
                min_temp_c REAL CHECK (min_temp_c BETWEEN -60 AND 50),
                max_temp_c REAL CHECK (max_temp_c BETWEEN -40 AND 60),
                frost_days INTEGER CHECK (frost_days BETWEEN 0 AND 366),
                soil_ph REAL CHECK (soil_ph BETWEEN 0 AND 14),
                aridity_index REAL CHECK (aridity_index BETWEEN 0 AND 5),
                soil_type TEXT NOT NULL DEFAULT 'unknown',
                land_use TEXT NOT NULL DEFAULT 'unknown',
                source TEXT NOT NULL DEFAULT 'field_observation',
                recorded_date TEXT, notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK ((accession_id IS NULL) != (mission_site_id IS NULL)),
                CHECK (min_temp_c IS NULL OR max_temp_c IS NULL OR min_temp_c <= max_temp_c)
            )
            """,
            "CREATE UNIQUE INDEX idx_profile_accession ON site_profiles(accession_id)"
            " WHERE accession_id IS NOT NULL",
            "CREATE UNIQUE INDEX idx_profile_site ON site_profiles(mission_site_id)"
            " WHERE mission_site_id IS NOT NULL",
        ),
    ),
    (
        21,
        "operator competencies and enforcement policy",
        (
            """
            CREATE TABLE operator_competencies (
                id INTEGER PRIMARY KEY,
                operator_id INTEGER NOT NULL REFERENCES operators(id),
                competency TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'competent'
                    CHECK (level IN ('trainee','competent','assessor')),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','suspended','revoked')),
                assessed_date TEXT NOT NULL, expires_date TEXT,
                assessor TEXT NOT NULL DEFAULT '',
                evidence TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (operator_id, competency),
                CHECK (expires_date IS NULL OR expires_date >= assessed_date)
            )
            """,
            "CREATE INDEX idx_competencies_operator"
            " ON operator_competencies(operator_id, status)",
            "CREATE INDEX idx_competencies_expiry"
            " ON operator_competencies(status, expires_date)",
            "ALTER TABLE access_policy ADD COLUMN competency_enforced"
            " INTEGER NOT NULL DEFAULT 0 CHECK (competency_enforced IN (0, 1))",
        ),
    ),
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
    (
        27,
        "herbarium vouchers, determinations, and loans",
        (
            """
            CREATE TABLE herbarium_vouchers (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                collector TEXT NOT NULL DEFAULT '',
                collection_number TEXT NOT NULL DEFAULT '',
                collected_date TEXT, country TEXT NOT NULL DEFAULT '',
                locality TEXT NOT NULL DEFAULT '',
                latitude REAL CHECK (latitude BETWEEN -90 AND 90),
                longitude REAL CHECK (longitude BETWEEN -180 AND 180),
                herbarium_code TEXT NOT NULL DEFAULT '',
                sheet_count INTEGER NOT NULL DEFAULT 1
                    CHECK (sheet_count BETWEEN 1 AND 100),
                status TEXT NOT NULL DEFAULT 'unmounted'
                    CHECK (status IN ('unmounted','mounted','on_loan',
                        'damaged','lost','deaccessioned')),
                type_status TEXT NOT NULL DEFAULT 'none'
                    CHECK (type_status IN ('none','holotype','isotype',
                        'paratype','lectotype','neotype','topotype')),
                digitised INTEGER NOT NULL DEFAULT 0
                    CHECK (digitised IN (0, 1)),
                image_reference TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((latitude IS NULL) = (longitude IS NULL)),
                CHECK (digitised = 0 OR image_reference != '')
            )
            """,
            """
            CREATE TABLE voucher_determinations (
                id INTEGER PRIMARY KEY,
                voucher_id INTEGER NOT NULL
                    REFERENCES herbarium_vouchers(id),
                determined_by TEXT NOT NULL,
                determination_date TEXT NOT NULL,
                genus TEXT NOT NULL, species TEXT NOT NULL,
                authority TEXT NOT NULL DEFAULT '',
                confidence TEXT NOT NULL DEFAULT 'certain'
                    CHECK (confidence IN ('certain','probable','possible')),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE voucher_loans (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                voucher_id INTEGER NOT NULL
                    REFERENCES herbarium_vouchers(id),
                borrower_institution TEXT NOT NULL,
                borrower_name TEXT NOT NULL DEFAULT '',
                loan_date TEXT NOT NULL, due_date TEXT NOT NULL,
                returned_date TEXT,
                condition_on_return TEXT
                    CHECK (condition_on_return IN
                        ('good','damaged','poor','lost')),
                status TEXT NOT NULL DEFAULT 'out'
                    CHECK (status IN ('out','returned','lost')),
                purpose TEXT NOT NULL DEFAULT 'research'
                    CHECK (purpose IN ('identification','research',
                        'exhibition','imaging','exchange')),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (due_date >= loan_date),
                CHECK ((status = 'out') = (returned_date IS NULL)),
                CHECK (returned_date IS NULL OR returned_date >= loan_date)
            )
            """,
            "CREATE INDEX idx_vouchers_accession" " ON herbarium_vouchers(accession_id, status)",
            "CREATE INDEX idx_vouchers_type" " ON herbarium_vouchers(type_status, status)",
            "CREATE INDEX idx_determinations_voucher"
            " ON voucher_determinations(voucher_id, determination_date)",
            "CREATE INDEX idx_voucher_loans_due" " ON voucher_loans(status, due_date)",
        ),
    ),
)
