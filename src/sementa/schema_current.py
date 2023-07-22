"""Current-era migrations: herbarium vouchers through federation.

Migrations 27-31, split from schema_expansion.py by era so no
file carries the whole history. Append-only: never edit a
released migration; corrections are new migrations here until
this era too is split.
"""

from sementa.schema_types import Migration

CURRENT_MIGRATIONS: tuple[Migration, ...] = (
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
    (
        28,
        "monitored populations, censuses, and allele snapshots",
        (
            """
            CREATE TABLE monitored_populations (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                site_name TEXT NOT NULL, country TEXT NOT NULL DEFAULT '',
                latitude REAL CHECK (latitude BETWEEN -90 AND 90),
                longitude REAL CHECK (longitude BETWEEN -180 AND 180),
                established_date TEXT NOT NULL,
                census_interval_years REAL NOT NULL DEFAULT 5
                    CHECK (census_interval_years BETWEEN 0.25 AND 50),
                target_breeding_size INTEGER NOT NULL DEFAULT 50
                    CHECK (target_breeding_size >= 1),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','paused','ended')),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((latitude IS NULL) = (longitude IS NULL))
            )
            """,
            """
            CREATE TABLE population_censuses (
                id INTEGER PRIMARY KEY,
                population_id INTEGER NOT NULL
                    REFERENCES monitored_populations(id),
                census_date TEXT NOT NULL,
                counted_plants INTEGER NOT NULL CHECK (counted_plants >= 0),
                flowering_plants INTEGER NOT NULL
                    CHECK (flowering_plants >= 0),
                seedling_count INTEGER CHECK (seedling_count >= 0),
                area_m2 REAL CHECK (area_m2 > 0),
                method TEXT NOT NULL DEFAULT 'full_count'
                    CHECK (method IN
                        ('full_count','transect','quadrat','estimate')),
                observer TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (flowering_plants <= counted_plants)
            )
            """,
            """
            CREATE TABLE allele_snapshots (
                id INTEGER PRIMARY KEY,
                population_id INTEGER NOT NULL
                    REFERENCES monitored_populations(id),
                sample_date TEXT NOT NULL,
                locus TEXT NOT NULL, allele TEXT NOT NULL,
                frequency REAL NOT NULL CHECK (frequency BETWEEN 0 AND 1),
                sample_size INTEGER NOT NULL CHECK (sample_size >= 1),
                laboratory TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (population_id, sample_date, locus, allele)
            )
            """,
            "CREATE INDEX idx_populations_accession"
            " ON monitored_populations(accession_id, status)",
            "CREATE INDEX idx_censuses_population"
            " ON population_censuses(population_id, census_date)",
            "CREATE INDEX idx_snapshots_population"
            " ON allele_snapshots(population_id, sample_date, locus)",
        ),
    ),
    (
        29,
        "climate adaptation screening protocols, runs, and scores",
        (
            """
            CREATE TABLE screening_protocols (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                stress_type TEXT NOT NULL CHECK (stress_type IN
                    ('drought','heat','salinity','flooding','frost',
                     'nutrient')),
                intensity_value REAL NOT NULL,
                intensity_unit TEXT NOT NULL DEFAULT '',
                intensity_min REAL NOT NULL, intensity_max REAL NOT NULL,
                scale_min REAL NOT NULL DEFAULT 0,
                scale_max REAL NOT NULL DEFAULT 100,
                scale_direction TEXT NOT NULL DEFAULT 'higher_is_better'
                    CHECK (scale_direction IN
                        ('higher_is_better','lower_is_better')),
                replicates_expected INTEGER NOT NULL DEFAULT 3
                    CHECK (replicates_expected BETWEEN 1 AND 50),
                duration_days INTEGER NOT NULL DEFAULT 30
                    CHECK (duration_days BETWEEN 1 AND 730),
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','retired')),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (intensity_min < intensity_max),
                CHECK (intensity_value BETWEEN intensity_min AND intensity_max),
                CHECK (scale_min < scale_max)
            )
            """,
            """
            CREATE TABLE screening_runs (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                protocol_id INTEGER NOT NULL
                    REFERENCES screening_protocols(id),
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                lot_id INTEGER REFERENCES seed_lots(id),
                control_accession_id INTEGER REFERENCES accessions(id),
                environment TEXT NOT NULL DEFAULT 'growth_chamber'
                    CHECK (environment IN ('growth_chamber','greenhouse',
                        'field','laboratory')),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','running','scored',
                        'failed','cancelled')),
                planned_date TEXT NOT NULL, started_date TEXT,
                finished_date TEXT,
                applied_intensity REAL NOT NULL,
                replicate_count INTEGER NOT NULL
                    CHECK (replicate_count BETWEEN 1 AND 50),
                operator TEXT NOT NULL DEFAULT '',
                tolerance_index REAL, mean_score REAL, mean_control REAL,
                outcome_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (control_accession_id IS NULL
                    OR control_accession_id != accession_id),
                CHECK (status != 'planned' OR started_date IS NULL),
                CHECK (status NOT IN ('running','scored','failed')
                    OR started_date IS NOT NULL),
                CHECK ((status IN ('scored','failed','cancelled'))
                    = (finished_date IS NOT NULL)),
                CHECK ((status = 'scored') = (tolerance_index IS NOT NULL)),
                CHECK ((status = 'scored') = (mean_score IS NOT NULL)),
                CHECK ((status = 'scored') = (mean_control IS NOT NULL)),
                CHECK ((status IN ('failed','cancelled'))
                    = (outcome_reason != '')),
                CHECK (finished_date IS NULL OR started_date IS NULL
                    OR finished_date >= started_date)
            )
            """,
            """
            CREATE TABLE screening_scores (
                id INTEGER PRIMARY KEY,
                run_id INTEGER NOT NULL REFERENCES screening_runs(id),
                replicate_no INTEGER NOT NULL
                    CHECK (replicate_no BETWEEN 1 AND 50),
                trait TEXT NOT NULL CHECK (trait IN
                    ('survival','biomass','height','leaf_damage',
                     'chlorophyll','germination','yield','root_length',
                     'wilting','flowering_delay')),
                score_value REAL NOT NULL, control_value REAL,
                scored_date TEXT NOT NULL,
                scorer TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_protocols_stress" " ON screening_protocols(stress_type, status)",
            "CREATE INDEX idx_screening_runs_accession" " ON screening_runs(accession_id, status)",
            "CREATE INDEX idx_screening_runs_protocol" " ON screening_runs(protocol_id, status)",
            "CREATE INDEX idx_screening_runs_open" " ON screening_runs(status, started_date)",
            "CREATE UNIQUE INDEX idx_screening_score_slot"
            " ON screening_scores(run_id, replicate_no, trait)",
        ),
    ),
    (
        30,
        "grants, budget lines, expenditures, and commitments",
        (
            """
            CREATE TABLE grants (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL, funder TEXT NOT NULL,
                funder_reference TEXT NOT NULL DEFAULT '',
                award_cents INTEGER NOT NULL CHECK (award_cents > 0),
                currency TEXT NOT NULL DEFAULT 'USD' CHECK (currency = 'USD'),
                start_date TEXT NOT NULL, end_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed'
                    CHECK (status IN ('proposed','active','closed','terminated')),
                closed_date TEXT,
                termination_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (end_date >= start_date),
                CHECK ((status IN ('closed','terminated'))
                    = (closed_date IS NOT NULL)),
                CHECK ((status = 'terminated') = (termination_reason != ''))
            )
            """,
            """
            CREATE TABLE grant_report_deadlines (
                id INTEGER PRIMARY KEY,
                grant_id INTEGER NOT NULL REFERENCES grants(id),
                kind TEXT NOT NULL CHECK (kind IN
                    ('interim','final','financial','technical')),
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','submitted','waived')),
                submitted_date TEXT,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'submitted') = (submitted_date IS NOT NULL))
            )
            """,
            """
            CREATE TABLE budget_lines (
                id INTEGER PRIMARY KEY,
                grant_id INTEGER NOT NULL REFERENCES grants(id),
                category TEXT NOT NULL CHECK (category IN
                    ('staff','fieldwork','equipment','consumables',
                     'travel','overhead','other')),
                label TEXT NOT NULL DEFAULT '',
                allocated_cents INTEGER NOT NULL CHECK (allocated_cents >= 0),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (grant_id, category, label)
            )
            """,
            """
            CREATE TABLE budget_reallocations (
                id INTEGER PRIMARY KEY,
                grant_id INTEGER NOT NULL REFERENCES grants(id),
                from_line_id INTEGER NOT NULL REFERENCES budget_lines(id),
                to_line_id INTEGER NOT NULL REFERENCES budget_lines(id),
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                moved_date TEXT NOT NULL, reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                CHECK (from_line_id != to_line_id)
            )
            """,
            """
            CREATE TABLE commitments (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                line_id INTEGER NOT NULL REFERENCES budget_lines(id),
                committed_date TEXT NOT NULL, expected_date TEXT,
                supplier TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','settled','cancelled')),
                settled_date TEXT,
                cancellation_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (expected_date IS NULL OR expected_date >= committed_date),
                CHECK ((status = 'settled') = (settled_date IS NOT NULL)),
                CHECK ((status = 'cancelled') = (cancellation_reason != ''))
            )
            """,
            """
            CREATE TABLE expenditures (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                line_id INTEGER NOT NULL REFERENCES budget_lines(id),
                commitment_id INTEGER REFERENCES commitments(id),
                spent_date TEXT NOT NULL, payee TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                reference TEXT NOT NULL DEFAULT '',
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','approved','rejected')),
                decided_by TEXT NOT NULL DEFAULT '', decided_date TEXT,
                decision_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'pending') = (decided_date IS NULL)),
                CHECK (status != 'rejected' OR decision_reason != '')
            )
            """,
            "CREATE INDEX idx_grants_status ON grants(status, end_date)",
            "CREATE INDEX idx_deadlines_due" " ON grant_report_deadlines(status, due_date)",
            "CREATE INDEX idx_budget_lines_grant" " ON budget_lines(grant_id, category)",
            "CREATE INDEX idx_reallocations_grant" " ON budget_reallocations(grant_id, moved_date)",
            "CREATE INDEX idx_commitments_line" " ON commitments(line_id, status)",
            "CREATE INDEX idx_expenditures_line" " ON expenditures(line_id, status)",
            "CREATE INDEX idx_expenditures_commitment" " ON expenditures(commitment_id, status)",
        ),
    ),
    (
        31,
        "federation nodes, sync packages, conflicts, and heartbeats",
        (
            """
            CREATE TABLE federation_nodes (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL, country TEXT NOT NULL DEFAULT '',
                endpoint_reference TEXT NOT NULL DEFAULT '',
                contact_email TEXT NOT NULL DEFAULT '',
                trust_level TEXT NOT NULL DEFAULT 'provisional'
                    CHECK (trust_level IN ('provisional','standard','full')),
                status TEXT NOT NULL DEFAULT 'invited'
                    CHECK (status IN
                        ('invited','active','suspended','retired')),
                scope TEXT NOT NULL DEFAULT 'passport'
                    CHECK (scope IN ('passport','inventory','identity',
                        'full_collection')),
                scope_detail TEXT NOT NULL DEFAULT '',
                partner_site_id INTEGER REFERENCES partner_sites(id),
                invited_date TEXT NOT NULL, last_seen_date TEXT,
                last_schema_version INTEGER
                    CHECK (last_schema_version >= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (status NOT IN ('active','suspended')
                    OR endpoint_reference != '')
            )
            """,
            """
            CREATE TABLE sync_packages (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                node_id INTEGER NOT NULL REFERENCES federation_nodes(id),
                direction TEXT NOT NULL
                    CHECK (direction IN ('outbound','inbound')),
                status TEXT NOT NULL DEFAULT 'prepared'
                    CHECK (status IN ('prepared','sent','acknowledged',
                        'applied','rejected','failed')),
                checksum TEXT NOT NULL CHECK (length(checksum) = 64),
                schema_version INTEGER NOT NULL
                    CHECK (schema_version >= 1),
                declared_total INTEGER NOT NULL
                    CHECK (declared_total >= 1),
                applied_total INTEGER
                    CHECK (applied_total BETWEEN 0 AND declared_total),
                prepared_date TEXT NOT NULL, sent_date TEXT,
                acknowledged_date TEXT, applied_date TEXT,
                failure_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'acknowledged')
                    = (acknowledged_date IS NOT NULL)),
                CHECK ((status = 'applied')
                    = (applied_date IS NOT NULL)),
                CHECK ((status IN ('rejected','failed'))
                    = (failure_reason != '')),
                CHECK ((status IN ('acknowledged','applied'))
                    = (applied_total IS NOT NULL)),
                CHECK (direction = 'outbound' OR sent_date IS NULL),
                CHECK (status NOT IN ('sent','acknowledged')
                    OR sent_date IS NOT NULL),
                CHECK (sent_date IS NULL OR sent_date >= prepared_date),
                CHECK (acknowledged_date IS NULL
                    OR acknowledged_date >= sent_date),
                CHECK (applied_date IS NULL
                    OR applied_date >= prepared_date)
            )
            """,
            """
            CREATE TABLE sync_package_counts (
                id INTEGER PRIMARY KEY,
                package_id INTEGER NOT NULL
                    REFERENCES sync_packages(id),
                entity TEXT NOT NULL CHECK (entity IN
                    ('accessions','taxa','seed_lots','viability_tests',
                     'vouchers','characterization')),
                declared_count INTEGER NOT NULL
                    CHECK (declared_count >= 1),
                applied_count INTEGER CHECK (applied_count >= 0
                    AND applied_count <= declared_count),
                created_at TEXT NOT NULL,
                UNIQUE (package_id, entity)
            )
            """,
            """
            CREATE TABLE sync_conflicts (
                id INTEGER PRIMARY KEY,
                package_id INTEGER NOT NULL
                    REFERENCES sync_packages(id),
                entity TEXT NOT NULL CHECK (entity IN
                    ('accessions','taxa','seed_lots','viability_tests',
                     'vouchers','characterization')),
                record_key TEXT NOT NULL,
                local_summary TEXT NOT NULL,
                remote_summary TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'unresolved'
                    CHECK (state IN ('unresolved','resolved','waived')),
                resolution TEXT CHECK (resolution IN
                    ('keep_local','accept_remote','merge_manual')),
                resolved_by TEXT NOT NULL DEFAULT '',
                resolved_date TEXT,
                waiver_reason TEXT NOT NULL DEFAULT '',
                detected_date TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((state = 'unresolved')
                    = (resolved_date IS NULL)),
                CHECK ((state = 'resolved')
                    = (resolution IS NOT NULL)),
                CHECK ((state = 'waived') = (waiver_reason != '')),
                CHECK (state = 'unresolved' OR resolved_by != '')
            )
            """,
            """
            CREATE TABLE node_heartbeats (
                id INTEGER PRIMARY KEY,
                node_id INTEGER NOT NULL
                    REFERENCES federation_nodes(id),
                seen_date TEXT NOT NULL,
                reported_schema_version INTEGER
                    CHECK (reported_schema_version >= 1),
                note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_federation_nodes_status" " ON federation_nodes(status, scope)",
            "CREATE INDEX idx_sync_packages_node" " ON sync_packages(node_id, status)",
            "CREATE INDEX idx_sync_packages_pipeline" " ON sync_packages(status, prepared_date)",
            "CREATE UNIQUE INDEX idx_sync_packages_checksum"
            " ON sync_packages(node_id, checksum)"
            " WHERE status NOT IN ('failed', 'rejected')",
            "CREATE INDEX idx_sync_counts_package" " ON sync_package_counts(package_id, entity)",
            "CREATE INDEX idx_sync_conflicts_package" " ON sync_conflicts(package_id, state)",
            "CREATE INDEX idx_sync_conflicts_open" " ON sync_conflicts(state, detected_date)",
            "CREATE INDEX idx_node_heartbeats_node" " ON node_heartbeats(node_id, seen_date)",
        ),
    ),
)
