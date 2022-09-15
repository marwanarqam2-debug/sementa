"""Safety duplication, permits, monitoring, access control, and audits.

Migrations 8-14, split from schema.py by era so no file
carries the whole history. Append-only: never edit a released
migration; corrections are new migrations in schema_recent.py
until it too is split by era.
"""

from sementa.schema_types import Migration

OPERATIONS_MIGRATIONS: tuple[Migration, ...] = (
    (
        8,
        "storage monitoring tables",
        (
            """
            CREATE TABLE chamber_readings (
                id INTEGER PRIMARY KEY,
                chamber_id INTEGER NOT NULL REFERENCES chambers(id),
                recorded_date TEXT NOT NULL,
                temperature_c REAL NOT NULL,
                relative_humidity REAL NOT NULL
                    CHECK (relative_humidity BETWEEN 0 AND 100),
                recorded_by TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                severity TEXT NOT NULL
                    CHECK (severity IN ('ok','warning','critical')),
                created_at TEXT NOT NULL,
                UNIQUE (chamber_id, recorded_date)
            )
            """,
            """
            CREATE TABLE alert_acknowledgements (
                id INTEGER PRIMARY KEY,
                reading_id INTEGER NOT NULL UNIQUE
                    REFERENCES chamber_readings(id),
                acknowledged_date TEXT NOT NULL,
                acknowledged_by TEXT NOT NULL,
                action_taken TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_readings_chamber ON chamber_readings(chamber_id, recorded_date)",
            "CREATE INDEX idx_readings_severity ON chamber_readings(severity)",
        ),
    ),
    (
        9,
        "collecting mission sites and participants",
        (
            """
            CREATE TABLE mission_sites (
                id INTEGER PRIMARY KEY,
                mission_id INTEGER NOT NULL REFERENCES missions(id),
                code TEXT NOT NULL,
                name TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                habitat TEXT NOT NULL DEFAULT '',
                target_taxon_id INTEGER REFERENCES taxa(id),
                planned_date TEXT,
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','visited','skipped')),
                visited_date TEXT,
                collections_made INTEGER NOT NULL DEFAULT 0
                    CHECK (collections_made >= 0),
                skip_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE (mission_id, code),
                CHECK ((latitude IS NULL) = (longitude IS NULL)),
                CHECK ((status = 'visited') = (visited_date IS NOT NULL)),
                CHECK (status = 'visited' OR collections_made = 0),
                CHECK (status != 'skipped' OR skip_reason != '')
            )
            """,
            """
            CREATE TABLE mission_participants (
                id INTEGER PRIMARY KEY,
                mission_id INTEGER NOT NULL REFERENCES missions(id),
                name TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('lead','collector','driver',
                        'local_guide','specialist')),
                organisation TEXT NOT NULL DEFAULT '',
                contact_email TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            "CREATE UNIQUE INDEX idx_participants_name"
            " ON mission_participants(mission_id, name COLLATE NOCASE)",
            "CREATE UNIQUE INDEX idx_participants_one_lead"
            " ON mission_participants(mission_id) WHERE role = 'lead'",
            "CREATE INDEX idx_sites_mission ON mission_sites(mission_id, planned_date)",
            "CREATE INDEX idx_sites_taxon ON mission_sites(target_taxon_id)",
            "CREATE INDEX idx_participants_mission" " ON mission_participants(mission_id)",
        ),
    ),
    (
        10,
        "seed health and dormancy tables",
        (
            """
            CREATE TABLE health_tests (
                id INTEGER PRIMARY KEY,
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                test_date TEXT NOT NULL,
                organism TEXT NOT NULL,
                method TEXT NOT NULL
                    CHECK (method IN ('blotter','agar','pcr',
                        'visual','grow_out')),
                seeds_tested INTEGER NOT NULL CHECK (seeds_tested > 0),
                infected_seeds INTEGER NOT NULL
                    CHECK (infected_seeds >= 0),
                result TEXT NOT NULL
                    CHECK (result IN ('positive','negative',
                        'inconclusive')),
                analyst TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (infected_seeds <= seeds_tested),
                -- The result is derived from the counts in the domain
                -- module; this CHECK is the same rule at rest, so no
                -- writer can store a verdict its counts contradict.
                -- 'inconclusive' is the analyst's assertion (failed
                -- assay) and is consistent with any count.
                CHECK ((result = 'positive' AND infected_seeds > 0)
                    OR (result = 'negative' AND infected_seeds = 0)
                    OR result = 'inconclusive')
            )
            """,
            """
            CREATE TABLE dormancy_treatments (
                id INTEGER PRIMARY KEY,
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                treatment_date TEXT NOT NULL,
                method TEXT NOT NULL
                    CHECK (method IN ('scarification','stratification',
                        'smoke','heat','chemical','leaching','light',
                        'none')),
                duration_days INTEGER NOT NULL DEFAULT 0
                    CHECK (duration_days >= 0),
                temperature_c REAL,
                applied_by TEXT NOT NULL,
                viability_test_id INTEGER
                    REFERENCES viability_tests(id),
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                -- 'none' is the untreated control arm: no duration,
                -- no temperature. Stratification/heat without a
                -- temperature cannot be repeated, so it is refused
                -- here as well as in the domain module.
                CHECK (method != 'none'
                    OR (duration_days = 0 AND temperature_c IS NULL)),
                CHECK (method NOT IN ('stratification','heat')
                    OR temperature_c IS NOT NULL),
                CHECK (method != 'stratification' OR duration_days >= 1)
            )
            """,
            "CREATE INDEX idx_health_tests_lot" " ON health_tests(lot_id, test_date)",
            "CREATE INDEX idx_health_tests_result" " ON health_tests(result, lot_id)",
            "CREATE INDEX idx_dormancy_lot" " ON dormancy_treatments(lot_id, treatment_date)",
        ),
    ),
    (
        11,
        "operators and access policy",
        (
            """
            CREATE TABLE operators (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK (role IN ('curator','technician','viewer','admin')),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','suspended')),
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE access_policy (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                strict_actor INTEGER NOT NULL DEFAULT 0
                    CHECK (strict_actor IN (0, 1)),
                updated_by TEXT NOT NULL DEFAULT '',
                updated_at TEXT
            )
            """,
            # Strict mode off until an admin enables it: existing
            # single-operator databases migrate without behaviour
            # change, and the singleton row always exists to read.
            "INSERT INTO access_policy (id, strict_actor) VALUES (1, 0)",
            "CREATE INDEX idx_operators_role_status" " ON operators(role, status)",
            # Segregation lookups read audit_log by (action,
            # entity_id); the existing idx_audit_entity covers
            # (entity, entity_id), and creation actions are unique
            # per entity type, so no new audit index is needed.
        ),
    ),
    (
        12,
        "inventory audit and cycle count tables",
        (
            """
            CREATE TABLE inventory_audits (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                chamber_id INTEGER REFERENCES chambers(id),
                planned_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','counting',
                        'completed','cancelled')),
                auditor TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                started_date TEXT,
                completed_date TEXT,
                waiver_reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                -- Lifecycle dates exist exactly when the status says
                -- they should; a cancelled audit may have started
                -- but never completed, and a waiver only ever
                -- explains uncounted lots on a completed audit.
                CHECK (status != 'planned'
                    OR (started_date IS NULL AND completed_date IS NULL)),
                CHECK (status != 'counting'
                    OR (started_date IS NOT NULL
                        AND completed_date IS NULL)),
                CHECK (status != 'completed'
                    OR (started_date IS NOT NULL
                        AND completed_date IS NOT NULL
                        AND completed_date >= started_date)),
                CHECK (completed_date IS NULL OR status = 'completed'),
                CHECK (waiver_reason = '' OR status = 'completed')
            )
            """,
            """
            CREATE TABLE audit_counts (
                id INTEGER PRIMARY KEY,
                audit_id INTEGER NOT NULL
                    REFERENCES inventory_audits(id),
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                expected_seeds INTEGER NOT NULL
                    CHECK (expected_seeds >= 0),
                counted_seeds INTEGER
                    CHECK (counted_seeds IS NULL OR counted_seeds >= 0),
                counted_by TEXT NOT NULL DEFAULT '',
                counted_date TEXT,
                resolution TEXT NOT NULL DEFAULT 'unresolved'
                    CHECK (resolution IN ('unresolved','accepted',
                        'adjusted','recount')),
                resolution_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE (audit_id, lot_id),
                -- A count is all-or-nothing: figure, counter and
                -- date arrive together or not at all, and every
                -- resolution decision carries its note.
                CHECK ((counted_seeds IS NULL)
                    = (counted_date IS NULL)),
                CHECK ((counted_seeds IS NULL) = (counted_by = '')),
                CHECK (resolution = 'unresolved'
                    OR (counted_seeds IS NOT NULL
                        AND resolution_note != ''))
            )
            """,
            "CREATE INDEX idx_audits_status_planned" " ON inventory_audits(status, planned_date)",
            "CREATE INDEX idx_audits_chamber"
            " ON inventory_audits(chamber_id, status, completed_date)",
            "CREATE INDEX idx_audit_counts_audit" " ON audit_counts(audit_id, resolution)",
            "CREATE INDEX idx_audit_counts_lot ON audit_counts(lot_id)",
        ),
    ),
    (
        13,
        "partner agreement tables",
        (
            """
            CREATE TABLE partner_agreements (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                party_kind TEXT NOT NULL
                    CHECK (party_kind IN ('donor','recipient','partner_site')),
                donor_id INTEGER REFERENCES donors(id),
                recipient_id INTEGER REFERENCES recipients(id),
                partner_site_id INTEGER REFERENCES partner_sites(id),
                kind TEXT NOT NULL
                    CHECK (kind IN ('material_transfer','collecting','exchange',
                        'safety_duplication','data_sharing','research')),
                reference TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','signed','expired','terminated')),
                signed_date TEXT,
                expiry_date TEXT,
                closed_date TEXT,
                supersedes_id INTEGER REFERENCES partner_agreements(id),
                terms_summary TEXT NOT NULL DEFAULT '',
                termination_reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                -- Exactly the counterparty column the party kind names.
                CHECK ((party_kind = 'donor') = (donor_id IS NOT NULL)),
                CHECK ((party_kind = 'recipient') = (recipient_id IS NOT NULL)),
                CHECK ((party_kind = 'partner_site')
                    = (partner_site_id IS NOT NULL)),
                CHECK (status = 'draft' OR signed_date IS NOT NULL),
                CHECK (expiry_date IS NULL OR signed_date IS NULL
                    OR expiry_date > signed_date),
                CHECK (status != 'terminated' OR termination_reason != ''),
                CHECK ((status IN ('expired','terminated'))
                    = (closed_date IS NOT NULL))
            )
            """,
            "CREATE INDEX idx_agreements_party"
            " ON partner_agreements(party_kind, donor_id, recipient_id, partner_site_id)",
            "CREATE INDEX idx_agreements_status_expiry"
            " ON partner_agreements(status, expiry_date)",
        ),
    ),
    (
        14,
        "work queue task tables",
        (
            """
            CREATE TABLE work_tasks (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL
                    CHECK (kind IN ('viability_retest','regeneration',
                        'health_retest','safety_verification',
                        'agreement_renewal','permit_renewal',
                        'inventory_count','manual')),
                title TEXT NOT NULL,
                entity_kind TEXT NOT NULL DEFAULT 'none'
                    CHECK (entity_kind IN ('seed_lot','accession',
                        'safety_deposit','partner_agreement','permit',
                        'inventory_audit','none')),
                entity_id INTEGER,
                due_date TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'normal'
                    CHECK (priority IN ('low','normal','high','critical')),
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','in_progress','done','cancelled')),
                assignee TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'manual'
                    CHECK (source IN ('manual','generated')),
                dedupe_key TEXT UNIQUE,
                notes TEXT NOT NULL DEFAULT '',
                completed_date TEXT,
                created_at TEXT NOT NULL,
                CHECK ((entity_kind = 'none') = (entity_id IS NULL)),
                CHECK ((status = 'done') = (completed_date IS NOT NULL)),
                CHECK (source = 'generated' OR dedupe_key IS NULL)
            )
            """,
            "CREATE INDEX idx_tasks_status_due ON work_tasks(status, due_date)",
            "CREATE INDEX idx_tasks_assignee ON work_tasks(assignee, status)",
        ),
    ),
)
