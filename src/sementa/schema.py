"""Append-only schema migrations.

Migrations are never edited after release: a correction is a new
migration. The store checks contiguity (versions 1..N with no gaps)
before applying anything, and applies each migration atomically.
"""

Migration = tuple[int, str, tuple[str, ...]]

MIGRATIONS: tuple[Migration, ...] = (
    (
        1,
        "core collection tables",
        (
            """
            CREATE TABLE taxa (
                id INTEGER PRIMARY KEY,
                genus TEXT NOT NULL,
                species TEXT NOT NULL,
                authority TEXT NOT NULL DEFAULT '',
                family TEXT NOT NULL,
                common_name TEXT NOT NULL DEFAULT '',
                life_form TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (life_form IN ('annual','biennial','perennial','unknown')),
                mating_system TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (mating_system IN
                        ('selfing','outcrossing','mixed','apomictic','unknown')),
                storage_behaviour TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (storage_behaviour IN
                        ('orthodox','recalcitrant','intermediate','unknown')),
                created_at TEXT NOT NULL,
                UNIQUE (genus, species, authority)
            )
            """,
            """
            CREATE TABLE donors (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                donor_type TEXT NOT NULL
                    CHECK (donor_type IN ('institution','person','expedition','company')),
                country TEXT NOT NULL DEFAULT '',
                contact_email TEXT NOT NULL DEFAULT '',
                agreement_status TEXT NOT NULL DEFAULT 'none'
                    CHECK (agreement_status IN ('none','pending','signed','expired')),
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE missions (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                lead_collector TEXT NOT NULL,
                region TEXT NOT NULL DEFAULT '',
                country TEXT NOT NULL DEFAULT '',
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                permit_reference TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','active','completed','cancelled')),
                created_at TEXT NOT NULL,
                CHECK (end_date >= start_date)
            )
            """,
            """
            CREATE TABLE accessions (
                id INTEGER PRIMARY KEY,
                number TEXT NOT NULL UNIQUE,
                taxon_id INTEGER NOT NULL REFERENCES taxa(id),
                donor_id INTEGER REFERENCES donors(id),
                mission_id INTEGER REFERENCES missions(id),
                acquisition_source TEXT NOT NULL
                    CHECK (acquisition_source IN
                        ('collecting','donation','exchange','purchase','regeneration')),
                acquisition_date TEXT NOT NULL,
                origin_country TEXT NOT NULL DEFAULT '',
                biological_status TEXT NOT NULL DEFAULT 'unknown'
                    CHECK (biological_status IN
                        ('wild','weedy','landrace','cultivar','breeding_line',
                         'research_material','unknown')),
                collecting_number TEXT NOT NULL DEFAULT '',
                latitude REAL,
                longitude REAL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','quarantine','deaccessioned')),
                deaccession_reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK ((latitude IS NULL) = (longitude IS NULL))
            )
            """,
            """
            CREATE TABLE chambers (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                chamber_type TEXT NOT NULL
                    CHECK (chamber_type IN ('base','active','temporary','drying')),
                temperature_c REAL NOT NULL,
                relative_humidity REAL NOT NULL,
                capacity_lots INTEGER NOT NULL CHECK (capacity_lots > 0),
                status TEXT NOT NULL DEFAULT 'operational'
                    CHECK (status IN ('operational','maintenance','decommissioned')),
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE seed_lots (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                chamber_id INTEGER REFERENCES chambers(id),
                parent_lot_id INTEGER REFERENCES seed_lots(id),
                harvest_year INTEGER NOT NULL,
                quantity_seeds INTEGER NOT NULL CHECK (quantity_seeds >= 0),
                thousand_seed_weight_g REAL,
                moisture_percent REAL,
                container_type TEXT NOT NULL DEFAULT 'foil_pouch'
                    CHECK (container_type IN
                        ('foil_pouch','glass_jar','plastic_box','paper_envelope','can')),
                status TEXT NOT NULL DEFAULT 'available'
                    CHECK (status IN ('available','reserved','depleted','discarded')),
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE viability_tests (
                id INTEGER PRIMARY KEY,
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                test_date TEXT NOT NULL,
                method TEXT NOT NULL DEFAULT 'germination'
                    CHECK (method IN ('germination','tetrazolium','cut_test','xray')),
                purpose TEXT NOT NULL DEFAULT 'monitoring'
                    CHECK (purpose IN
                        ('initial','monitoring','pre_distribution','post_regeneration')),
                replicates INTEGER NOT NULL CHECK (replicates > 0),
                seeds_tested INTEGER NOT NULL CHECK (seeds_tested > 0),
                normal_seedlings INTEGER NOT NULL CHECK (normal_seedlings >= 0),
                abnormal_seedlings INTEGER NOT NULL DEFAULT 0
                    CHECK (abnormal_seedlings >= 0),
                dormant_seeds INTEGER NOT NULL DEFAULT 0 CHECK (dormant_seeds >= 0),
                dead_seeds INTEGER NOT NULL DEFAULT 0 CHECK (dead_seeds >= 0),
                analyst TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (normal_seedlings + abnormal_seedlings
                       + dormant_seeds + dead_seeds <= seeds_tested)
            )
            """,
            """
            CREATE TABLE audit_log (
                id INTEGER PRIMARY KEY,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                entity TEXT NOT NULL,
                entity_id INTEGER NOT NULL,
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_accessions_taxon ON accessions(taxon_id)",
            "CREATE INDEX idx_lots_accession ON seed_lots(accession_id)",
            "CREATE INDEX idx_lots_chamber ON seed_lots(chamber_id)",
            "CREATE INDEX idx_tests_lot ON viability_tests(lot_id, test_date)",
            "CREATE INDEX idx_audit_entity ON audit_log(entity, entity_id)",
        ),
    ),
    (
        2,
        "distribution tables",
        (
            """
            CREATE TABLE recipients (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                recipient_type TEXT NOT NULL
                    CHECK (recipient_type IN
                        ('institution','researcher','breeder',
                         'farmer_organisation','company')),
                country TEXT NOT NULL DEFAULT '',
                contact_email TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','suspended')),
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE distribution_requests (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                recipient_id INTEGER NOT NULL REFERENCES recipients(id),
                purpose TEXT NOT NULL
                    CHECK (purpose IN
                        ('research','breeding','conservation',
                         'education','commercial')),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN
                        ('draft','submitted','approved','shipped',
                         'received','rejected','cancelled')),
                mta_reference TEXT NOT NULL DEFAULT '',
                mta_status TEXT NOT NULL DEFAULT 'none'
                    CHECK (mta_status IN ('none','pending','signed')),
                fee_per_item_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (fee_per_item_cents >= 0),
                shipping_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (shipping_cents >= 0),
                payment_status TEXT NOT NULL DEFAULT 'unpaid'
                    CHECK (payment_status IN ('unpaid','paid','waived')),
                waiver_reason TEXT NOT NULL DEFAULT '',
                requested_date TEXT NOT NULL,
                shipped_date TEXT,
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE distribution_items (
                id INTEGER PRIMARY KEY,
                request_id INTEGER NOT NULL
                    REFERENCES distribution_requests(id),
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                quantity_seeds INTEGER NOT NULL CHECK (quantity_seeds > 0),
                UNIQUE (request_id, lot_id)
            )
            """,
            "CREATE INDEX idx_items_request ON distribution_items(request_id)",
            "CREATE INDEX idx_items_lot ON distribution_items(lot_id)",
            "CREATE INDEX idx_requests_recipient" " ON distribution_requests(recipient_id)",
        ),
    ),
    (
        3,
        "regeneration grow-out tables",
        (
            """
            CREATE TABLE regeneration_cycles (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                source_lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                reason TEXT NOT NULL
                    CHECK (reason IN ('low_viability','low_stock',
                        'initial_multiplication','safety_duplication',
                        'characterization')),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','sown','growing',
                        'harvested','failed','cancelled')),
                site TEXT NOT NULL,
                isolation_method TEXT NOT NULL DEFAULT 'none'
                    CHECK (isolation_method IN
                        ('none','distance','cage','bagging','temporal')),
                isolation_distance_m REAL,
                sowing_date TEXT,
                expected_harvest_date TEXT,
                seeds_sown INTEGER NOT NULL DEFAULT 0 CHECK (seeds_sown >= 0),
                plants_established INTEGER CHECK (plants_established >= 0),
                harvested_seeds INTEGER CHECK (harvested_seeds > 0),
                harvested_lot_id INTEGER REFERENCES seed_lots(id),
                waiver_reason TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE grow_out_plots (
                id INTEGER PRIMARY KEY,
                cycle_id INTEGER NOT NULL REFERENCES regeneration_cycles(id),
                plot_code TEXT NOT NULL,
                row_count INTEGER NOT NULL CHECK (row_count > 0),
                plants INTEGER NOT NULL DEFAULT 0 CHECK (plants >= 0),
                UNIQUE (cycle_id, plot_code)
            )
            """,
            "CREATE INDEX idx_cycles_accession ON regeneration_cycles(accession_id)",
            "CREATE INDEX idx_plots_cycle ON grow_out_plots(cycle_id)",
        ),
    ),
    (
        4,
        "characterization trait tables",
        (
            """
            CREATE TABLE trait_definitions (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                trait_type TEXT NOT NULL
                    CHECK (trait_type IN ('quantitative','qualitative')),
                unit TEXT NOT NULL DEFAULT '',
                minimum_value REAL,
                maximum_value REAL,
                is_core INTEGER NOT NULL DEFAULT 0 CHECK (is_core IN (0,1)),
                created_at TEXT NOT NULL,
                CHECK (minimum_value IS NULL OR maximum_value IS NULL
                       OR minimum_value < maximum_value)
            )
            """,
            """
            CREATE TABLE trait_scale_values (
                id INTEGER PRIMARY KEY,
                trait_id INTEGER NOT NULL REFERENCES trait_definitions(id),
                value TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                UNIQUE (trait_id, value)
            )
            """,
            """
            CREATE TABLE characterization_observations (
                id INTEGER PRIMARY KEY,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                trait_id INTEGER NOT NULL REFERENCES trait_definitions(id),
                cycle_id INTEGER REFERENCES regeneration_cycles(id),
                observed_date TEXT NOT NULL,
                numeric_value REAL,
                text_value TEXT NOT NULL DEFAULT '',
                sample_size INTEGER NOT NULL DEFAULT 1 CHECK (sample_size > 0),
                observer TEXT NOT NULL,
                method TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK ((numeric_value IS NULL) != (text_value = ''))
            )
            """,
            "CREATE INDEX idx_obs_accession ON characterization_observations(accession_id)",
            "CREATE INDEX idx_obs_trait ON characterization_observations(trait_id)",
        ),
    ),
    (
        5,
        "quarantine and phytosanitary tables",
        (
            """
            CREATE TABLE quarantine_cases (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                lot_id INTEGER REFERENCES seed_lots(id),
                reason TEXT NOT NULL
                    CHECK (reason IN ('pest','disease','weed_seed',
                        'documentation','unknown')),
                organism TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open','inspection','treatment',
                        'cleared','condemned')),
                opened_date TEXT NOT NULL,
                closed_date TEXT,
                inspector TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE quarantine_inspections (
                id INTEGER PRIMARY KEY,
                case_id INTEGER NOT NULL REFERENCES quarantine_cases(id),
                inspection_date TEXT NOT NULL,
                inspector TEXT NOT NULL,
                method TEXT NOT NULL
                    CHECK (method IN ('visual','laboratory','xray','grow_out')),
                result TEXT NOT NULL
                    CHECK (result IN ('negative','positive','inconclusive')),
                findings TEXT NOT NULL DEFAULT ''
            )
            """,
            """
            CREATE TABLE quarantine_treatments (
                id INTEGER PRIMARY KEY,
                case_id INTEGER NOT NULL REFERENCES quarantine_cases(id),
                treatment_date TEXT NOT NULL,
                treatment_type TEXT NOT NULL
                    CHECK (treatment_type IN ('fumigation','heat','cold',
                        'chemical','cleaning')),
                details TEXT NOT NULL,
                applied_by TEXT NOT NULL,
                withholding_days INTEGER NOT NULL DEFAULT 0
                    CHECK (withholding_days >= 0)
            )
            """,
            """
            CREATE TABLE phyto_certificates (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                request_id INTEGER NOT NULL
                    REFERENCES distribution_requests(id),
                issuing_authority TEXT NOT NULL,
                issued_date TEXT NOT NULL,
                expiry_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'issued'
                    CHECK (status IN ('issued','revoked')),
                created_at TEXT NOT NULL,
                CHECK (expiry_date >= issued_date)
            )
            """,
            "CREATE INDEX idx_cases_accession ON quarantine_cases(accession_id)",
            "CREATE INDEX idx_inspections_case ON quarantine_inspections(case_id)",
            "CREATE INDEX idx_treatments_case ON quarantine_treatments(case_id)",
            "CREATE INDEX idx_phyto_request ON phyto_certificates(request_id)",
        ),
    ),
    (
        6,
        "safety duplication tables",
        (
            """
            CREATE TABLE partner_sites (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                contact_email TEXT NOT NULL DEFAULT '',
                agreement_status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (agreement_status IN
                        ('none','pending','signed','expired')),
                storage_conditions TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE safety_deposits (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                site_id INTEGER NOT NULL REFERENCES partner_sites(id),
                quantity_seeds INTEGER NOT NULL CHECK (quantity_seeds > 0),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','shipped','stored',
                        'verified','returned','lost','cancelled')),
                agreement_reference TEXT NOT NULL DEFAULT '',
                shipped_date TEXT,
                stored_date TEXT,
                last_verified_date TEXT,
                created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_deposits_accession ON safety_deposits(accession_id)",
            "CREATE INDEX idx_deposits_site ON safety_deposits(site_id)",
        ),
    ),
    (
        7,
        "permit and invoicing tables",
        (
            """
            CREATE TABLE permits (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                permit_type TEXT NOT NULL
                    CHECK (permit_type IN ('collecting','import','export','research')),
                issuing_authority TEXT NOT NULL,
                country TEXT NOT NULL,
                issued_date TEXT NOT NULL,
                expiry_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','suspended','revoked')),
                mission_id INTEGER REFERENCES missions(id),
                accession_id INTEGER REFERENCES accessions(id),
                request_id INTEGER REFERENCES distribution_requests(id),
                conditions TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (expiry_date >= issued_date)
            )
            """,
            """
            CREATE TABLE invoices (
                id INTEGER PRIMARY KEY,
                code TEXT NOT NULL UNIQUE,
                request_id INTEGER NOT NULL
                    REFERENCES distribution_requests(id),
                issued_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                status TEXT NOT NULL DEFAULT 'issued'
                    CHECK (status IN
                        ('draft','issued','partially_paid','paid','void')),
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (due_date >= issued_date)
            )
            """,
            """
            CREATE TABLE invoice_payments (
                id INTEGER PRIMARY KEY,
                invoice_id INTEGER NOT NULL REFERENCES invoices(id),
                paid_date TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                method TEXT NOT NULL
                    CHECK (method IN ('bank_transfer','card','cash','cheque')),
                reference TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX idx_permits_mission ON permits(mission_id)",
            "CREATE INDEX idx_permits_request ON permits(request_id)",
            "CREATE INDEX idx_invoices_request ON invoices(request_id)",
            "CREATE INDEX idx_payments_invoice ON invoice_payments(invoice_id)",
        ),
    ),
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
)


def check_contiguous(migrations: tuple[Migration, ...] = MIGRATIONS) -> None:
    """Refuse a migration list with gaps, duplicates, or reordering."""
    versions = [version for version, _name, _statements in migrations]
    if versions != list(range(1, len(versions) + 1)):
        raise ValueError(f"migration versions must be contiguous from 1: {versions}")
