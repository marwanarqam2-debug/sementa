"""Schema era: migrations 40 to 46.

Append-only; assembled in order by schema_latest.py.
"""

from sementa.schema_types import Migration

MIGRATIONS_40_46: tuple[Migration, ...] = (
    (
        40,
        "seed packaging and packet inspections",
        (
            """
        CREATE TABLE seed_packets (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
            chamber_id INTEGER REFERENCES chambers(id),
            container_type TEXT NOT NULL
                CHECK (container_type IN ('foil_packet','glass_jar',
                    'plastic_tub','paper_envelope','vial')),
            quantity_seeds INTEGER NOT NULL
                CHECK (quantity_seeds >= 1),
            sealed_date TEXT NOT NULL,
            seal_method TEXT NOT NULL
                CHECK (seal_method IN ('heat_seal','crimp',
                    'cap_torque','adhesive','wax')),
            moisture_percent REAL
                CHECK (moisture_percent IS NULL
                    OR (moisture_percent >= 0
                        AND moisture_percent <= 30)),
            status TEXT NOT NULL DEFAULT 'sealed'
                CHECK (status IN ('sealed','opened','resealed',
                    'quarantined','discarded')),
            position_label TEXT NOT NULL DEFAULT '',
            opened_date TEXT,
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status != 'sealed' OR opened_date IS NULL),
            CHECK (status != 'opened' OR opened_date IS NOT NULL),
            CHECK ((status = 'discarded') = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE packet_inspections (
            id INTEGER PRIMARY KEY,
            packet_id INTEGER NOT NULL
                REFERENCES seed_packets(id),
            inspected_date TEXT NOT NULL,
            inspector TEXT NOT NULL,
            seal_condition TEXT NOT NULL
                CHECK (seal_condition IN
                    ('intact','compromised','failed')),
            label_legible INTEGER NOT NULL DEFAULT 1
                CHECK (label_legible IN (0, 1)),
            weight_grams REAL
                CHECK (weight_grams IS NULL OR weight_grams > 0),
            action TEXT NOT NULL DEFAULT 'none'
                CHECK (action IN ('none','reseal','relabel',
                    'quarantine','discard')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        )
        """,
            "CREATE INDEX idx_seed_packets_lot" " ON seed_packets(lot_id, status)",
            "CREATE INDEX idx_seed_packets_chamber" " ON seed_packets(chamber_id, status)",
            "CREATE INDEX idx_seed_packets_status" " ON seed_packets(status, sealed_date)",
            "CREATE INDEX idx_packet_inspections_packet"
            " ON packet_inspections(packet_id, inspected_date, id)",
            "CREATE INDEX idx_packet_inspections_condition"
            " ON packet_inspections(seal_condition, inspected_date)",
        ),
    ),
    (
        41,
        "storage pest traps checks and treatments",
        (
            """
        CREATE TABLE pest_traps (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            chamber_id INTEGER NOT NULL REFERENCES chambers(id),
            trap_type TEXT NOT NULL
                CHECK (trap_type IN ('pheromone','sticky','light',
                    'pitfall')),
            target_pest TEXT NOT NULL,
            position_label TEXT NOT NULL,
            installed_date TEXT NOT NULL,
            lure_expires_date TEXT,
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','retired','lost')),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (lure_expires_date IS NULL
                OR lure_expires_date > installed_date),
            CHECK ((status = 'active') = (closed_reason = ''))
        )
        """,
            """
        CREATE TABLE trap_checks (
            id INTEGER PRIMARY KEY,
            trap_id INTEGER NOT NULL REFERENCES pest_traps(id),
            checked_date TEXT NOT NULL,
            checker TEXT NOT NULL,
            catch_count INTEGER NOT NULL CHECK (catch_count >= 0),
            species_identified TEXT NOT NULL DEFAULT '',
            action TEXT NOT NULL DEFAULT 'none'
                CHECK (action IN ('none','replace_lure','escalate',
                    'retire_trap')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        )
        """,
            """
        CREATE TABLE pest_treatments (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            chamber_id INTEGER NOT NULL REFERENCES chambers(id),
            treatment_type TEXT NOT NULL
                CHECK (treatment_type IN ('freezing','fumigation',
                    'heat','anoxia','cleaning')),
            target_pest TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','in_progress',
                    'completed','cancelled')),
            planned_date TEXT NOT NULL,
            started_date TEXT,
            completed_date TEXT,
            clearance_date TEXT,
            operator TEXT NOT NULL DEFAULT '',
            reason TEXT NOT NULL,
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (treatment_type NOT IN ('fumigation','anoxia')
                OR operator != ''),
            CHECK (started_date IS NULL
                OR started_date >= planned_date),
            CHECK (completed_date IS NULL OR started_date IS NULL
                OR completed_date >= started_date),
            CHECK (clearance_date IS NULL OR completed_date IS NULL
                OR clearance_date >= completed_date),
            CHECK ((status = 'planned') = (started_date IS NULL)
                OR status = 'cancelled'),
            CHECK ((status = 'completed')
                = (completed_date IS NOT NULL)),
            CHECK ((status = 'completed')
                = (clearance_date IS NOT NULL)),
            CHECK ((status = 'cancelled') = (closed_reason != ''))
        )
        """,
            "CREATE INDEX idx_pest_traps_chamber" " ON pest_traps(chamber_id, status)",
            "CREATE INDEX idx_pest_traps_lure" " ON pest_traps(status, lure_expires_date)",
            "CREATE INDEX idx_trap_checks_trap" " ON trap_checks(trap_id, checked_date, id)",
            "CREATE INDEX idx_trap_checks_date" " ON trap_checks(checked_date, catch_count)",
            "CREATE UNIQUE INDEX idx_pest_treatments_running"
            " ON pest_treatments(chamber_id)"
            " WHERE status = 'in_progress'",
            "CREATE INDEX idx_pest_treatments_chamber"
            " ON pest_treatments(chamber_id, status, planned_date)",
            "CREATE INDEX idx_pest_treatments_status" " ON pest_treatments(status, planned_date)",
        ),
    ),
    (
        42,
        "seed treatment and priming batches",
        (
            """
        CREATE TABLE treatment_batches (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
            treatment_type TEXT NOT NULL
                CHECK (treatment_type IN ('priming','coating',
                    'pelleting','disinfection','scarification',
                    'stratification')),
            protocol_name TEXT NOT NULL,
            quantity_seeds INTEGER NOT NULL
                CHECK (quantity_seeds >= 1),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','in_progress',
                    'completed','released','rejected','cancelled')),
            planned_date TEXT NOT NULL,
            started_date TEXT,
            completed_date TEXT,
            operator TEXT NOT NULL,
            post_germination_percent REAL
                CHECK (post_germination_percent IS NULL
                    OR (post_germination_percent >= 0
                        AND post_germination_percent <= 100)),
            decision_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (started_date IS NULL OR completed_date IS NULL
                OR completed_date >= started_date),
            CHECK (status != 'planned'
                OR (started_date IS NULL AND completed_date IS NULL)),
            CHECK (status != 'in_progress'
                OR (started_date IS NOT NULL
                    AND completed_date IS NULL)),
            CHECK (status NOT IN ('completed','released','rejected')
                OR (started_date IS NOT NULL
                    AND completed_date IS NOT NULL)),
            CHECK (status != 'cancelled' OR completed_date IS NULL),
            CHECK (status NOT IN ('completed','released','rejected')
                OR treatment_type NOT IN
                    ('priming','coating','pelleting')
                OR post_germination_percent IS NOT NULL),
            CHECK (status NOT IN ('rejected','cancelled')
                OR decision_reason != ''),
            CHECK (status NOT IN ('planned','in_progress','completed')
                OR decision_reason = '')
        )
        """,
            """
        CREATE TABLE treatment_observations (
            id INTEGER PRIMARY KEY,
            batch_id INTEGER NOT NULL
                REFERENCES treatment_batches(id),
            observed_date TEXT NOT NULL,
            kind TEXT NOT NULL
                CHECK (kind IN ('moisture','temperature',
                    'germination','contamination','visual')),
            value REAL,
            detail TEXT NOT NULL DEFAULT '',
            observer TEXT NOT NULL,
            created_at TEXT NOT NULL,
            CHECK (kind NOT IN ('moisture','germination',
                    'contamination')
                OR value IS NULL
                OR (value >= 0 AND value <= 100)),
            CHECK (kind != 'temperature' OR value IS NULL
                OR (value >= -40 AND value <= 80)),
            CHECK (kind != 'visual' OR value IS NULL),
            CHECK (kind != 'visual' OR detail != '')
        )
        """,
            "CREATE INDEX idx_treatment_batches_lot"
            " ON treatment_batches(lot_id, status, planned_date)",
            "CREATE INDEX idx_treatment_batches_status"
            " ON treatment_batches(status, planned_date)",
            "CREATE INDEX idx_treatment_batches_operator" " ON treatment_batches(operator, status)",
            "CREATE INDEX idx_treatment_batches_type"
            " ON treatment_batches(treatment_type, status)",
            "CREATE INDEX idx_treatment_batches_protocol"
            " ON treatment_batches(protocol_name, treatment_type)",
            "CREATE INDEX idx_treatment_observations_batch"
            " ON treatment_observations(batch_id, observed_date, kind)",
            "CREATE INDEX idx_treatment_observations_kind"
            " ON treatment_observations(kind, value)",
        ),
    ),
    # - Date/status coupling mirrors the domain transitions, so a row
    #   cannot claim completion without both bench dates, nor carry a
    #   completion date while merely planned or cancelled.
    # - Germination-required types are enforced in the schema as well
    #   as the domain: a direct SQL write cannot complete a priming
    #   batch unjudged. Released/rejected inherit the requirement
    #   because they pass through completed.
    # - decision_reason is mandatory for rejected/cancelled, forbidden
    #   before judgement, and optional for released -- empty means a
    #   clean release over the floor, non-empty is the waiver. That
    #   asymmetry is why the CHECK is not an equality.
    # - Observation value ranges are per kind; visual carries prose
    #   only. Measured kinds may still omit value (a reading attempted
    #   but not obtained, explained in detail) -- the domain ranges
    #   whatever value is present and reports treat NULL as unmeasured.
    # - No CHECK ties quantity_seeds to the lot quantity or
    #   observed_date to the batch window: both cross rows, so the
    #   domain enforces them inside the write transaction.,
    (
        43,
        "glasshouse compartments and bench bookings",
        (
            """
        CREATE TABLE glasshouse_compartments (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            climate_zone TEXT NOT NULL
                CHECK (climate_zone IN ('tropical','temperate',
                    'arid','cold')),
            bench_count INTEGER NOT NULL CHECK (bench_count >= 1),
            bench_area_m2 REAL NOT NULL CHECK (bench_area_m2 > 0),
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','maintenance','closed')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (name != '')
        )
        """,
            """
        CREATE TABLE bench_bookings (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            compartment_id INTEGER NOT NULL
                REFERENCES glasshouse_compartments(id),
            accession_id INTEGER REFERENCES accessions(id),
            purpose TEXT NOT NULL
                CHECK (purpose IN ('regeneration',
                    'characterization','quarantine','trial',
                    'nursery')),
            benches_reserved INTEGER NOT NULL
                CHECK (benches_reserved >= 1),
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'requested'
                CHECK (status IN ('requested','confirmed',
                    'active','completed','cancelled')),
            requester TEXT NOT NULL CHECK (requester != ''),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (end_date >= start_date),
            CHECK ((status = 'cancelled') = (closed_reason != ''))
        )
        """,
            "CREATE INDEX idx_glasshouse_compartments_status"
            " ON glasshouse_compartments(status, climate_zone)",
            "CREATE INDEX idx_bench_bookings_compartment"
            " ON bench_bookings(compartment_id, status,"
            " start_date, end_date)",
            "CREATE INDEX idx_bench_bookings_window"
            " ON bench_bookings(status, start_date, end_date)",
            "CREATE INDEX idx_bench_bookings_accession" " ON bench_bookings(accession_id, status)",
            "CREATE INDEX idx_bench_bookings_requester"
            " ON bench_bookings(requester, status, start_date)",
            "CREATE INDEX idx_bench_bookings_purpose" " ON bench_bookings(purpose, status)",
        ),
    ),
    (
        44,
        "seed imaging sessions and measurements",
        (
            """
        CREATE TABLE imaging_sessions (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
            device_name TEXT NOT NULL,
            operator TEXT NOT NULL,
            session_date TEXT NOT NULL,
            purpose TEXT NOT NULL DEFAULT 'sizing'
                CHECK (purpose IN ('sizing','colour','damage',
                    'purity','identification')),
            seeds_imaged INTEGER NOT NULL
                CHECK (seeds_imaged >= 1),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','captured','analysed',
                    'accepted','rejected')),
            image_checksum TEXT NOT NULL DEFAULT ''
                CHECK (image_checksum = ''
                    OR (length(image_checksum) = 64
                        AND image_checksum
                            NOT GLOB '*[^0-9a-f]*')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'planned') = (image_checksum = ''))
        )
        """,
            """
        CREATE TABLE seed_measurements (
            id INTEGER PRIMARY KEY,
            session_id INTEGER NOT NULL
                REFERENCES imaging_sessions(id),
            trait TEXT NOT NULL
                CHECK (trait IN ('length_mm','width_mm','area_mm2',
                    'roundness','colour_score','damage_percent')),
            sample_count INTEGER NOT NULL
                CHECK (sample_count >= 1),
            mean_value REAL NOT NULL,
            min_value REAL NOT NULL,
            max_value REAL NOT NULL,
            stddev REAL NOT NULL CHECK (stddev >= 0),
            created_at TEXT NOT NULL,
            UNIQUE (session_id, trait),
            CHECK (min_value <= mean_value
                AND mean_value <= max_value),
            CHECK (min_value >= 0),
            CHECK (trait NOT IN ('length_mm','width_mm')
                OR max_value <= 100),
            CHECK (trait != 'area_mm2' OR max_value <= 10000),
            CHECK (trait != 'roundness' OR max_value <= 1),
            CHECK (trait NOT IN ('colour_score','damage_percent')
                OR max_value <= 100),
            CHECK (stddev <= CASE trait
                WHEN 'area_mm2' THEN 10000
                WHEN 'roundness' THEN 1
                ELSE 100 END)
        )
        """,
            "CREATE INDEX idx_imaging_sessions_lot"
            " ON imaging_sessions(lot_id, status, session_date)",
            "CREATE INDEX idx_imaging_sessions_status" " ON imaging_sessions(status, session_date)",
            "CREATE INDEX idx_imaging_sessions_purpose" " ON imaging_sessions(purpose, status)",
            "CREATE INDEX idx_imaging_sessions_device" " ON imaging_sessions(device_name, status)",
            "CREATE INDEX idx_imaging_sessions_operator" " ON imaging_sessions(operator, status)",
            "CREATE INDEX idx_seed_measurements_session" " ON seed_measurements(session_id, trait)",
            "CREATE INDEX idx_seed_measurements_trait" " ON seed_measurements(trait, mean_value)",
        ),
    ),
    (
        45,
        "quality audits and corrective action findings",
        (
            """
        CREATE TABLE quality_audits (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            audit_type TEXT NOT NULL
                CHECK (audit_type IN ('internal','external',
                    'accreditation','partner')),
            scope_area TEXT NOT NULL
                CHECK (scope_area IN ('storage','viability',
                    'documentation','distribution','safety',
                    'facilities')),
            auditor TEXT NOT NULL,
            scheduled_date TEXT NOT NULL,
            conducted_date TEXT,
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','in_progress',
                    'completed','cancelled')),
            outcome TEXT
                CHECK (outcome IS NULL OR outcome IN
                    ('pass','conditional','fail')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('in_progress','completed'))
                = (conducted_date IS NOT NULL)
                OR status = 'cancelled'),
            CHECK ((status = 'completed') = (outcome IS NOT NULL))
        )
        """,
            """
        CREATE TABLE audit_findings (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            audit_id INTEGER NOT NULL
                REFERENCES quality_audits(id),
            severity TEXT NOT NULL
                CHECK (severity IN ('observation','minor',
                    'major','critical')),
            area TEXT NOT NULL
                CHECK (area IN ('storage','viability',
                    'documentation','distribution','safety',
                    'facilities')),
            description TEXT NOT NULL,
            owner TEXT NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','in_progress',
                    'resolved','verified')),
            corrective_action TEXT NOT NULL DEFAULT '',
            resolved_date TEXT,
            verified_by TEXT NOT NULL DEFAULT '',
            verified_date TEXT,
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('resolved','verified'))
                = (resolved_date IS NOT NULL)),
            CHECK ((status IN ('resolved','verified'))
                = (corrective_action != '')),
            CHECK ((status = 'verified')
                = (verified_date IS NOT NULL)),
            CHECK ((status = 'verified') = (verified_by != '')),
            CHECK (verified_date IS NULL
                OR verified_date >= resolved_date)
        )
        """,
            "CREATE INDEX idx_quality_audits_status" " ON quality_audits(status, scheduled_date)",
            "CREATE INDEX idx_quality_audits_type" " ON quality_audits(audit_type, outcome)",
            "CREATE INDEX idx_quality_audits_scope" " ON quality_audits(scope_area, status)",
            "CREATE INDEX idx_audit_findings_audit" " ON audit_findings(audit_id, status)",
            "CREATE INDEX idx_audit_findings_due" " ON audit_findings(status, due_date)",
            "CREATE INDEX idx_audit_findings_owner" " ON audit_findings(owner, status)",
            "CREATE INDEX idx_audit_findings_area" " ON audit_findings(area, severity, status)",
        ),
    ),
    (
        46,
        "moisture equilibration batches and readings",
        (
            """
        CREATE TABLE drying_batches (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
            method TEXT NOT NULL
                CHECK (method IN ('drying_room','silica_gel','oven',
                    'freeze_dry','ambient_shade')),
            operator TEXT NOT NULL,
            target_moisture_percent REAL NOT NULL
                CHECK (target_moisture_percent > 0
                    AND target_moisture_percent <= 20),
            initial_moisture_percent REAL NOT NULL
                CHECK (initial_moisture_percent > target_moisture_percent
                    AND initial_moisture_percent <= 70),
            started_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'drying'
                CHECK (status IN ('drying','equilibrated','released',
                    'failed','cancelled')),
            released_date TEXT,
            final_moisture_percent REAL
                CHECK (final_moisture_percent IS NULL
                    OR final_moisture_percent >= 0),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'released') = (released_date IS NOT NULL)),
            CHECK ((status = 'released')
                = (final_moisture_percent IS NOT NULL)),
            CHECK (released_date IS NULL OR released_date >= started_date)
        )
        """,
            """
        CREATE TABLE moisture_readings (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            batch_id INTEGER NOT NULL REFERENCES drying_batches(id),
            reading_date TEXT NOT NULL,
            moisture_percent REAL NOT NULL
                CHECK (moisture_percent >= 0 AND moisture_percent <= 70),
            temperature_c REAL NOT NULL
                CHECK (temperature_c >= -20 AND temperature_c <= 80),
            relative_humidity_percent REAL NOT NULL
                CHECK (relative_humidity_percent >= 0
                    AND relative_humidity_percent <= 100),
            reader TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        )
        """,
            "CREATE INDEX idx_drying_batches_status" " ON drying_batches(status, started_date)",
            "CREATE INDEX idx_drying_batches_lot ON drying_batches(lot_id, status)",
            "CREATE INDEX idx_drying_batches_method" " ON drying_batches(method, status)",
            "CREATE INDEX idx_moisture_readings_batch"
            " ON moisture_readings(batch_id, reading_date)",
        ),
    ),
)
