"""Latest schema era: migrations 32 onward.

Split from schema_current.py when the current era filled; migrations
stay append-only and assembled in order by schema.py.
"""

from sementa.schema_types import Migration

LATEST_MIGRATIONS: tuple[Migration, ...] = (
    (
        32,
        "public catalogue editions, entries, and releases",
        (
            """
            CREATE TABLE catalogue_editions (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL, version_label TEXT NOT NULL,
                audience TEXT NOT NULL DEFAULT 'public'
                    CHECK (audience IN ('public','researchers','internal')),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','in_review','published',
                        'withdrawn','superseded')),
                embargo_until TEXT,
                licence TEXT NOT NULL DEFAULT 'CC_BY_4.0'
                    CHECK (licence IN ('CC0_1.0','CC_BY_4.0','CC_BY_NC_4.0',
                        'all_rights_reserved','internal_only')),
                editor TEXT NOT NULL DEFAULT '',
                introduction TEXT NOT NULL DEFAULT '',
                supersedes_id INTEGER REFERENCES catalogue_editions(id),
                published_date TEXT,
                withdrawn_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((audience = 'internal') = (licence = 'internal_only')),
                CHECK (supersedes_id IS NULL OR supersedes_id != id),
                CHECK ((status IN ('published','superseded'))
                    = (published_date IS NOT NULL)
                    OR status = 'withdrawn'),
                CHECK ((status = 'withdrawn') = (withdrawn_reason != ''))
            )
            """,
            """
            CREATE TABLE catalogue_entries (
                id INTEGER PRIMARY KEY,
                edition_id INTEGER NOT NULL
                    REFERENCES catalogue_editions(id),
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                decision TEXT NOT NULL DEFAULT 'included'
                    CHECK (decision IN ('included','excluded')),
                exclusion_reason TEXT NOT NULL DEFAULT '',
                featured INTEGER NOT NULL DEFAULT 0
                    CHECK (featured IN (0, 1)),
                display_name TEXT NOT NULL DEFAULT '',
                public_note TEXT NOT NULL DEFAULT '',
                display_order INTEGER NOT NULL DEFAULT 0
                    CHECK (display_order >= 0),
                snapshot_seeds INTEGER CHECK (snapshot_seeds >= 0),
                snapshot_band TEXT NOT NULL DEFAULT ''
                    CHECK (snapshot_band IN ('','none','very_low','low',
                        'moderate','plentiful')),
                snapshot_date TEXT,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (edition_id, accession_id),
                CHECK ((decision = 'excluded') = (exclusion_reason != '')),
                CHECK (decision = 'included' OR
                    (featured = 0 AND display_order = 0
                     AND snapshot_seeds IS NULL AND snapshot_band = ''
                     AND snapshot_date IS NULL)),
                CHECK (decision = 'excluded' OR
                    (display_order >= 1 AND snapshot_seeds IS NOT NULL
                     AND snapshot_band != '' AND snapshot_date IS NOT NULL)),
                CHECK (featured = 0 OR snapshot_band != 'none')
            )
            """,
            """
            CREATE TABLE catalogue_releases (
                id INTEGER PRIMARY KEY,
                edition_id INTEGER NOT NULL
                    REFERENCES catalogue_editions(id),
                format TEXT NOT NULL
                    CHECK (format IN ('csv','html','text')),
                channel TEXT NOT NULL DEFAULT 'web'
                    CHECK (channel IN ('web','email','print','partner',
                        'archive')),
                released_date TEXT NOT NULL,
                released_by TEXT NOT NULL DEFAULT '',
                checksum TEXT NOT NULL DEFAULT ''
                    CHECK (checksum = '' OR (length(checksum) = 64
                        AND checksum NOT GLOB '*[^0-9a-f]*')),
                entry_count INTEGER NOT NULL CHECK (entry_count >= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
            )
            """,
            "CREATE UNIQUE INDEX idx_catalogue_entry_order"
            " ON catalogue_entries(edition_id, display_order)"
            " WHERE decision = 'included'",
            "CREATE INDEX idx_catalogue_entries_accession"
            " ON catalogue_entries(accession_id, edition_id)",
            "CREATE INDEX idx_catalogue_editions_status"
            " ON catalogue_editions(status, audience, published_date)",
            "CREATE INDEX idx_catalogue_releases_edition"
            " ON catalogue_releases(edition_id, released_date)",
        ),
    ),
    (
        33,
        "molecular marker panels, genotype samples, and allele calls",
        (
            """
            CREATE TABLE marker_panels (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                marker_type TEXT NOT NULL DEFAULT 'ssr'
                    CHECK (marker_type IN ('ssr','snp','dart','isozyme',
                        'rflp','sequencing')),
                family TEXT NOT NULL DEFAULT '',
                locus_count INTEGER NOT NULL CHECK (locus_count >= 1),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','active','retired')),
                provider TEXT NOT NULL DEFAULT '',
                retired_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'retired') = (retired_reason != ''))
            )
            """,
            """
            CREATE TABLE genotype_samples (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                panel_id INTEGER NOT NULL REFERENCES marker_panels(id),
                tissue TEXT NOT NULL DEFAULT 'leaf'
                    CHECK (tissue IN ('leaf','seed','seedling','root',
                        'embryo','pollen')),
                collected_date TEXT NOT NULL,
                dna_concentration REAL
                    CHECK (dna_concentration IS NULL
                        OR dna_concentration >= 0),
                purity_ratio REAL
                    CHECK (purity_ratio IS NULL
                        OR (purity_ratio >= 0 AND purity_ratio <= 3)),
                status TEXT NOT NULL DEFAULT 'collected'
                    CHECK (status IN ('collected','extracted','genotyped',
                        'failed','discarded')),
                failure_reason TEXT NOT NULL DEFAULT '',
                genotyped_date TEXT,
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status IN ('failed','discarded'))
                    = (failure_reason != '')),
                CHECK ((status = 'genotyped') = (genotyped_date IS NOT NULL)),
                CHECK (status != 'extracted' OR dna_concentration IS NOT NULL)
            )
            """,
            """
            CREATE TABLE allele_calls (
                id INTEGER PRIMARY KEY,
                sample_id INTEGER NOT NULL REFERENCES genotype_samples(id),
                locus TEXT NOT NULL,
                allele_a TEXT NOT NULL DEFAULT '',
                allele_b TEXT NOT NULL DEFAULT '',
                call_quality REAL NOT NULL DEFAULT 1.0
                    CHECK (call_quality >= 0 AND call_quality <= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (sample_id, locus),
                CHECK (allele_a != '' OR allele_b != '')
            )
            """,
            "CREATE INDEX idx_samples_accession" " ON genotype_samples(accession_id, status)",
            "CREATE INDEX idx_samples_panel" " ON genotype_samples(panel_id, status)",
            "CREATE INDEX idx_calls_sample_locus" " ON allele_calls(sample_id, locus)",
            "CREATE INDEX idx_panels_status" " ON marker_panels(status, marker_type)",
        ),
    ),
    (
        34,
        "in-vitro culture lines, subculture events, acclimatisation",
        (
            """
            CREATE TABLE culture_lines (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                accession_id INTEGER NOT NULL REFERENCES accessions(id),
                explant TEXT NOT NULL DEFAULT 'shoot_tip'
                    CHECK (explant IN ('shoot_tip','nodal_segment',
                        'leaf_disc','embryo','meristem','callus','seed')),
                medium TEXT NOT NULL DEFAULT 'ms'
                    CHECK (medium IN ('ms','half_ms','woody_plant',
                        'b5','n6','custom')),
                status TEXT NOT NULL DEFAULT 'initiated'
                    CHECK (status IN ('initiated','multiplying','rooting',
                        'acclimatising','established','contaminated',
                        'discarded')),
                initiated_date TEXT NOT NULL,
                vessel_count INTEGER NOT NULL DEFAULT 1
                    CHECK (vessel_count >= 0),
                subculture_interval_days INTEGER NOT NULL DEFAULT 28
                    CHECK (subculture_interval_days BETWEEN 1 AND 365),
                last_subculture_date TEXT,
                established_date TEXT,
                loss_reason TEXT NOT NULL DEFAULT '',
                operator TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status IN ('contaminated','discarded'))
                    = (loss_reason != '')),
                CHECK ((status = 'established')
                    = (established_date IS NOT NULL)),
                CHECK (status NOT IN ('multiplying','rooting')
                    OR vessel_count >= 1)
            )
            """,
            """
            CREATE TABLE subculture_events (
                id INTEGER PRIMARY KEY,
                line_id INTEGER NOT NULL REFERENCES culture_lines(id),
                event_date TEXT NOT NULL,
                vessels_before INTEGER NOT NULL CHECK (vessels_before >= 1),
                vessels_after INTEGER NOT NULL CHECK (vessels_after >= 0),
                contaminated_vessels INTEGER NOT NULL DEFAULT 0
                    CHECK (contaminated_vessels >= 0),
                operator TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (contaminated_vessels <= vessels_before)
            )
            """,
            """
            CREATE TABLE acclimatisation_batches (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                line_id INTEGER NOT NULL REFERENCES culture_lines(id),
                started_date TEXT NOT NULL,
                plantlets_moved INTEGER NOT NULL
                    CHECK (plantlets_moved >= 1),
                plantlets_survived INTEGER
                    CHECK (plantlets_survived IS NULL
                        OR plantlets_survived >= 0),
                status TEXT NOT NULL DEFAULT 'in_progress'
                    CHECK (status IN ('in_progress','completed','failed')),
                location TEXT NOT NULL DEFAULT '',
                completed_date TEXT,
                failure_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (plantlets_survived IS NULL
                    OR plantlets_survived <= plantlets_moved),
                CHECK ((status != 'in_progress')
                    = (completed_date IS NOT NULL)),
                CHECK ((status = 'failed') = (failure_reason != '')),
                CHECK (status != 'completed'
                    OR plantlets_survived IS NOT NULL)
            )
            """,
            "CREATE INDEX idx_culture_lines_accession" " ON culture_lines(accession_id, status)",
            "CREATE INDEX idx_culture_lines_status"
            " ON culture_lines(status, last_subculture_date)",
            "CREATE INDEX idx_subculture_line" " ON subculture_events(line_id, event_date)",
            "CREATE INDEX idx_acclimatisation_line" " ON acclimatisation_batches(line_id, status)",
        ),
    ),
    (
        35,
        "seed orchard blocks, trees, and harvests",
        (
            """
        CREATE TABLE orchard_blocks (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL, site TEXT NOT NULL,
            purpose TEXT NOT NULL DEFAULT 'seed_production'
                CHECK (purpose IN ('seed_production','field_genebank',
                    'breeding','conservation','research')),
            focus_accession_id INTEGER REFERENCES accessions(id),
            planting_year INTEGER NOT NULL
                CHECK (planting_year BETWEEN 1900 AND 2100),
            row_count INTEGER NOT NULL CHECK (row_count BETWEEN 1 AND 200),
            trees_per_row INTEGER NOT NULL
                CHECK (trees_per_row BETWEEN 1 AND 500),
            spacing_m REAL NOT NULL CHECK (spacing_m BETWEEN 0.5 AND 50),
            row_spacing_m REAL NOT NULL
                CHECK (row_spacing_m BETWEEN 0.5 AND 50),
            isolation_distance_m REAL
                CHECK (isolation_distance_m BETWEEN 0 AND 100000),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','planted','bearing',
                    'retired','removed')),
            first_bearing_year INTEGER
                CHECK (first_bearing_year BETWEEN 1900 AND 2100),
            status_reason TEXT NOT NULL DEFAULT '',
            manager TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status != 'bearing' OR first_bearing_year IS NOT NULL),
            CHECK (status NOT IN ('planned','planted')
                OR first_bearing_year IS NULL),
            CHECK (first_bearing_year IS NULL
                OR first_bearing_year >= planting_year),
            CHECK ((status IN ('retired','removed'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE orchard_trees (
            id INTEGER PRIMARY KEY,
            block_id INTEGER NOT NULL REFERENCES orchard_blocks(id),
            accession_id INTEGER NOT NULL REFERENCES accessions(id),
            row_number INTEGER NOT NULL CHECK (row_number >= 1),
            position INTEGER NOT NULL CHECK (position >= 1),
            clone_code TEXT NOT NULL DEFAULT '',
            rootstock TEXT NOT NULL DEFAULT '',
            planted_date TEXT NOT NULL,
            health_status TEXT NOT NULL DEFAULT 'healthy'
                CHECK (health_status IN ('healthy','stressed',
                    'diseased','dead','missing')),
            removed_date TEXT,
            removal_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((removed_date IS NULL) = (removal_reason = '')),
            CHECK (removed_date IS NULL OR removed_date >= planted_date)
        )
        """,
            """
        CREATE TABLE orchard_harvests (
            id INTEGER PRIMARY KEY,
            block_id INTEGER NOT NULL REFERENCES orchard_blocks(id),
            season_year INTEGER NOT NULL
                CHECK (season_year BETWEEN 1900 AND 2100),
            harvest_date TEXT NOT NULL,
            quantity_kg REAL NOT NULL
                CHECK (quantity_kg > 0 AND quantity_kg <= 100000),
            seeds_collected INTEGER NOT NULL DEFAULT 0
                CHECK (seeds_collected >= 0),
            germination_percent REAL
                CHECK (germination_percent BETWEEN 0 AND 100),
            destination_lot_code TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'recorded'
                CHECK (status IN ('recorded','tested','banked','rejected')),
            rejection_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status NOT IN ('tested','banked')
                OR germination_percent IS NOT NULL),
            CHECK (status != 'banked'
                OR (germination_percent >= 85
                    AND destination_lot_code != '')),
            CHECK ((status = 'rejected') = (rejection_reason != ''))
        )
        """,
            # One standing tree per position; a removed tree keeps its
            # history row and frees the spot for a replacement planting.
            "CREATE UNIQUE INDEX idx_orchard_tree_position"
            " ON orchard_trees(block_id, row_number, position)"
            " WHERE removed_date IS NULL",
            "CREATE INDEX idx_orchard_trees_accession" " ON orchard_trees(accession_id, block_id)",
            "CREATE INDEX idx_orchard_trees_block_health"
            " ON orchard_trees(block_id, health_status, removed_date)",
            "CREATE INDEX idx_orchard_blocks_status"
            " ON orchard_blocks(status, site, planting_year)",
            "CREATE INDEX idx_orchard_harvests_block"
            " ON orchard_harvests(block_id, season_year, status)",
            "CREATE INDEX idx_orchard_harvests_status" " ON orchard_harvests(status, harvest_date)",
        ),
    ),
    (
        36,
        "passport-data interchange packages, records, and issues",
        (
            """
        CREATE TABLE exchange_packages (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            partner_name TEXT NOT NULL,
            direction TEXT NOT NULL DEFAULT 'outbound'
                CHECK (direction IN ('inbound','outbound')),
            standard TEXT NOT NULL DEFAULT 'MCPD_v2_1'
                CHECK (standard IN ('MCPD_v2_1','Genesys','EURISCO',
                    'DarwinCore')),
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','validated','sent','received',
                    'accepted','rejected','archived')),
            record_count INTEGER NOT NULL DEFAULT 0
                CHECK (record_count >= 0),
            checksum TEXT NOT NULL DEFAULT ''
                CHECK (checksum = '' OR (length(checksum) = 64
                    AND checksum NOT GLOB '*[^0-9a-f]*')),
            contact TEXT NOT NULL DEFAULT '',
            validated_date TEXT, sent_date TEXT, received_date TEXT,
            decided_date TEXT,
            decision_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status != 'sent' OR direction = 'outbound'),
            CHECK (status != 'received' OR direction = 'inbound'),
            CHECK (sent_date IS NULL OR direction = 'outbound'),
            CHECK (received_date IS NULL OR direction = 'inbound'),
            CHECK (status != 'draft' OR validated_date IS NULL),
            CHECK (status NOT IN ('validated','sent','received',
                    'accepted','rejected')
                OR validated_date IS NOT NULL),
            CHECK (status != 'rejected' OR decision_reason != ''),
            CHECK (status NOT IN ('accepted','rejected')
                OR decided_date IS NOT NULL)
        )
        """,
            """
        CREATE TABLE interchange_records (
            id INTEGER PRIMARY KEY,
            package_id INTEGER NOT NULL
                REFERENCES exchange_packages(id),
            accession_number TEXT NOT NULL,
            institute_code TEXT NOT NULL DEFAULT '',
            taxon_name TEXT NOT NULL DEFAULT '',
            country_of_origin TEXT NOT NULL DEFAULT '',
            biological_status TEXT NOT NULL DEFAULT '',
            acquisition_date TEXT NOT NULL DEFAULT '',
            collecting_number TEXT NOT NULL DEFAULT '',
            completeness_score REAL NOT NULL DEFAULT 0
                CHECK (completeness_score BETWEEN 0 AND 100),
            validation_status TEXT NOT NULL DEFAULT 'unchecked'
                CHECK (validation_status IN
                    ('unchecked','valid','warning','error')),
            issue_text TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            UNIQUE (package_id, accession_number)
        )
        """,
            """
        CREATE TABLE interchange_issues (
            id INTEGER PRIMARY KEY,
            package_id INTEGER NOT NULL
                REFERENCES exchange_packages(id),
            record_id INTEGER REFERENCES interchange_records(id),
            severity TEXT NOT NULL DEFAULT 'warning'
                CHECK (severity IN ('error','warning','info')),
            field_name TEXT NOT NULL,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','resolved','waived')),
            origin TEXT NOT NULL DEFAULT 'manual'
                CHECK (origin IN ('auto','manual')),
            resolution_reason TEXT NOT NULL DEFAULT '',
            detected_date TEXT NOT NULL,
            resolved_date TEXT,
            created_at TEXT NOT NULL,
            CHECK (status != 'waived' OR resolution_reason != ''),
            CHECK ((status = 'open') = (resolved_date IS NULL))
        )
        """,
            "CREATE INDEX idx_exchange_packages_status"
            " ON exchange_packages(status, direction, standard)",
            "CREATE INDEX idx_exchange_packages_partner"
            " ON exchange_packages(partner_name, status)",
            "CREATE INDEX idx_interchange_records_package"
            " ON interchange_records(package_id, validation_status)",
            "CREATE INDEX idx_interchange_issues_package"
            " ON interchange_issues(package_id, status, severity)",
            "CREATE INDEX idx_interchange_issues_record"
            " ON interchange_issues(record_id, status)",
        ),
    ),
    (
        37,
        "controlled crossing blocks, parents, and pollination events",
        (
            """
        CREATE TABLE crossing_blocks (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            accession_id INTEGER NOT NULL REFERENCES accessions(id),
            regeneration_cycle_id INTEGER
                REFERENCES regeneration_cycles(id),
            season TEXT NOT NULL,
            isolation_method TEXT NOT NULL DEFAULT 'cage'
                CHECK (isolation_method IN
                    ('cage','bagging','distance','hand')),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','isolated','pollinating',
                    'harvested','closed','cancelled')),
            planned_parents INTEGER NOT NULL
                CHECK (planned_parents >= 2),
            pollinator TEXT NOT NULL DEFAULT '',
            isolated_date TEXT,
            harvested_date TEXT,
            waiver_reason TEXT NOT NULL DEFAULT '',
            closure_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status NOT IN ('isolated','pollinating','harvested',
                    'closed')
                OR isolated_date IS NOT NULL),
            CHECK ((status IN ('harvested','closed'))
                = (harvested_date IS NOT NULL)),
            CHECK (harvested_date IS NULL OR isolated_date IS NULL
                OR harvested_date >= isolated_date),
            CHECK (status != 'cancelled' OR closure_reason != ''),
            CHECK (closure_reason = ''
                OR status IN ('closed','cancelled'))
        )
        """,
            """
        CREATE TABLE crossing_parents (
            id INTEGER PRIMARY KEY,
            block_id INTEGER NOT NULL REFERENCES crossing_blocks(id),
            label TEXT NOT NULL,
            accession_id INTEGER REFERENCES accessions(id),
            role TEXT NOT NULL DEFAULT 'both'
                CHECK (role IN ('mother','father','both')),
            plant_count INTEGER NOT NULL DEFAULT 1
                CHECK (plant_count >= 1),
            flowering_start TEXT,
            flowering_end TEXT,
            removed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            UNIQUE (block_id, label),
            CHECK ((flowering_start IS NULL)
                = (flowering_end IS NULL)),
            CHECK (flowering_end IS NULL
                OR flowering_end >= flowering_start)
        )
        """,
            """
        CREATE TABLE crossing_events (
            id INTEGER PRIMARY KEY,
            block_id INTEGER NOT NULL REFERENCES crossing_blocks(id),
            event_date TEXT NOT NULL,
            kind TEXT NOT NULL
                CHECK (kind IN ('emasculation','bagging','pollination',
                    'unbagging','seed_set','inspection')),
            mother_label TEXT,
            father_label TEXT,
            flowers_treated INTEGER NOT NULL DEFAULT 0
                CHECK (flowers_treated >= 0),
            seed_set_count INTEGER CHECK (seed_set_count >= 0),
            operator TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            FOREIGN KEY (block_id, mother_label)
                REFERENCES crossing_parents(block_id, label),
            FOREIGN KEY (block_id, father_label)
                REFERENCES crossing_parents(block_id, label),
            CHECK ((kind = 'seed_set') = (seed_set_count IS NOT NULL)),
            CHECK (seed_set_count IS NULL
                OR seed_set_count <= flowers_treated),
            CHECK (kind = 'inspection' OR flowers_treated >= 1),
            CHECK (kind != 'inspection' OR flowers_treated = 0),
            CHECK (kind NOT IN ('pollination','seed_set')
                OR (mother_label IS NOT NULL
                    AND father_label IS NOT NULL)),
            CHECK (kind NOT IN ('emasculation','bagging','unbagging')
                OR (mother_label IS NOT NULL AND father_label IS NULL)),
            CHECK (kind != 'inspection' OR father_label IS NULL)
        )
        """,
            "CREATE INDEX idx_crossing_blocks_accession"
            " ON crossing_blocks(accession_id, status)",
            "CREATE INDEX idx_crossing_blocks_season" " ON crossing_blocks(season, status)",
            "CREATE INDEX idx_crossing_blocks_cycle" " ON crossing_blocks(regeneration_cycle_id)",
            "CREATE INDEX idx_crossing_parents_accession" " ON crossing_parents(accession_id)",
            "CREATE INDEX idx_crossing_events_block"
            " ON crossing_events(block_id, event_date, kind)",
            "CREATE INDEX idx_crossing_events_combination"
            " ON crossing_events(block_id, mother_label, father_label, kind)",
        ),
    ),
    (
        38,
        "safety verification rounds, items, and discrepancy cases",
        (
            """
        CREATE TABLE verification_rounds (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            partner_site_id INTEGER NOT NULL
                REFERENCES partner_sites(id),
            scheduled_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','dispatched','in_progress',
                    'completed','cancelled')),
            sample_size INTEGER NOT NULL CHECK (sample_size >= 1),
            method TEXT NOT NULL DEFAULT 'visual'
                CHECK (method IN ('visual','germination','count',
                    'mixed')),
            verifier TEXT NOT NULL DEFAULT '',
            dispatched_date TEXT,
            started_date TEXT,
            completed_date TEXT,
            cancelled_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'completed')
                = (completed_date IS NOT NULL)),
            CHECK ((status = 'cancelled')
                = (cancelled_reason != '')),
            CHECK (status NOT IN ('dispatched','in_progress',
                    'completed')
                OR dispatched_date IS NOT NULL),
            CHECK (status NOT IN ('in_progress','completed')
                OR started_date IS NOT NULL),
            CHECK (dispatched_date IS NULL OR started_date IS NULL
                OR started_date >= dispatched_date),
            CHECK (started_date IS NULL OR completed_date IS NULL
                OR completed_date >= started_date)
        )
        """,
            """
        CREATE TABLE verification_items (
            id INTEGER PRIMARY KEY,
            round_id INTEGER NOT NULL
                REFERENCES verification_rounds(id),
            safety_deposit_id INTEGER NOT NULL
                REFERENCES safety_deposits(id),
            expected_seeds INTEGER NOT NULL
                CHECK (expected_seeds >= 1),
            observed_seeds INTEGER
                CHECK (observed_seeds IS NULL
                    OR observed_seeds >= 0),
            condition TEXT
                CHECK (condition IS NULL OR condition IN
                    ('intact','damaged','missing','mouldy')),
            verdict TEXT NOT NULL DEFAULT 'pending'
                CHECK (verdict IN ('pending','confirmed',
                    'discrepancy')),
            observed_date TEXT,
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            UNIQUE (round_id, safety_deposit_id),
            CHECK ((verdict = 'pending') = (condition IS NULL)),
            CHECK ((verdict = 'pending') = (observed_date IS NULL)),
            CHECK (verdict != 'pending' OR observed_seeds IS NULL),
            CHECK (condition != 'missing'
                OR observed_seeds IS NULL OR observed_seeds = 0)
        )
        """,
            """
        CREATE TABLE discrepancy_cases (
            id INTEGER PRIMARY KEY,
            item_id INTEGER NOT NULL UNIQUE
                REFERENCES verification_items(id),
            severity TEXT NOT NULL
                CHECK (severity IN ('minor','major','critical')),
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','investigating','resolved',
                    'written_off')),
            resolution_reason TEXT NOT NULL DEFAULT '',
            opened_date TEXT NOT NULL,
            resolved_date TEXT,
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('resolved','written_off'))
                = (resolved_date IS NOT NULL)),
            CHECK ((status IN ('resolved','written_off'))
                = (resolution_reason != '')),
            CHECK (resolved_date IS NULL
                OR resolved_date >= opened_date)
        )
        """,
            "CREATE INDEX idx_verification_rounds_site"
            " ON verification_rounds(partner_site_id, status, scheduled_date)",
            "CREATE INDEX idx_verification_rounds_status"
            " ON verification_rounds(status, scheduled_date)",
            "CREATE INDEX idx_verification_items_round" " ON verification_items(round_id, verdict)",
            "CREATE INDEX idx_verification_items_deposit"
            " ON verification_items(safety_deposit_id, verdict, observed_date)",
            "CREATE INDEX idx_discrepancy_cases_status"
            " ON discrepancy_cases(status, severity, opened_date)",
        ),
    ),
    (
        39,
        "distribution backorders and stock reservations",
        (
            """
        CREATE TABLE backorders (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            request_id INTEGER NOT NULL
                REFERENCES distribution_requests(id),
            accession_id INTEGER NOT NULL REFERENCES accessions(id),
            distribution_item_id INTEGER
                REFERENCES distribution_items(id),
            quantity_wanted INTEGER NOT NULL
                CHECK (quantity_wanted >= 1),
            quantity_filled INTEGER NOT NULL DEFAULT 0
                CHECK (quantity_filled >= 0
                    AND quantity_filled <= quantity_wanted),
            status TEXT NOT NULL DEFAULT 'waiting'
                CHECK (status IN ('waiting','partially_filled',
                    'filled','cancelled','expired')),
            priority TEXT NOT NULL DEFAULT 'normal'
                CHECK (priority IN ('low','normal','high','critical')),
            requested_date TEXT NOT NULL,
            needed_by TEXT,
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (needed_by IS NULL OR needed_by >= requested_date),
            CHECK ((status = 'waiting') = (quantity_filled = 0)
                OR status IN ('cancelled','expired')),
            CHECK (status != 'partially_filled'
                OR (quantity_filled > 0
                    AND quantity_filled < quantity_wanted)),
            CHECK ((status = 'filled')
                = (quantity_filled = quantity_wanted)),
            CHECK ((status IN ('cancelled','expired'))
                = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE stock_reservations (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
            request_id INTEGER NOT NULL
                REFERENCES distribution_requests(id),
            quantity_reserved INTEGER NOT NULL
                CHECK (quantity_reserved >= 1),
            status TEXT NOT NULL DEFAULT 'held'
                CHECK (status IN ('held','released','consumed',
                    'expired')),
            held_date TEXT NOT NULL,
            expires_date TEXT NOT NULL,
            reason TEXT NOT NULL,
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (expires_date > held_date),
            CHECK (status != 'held' OR closed_reason = '')
        )
        """,
            "CREATE UNIQUE INDEX idx_backorders_open_line"
            " ON backorders(request_id, accession_id)"
            " WHERE status IN ('waiting','partially_filled')",
            "CREATE INDEX idx_backorders_queue" " ON backorders(status, needed_by, requested_date)",
            "CREATE INDEX idx_backorders_request" " ON backorders(request_id, status)",
            "CREATE INDEX idx_backorders_accession" " ON backorders(accession_id, status)",
            "CREATE UNIQUE INDEX idx_reservations_live_hold"
            " ON stock_reservations(lot_id, request_id)"
            " WHERE status = 'held'",
            "CREATE INDEX idx_reservations_lot" " ON stock_reservations(lot_id, status)",
            "CREATE INDEX idx_reservations_request" " ON stock_reservations(request_id, status)",
            "CREATE INDEX idx_reservations_expiry" " ON stock_reservations(status, expires_date)",
        ),
    ),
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
    # CHECK rationale, for the integrator:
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
    (
        47,
        "grower contracts and contract grow-outs",
        (
            """
        CREATE TABLE grower_contracts (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            grower_name TEXT NOT NULL,
            grower_type TEXT NOT NULL
                CHECK (grower_type IN ('farm','institute','company',
                    'cooperative','individual')),
            country TEXT NOT NULL,
            contact_email TEXT NOT NULL DEFAULT '',
            season_year INTEGER NOT NULL
                CHECK (season_year BETWEEN 1950 AND 2100),
            payment_terms TEXT NOT NULL
                CHECK (payment_terms IN ('per_kg','per_lot',
                    'fixed_fee','in_kind')),
            signed_date TEXT,
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','active','completed',
                    'terminated')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('active','completed'))
                = (signed_date IS NOT NULL)
                OR status = 'terminated'),
            CHECK (status != 'draft' OR signed_date IS NULL)
        )
        """,
            """
        CREATE TABLE grow_outs (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            contract_id INTEGER NOT NULL
                REFERENCES grower_contracts(id),
            accession_id INTEGER NOT NULL REFERENCES accessions(id),
            crop_name TEXT NOT NULL,
            area_hectares REAL NOT NULL CHECK (area_hectares > 0),
            seed_sent_grams REAL NOT NULL CHECK (seed_sent_grams > 0),
            sowing_date TEXT,
            expected_harvest_date TEXT NOT NULL,
            harvested_date TEXT,
            harvested_grams REAL CHECK (harvested_grams > 0),
            returned_grams REAL CHECK (returned_grams > 0),
            returned_date TEXT,
            germination_percent REAL
                CHECK (germination_percent BETWEEN 0 AND 100),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','sown','growing',
                    'harvested','returned','failed','cancelled')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('sown','growing','harvested','returned'))
                = (sowing_date IS NOT NULL)
                OR status IN ('failed','cancelled')),
            CHECK ((status IN ('harvested','returned'))
                = (harvested_grams IS NOT NULL)
                OR status = 'failed'),
            CHECK ((harvested_grams IS NULL)
                = (harvested_date IS NULL)),
            CHECK ((status = 'returned')
                = (returned_grams IS NOT NULL)),
            CHECK ((status = 'returned')
                = (returned_date IS NOT NULL)),
            CHECK ((status = 'returned')
                = (germination_percent IS NOT NULL)),
            CHECK (returned_grams IS NULL
                OR returned_grams <= harvested_grams),
            CHECK (sowing_date IS NULL
                OR sowing_date <= expected_harvest_date),
            CHECK (harvested_date IS NULL OR sowing_date IS NULL
                OR harvested_date >= sowing_date),
            CHECK (returned_date IS NULL OR harvested_date IS NULL
                OR returned_date >= harvested_date)
        )
        """,
            "CREATE INDEX idx_grower_contracts_status" " ON grower_contracts(status, season_year)",
            "CREATE INDEX idx_grower_contracts_grower"
            " ON grower_contracts(grower_name, season_year)",
            "CREATE INDEX idx_grower_contracts_type" " ON grower_contracts(grower_type, country)",
            "CREATE INDEX idx_grow_outs_contract" " ON grow_outs(contract_id, status)",
            "CREATE INDEX idx_grow_outs_accession" " ON grow_outs(accession_id, status)",
            "CREATE INDEX idx_grow_outs_expected" " ON grow_outs(status, expected_harvest_date)",
            "CREATE INDEX idx_grow_outs_harvested" " ON grow_outs(status, harvested_date)",
        ),
    ),
    (
        48,
        "seed destruction orders and items",
        (
            """
        CREATE TABLE destruction_orders (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            reason TEXT NOT NULL
                CHECK (reason IN ('non_viable','contaminated',
                    'quarantine_condemned','deaccessioned',
                    'duplicate_excess','expired_treatment')),
            method TEXT NOT NULL
                CHECK (method IN ('incineration','autoclave',
                    'deep_burial','chemical_devitalisation',
                    'composting_heat')),
            requested_by TEXT NOT NULL,
            approved_by TEXT,
            scheduled_date TEXT,
            executed_date TEXT,
            witness TEXT,
            certificate_reference TEXT,
            status TEXT NOT NULL DEFAULT 'requested'
                CHECK (status IN ('requested','approved',
                    'executed','certified','rejected','cancelled')),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (status NOT IN ('approved','executed','certified')
                OR approved_by IS NOT NULL),
            CHECK (status NOT IN ('requested','rejected')
                OR approved_by IS NULL),
            CHECK (status NOT IN ('approved','executed','certified')
                OR scheduled_date IS NOT NULL),
            CHECK ((status IN ('executed','certified'))
                = (executed_date IS NOT NULL)),
            CHECK ((status IN ('executed','certified'))
                = (witness IS NOT NULL)),
            CHECK ((status = 'certified')
                = (certificate_reference IS NOT NULL)),
            CHECK (approved_by IS NULL
                OR lower(approved_by) != lower(requested_by)),
            CHECK (witness IS NULL
                OR lower(witness) != lower(requested_by))
        )
        """,
            """
        CREATE TABLE destruction_items (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            order_id INTEGER NOT NULL
                REFERENCES destruction_orders(id),
            lot_id INTEGER NOT NULL
                REFERENCES seed_lots(id),
            quantity_seeds INTEGER NOT NULL
                CHECK (quantity_seeds > 0),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            UNIQUE (order_id, lot_id)
        )
        """,
            "CREATE INDEX idx_destruction_orders_status"
            " ON destruction_orders(status, scheduled_date)",
            "CREATE INDEX idx_destruction_orders_reason" " ON destruction_orders(reason, status)",
            "CREATE INDEX idx_destruction_orders_method" " ON destruction_orders(method, status)",
            "CREATE INDEX idx_destruction_orders_executed"
            " ON destruction_orders(executed_date, method)",
            "CREATE INDEX idx_destruction_items_order" " ON destruction_items(order_id, lot_id)",
            "CREATE INDEX idx_destruction_items_lot" " ON destruction_items(lot_id, order_id)",
        ),
    ),
    (
        49,
        "controlled documents and staff acknowledgements",
        (
            """
        CREATE TABLE controlled_documents (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            doc_type TEXT NOT NULL
                CHECK (doc_type IN ('procedure','work_instruction',
                    'form','policy','manual')),
            owner TEXT NOT NULL,
            area TEXT NOT NULL
                CHECK (area IN ('storage','viability',
                    'documentation','distribution','safety',
                    'facilities')),
            version_label TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','in_review','effective',
                    'superseded','withdrawn')),
            effective_date TEXT,
            review_due_date TEXT,
            supersedes_id INTEGER
                REFERENCES controlled_documents(id),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (supersedes_id IS NULL OR supersedes_id != id),
            CHECK (effective_date IS NULL OR review_due_date IS NULL
                OR review_due_date > effective_date),
            CHECK (status NOT IN ('effective','superseded')
                OR (effective_date IS NOT NULL
                    AND review_due_date IS NOT NULL)),
            CHECK (status != 'withdrawn' OR notes != '')
        )
        """,
            """
        CREATE TABLE document_acknowledgements (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            document_id INTEGER NOT NULL
                REFERENCES controlled_documents(id),
            staff_name TEXT NOT NULL,
            acknowledged_date TEXT NOT NULL,
            training_required INTEGER NOT NULL DEFAULT 0
                CHECK (training_required IN (0, 1)),
            training_completed_date TEXT,
            created_at TEXT NOT NULL,
            CHECK (training_completed_date IS NULL
                OR training_completed_date >= acknowledged_date),
            CHECK (training_completed_date IS NULL
                OR training_required = 1)
        )
        """,
            "CREATE UNIQUE INDEX idx_controlled_documents_live_title"
            " ON controlled_documents(lower(title), area)"
            " WHERE status = 'effective'",
            "CREATE INDEX idx_controlled_documents_status"
            " ON controlled_documents(status, review_due_date)",
            "CREATE INDEX idx_controlled_documents_area" " ON controlled_documents(area, status)",
            "CREATE INDEX idx_controlled_documents_type"
            " ON controlled_documents(doc_type, status)",
            "CREATE INDEX idx_controlled_documents_owner" " ON controlled_documents(owner, status)",
            "CREATE INDEX idx_controlled_documents_supersedes"
            " ON controlled_documents(supersedes_id)",
            "CREATE UNIQUE INDEX idx_document_acknowledgements_staff"
            " ON document_acknowledgements(document_id,"
            " lower(staff_name))",
            "CREATE INDEX idx_document_acknowledgements_document"
            " ON document_acknowledgements(document_id,"
            " acknowledged_date)",
            "CREATE INDEX idx_document_acknowledgements_training"
            " ON document_acknowledgements(training_required,"
            " training_completed_date)",
        ),
    ),
    (
        50,
        "laboratory chemical products and batches",
        (
            """
        CREATE TABLE chemical_products (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            cas_number TEXT NOT NULL DEFAULT ''
                CHECK (cas_number = '' OR cas_number GLOB
                    '[0-9]*-[0-9][0-9]-[0-9]'),
            hazard_class TEXT NOT NULL
                CHECK (hazard_class IN ('flammable','corrosive',
                    'toxic','oxidising','irritant','environmental',
                    'none')),
            storage_zone TEXT NOT NULL
                CHECK (storage_zone IN ('flammables_cabinet',
                    'acids_cabinet','general_store','cold_room',
                    'desiccator')),
            unit TEXT NOT NULL
                CHECK (unit IN ('ml','g','litre','kg')),
            reorder_level REAL NOT NULL DEFAULT 0
                CHECK (reorder_level >= 0),
            sds_reference TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','withdrawn')),
            withdrawn_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'withdrawn')
                = (withdrawn_reason != '')),
            CHECK (hazard_class != 'flammable'
                OR storage_zone = 'flammables_cabinet'),
            CHECK (hazard_class != 'corrosive'
                OR storage_zone = 'acids_cabinet')
        )
        """,
            """
        CREATE TABLE chemical_batches (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            product_id INTEGER NOT NULL
                REFERENCES chemical_products(id),
            lot_reference TEXT NOT NULL,
            quantity_received REAL NOT NULL
                CHECK (quantity_received > 0),
            quantity_remaining REAL NOT NULL
                CHECK (quantity_remaining >= 0
                    AND quantity_remaining <= quantity_received),
            received_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            opened_date TEXT,
            status TEXT NOT NULL DEFAULT 'in_stock'
                CHECK (status IN ('in_stock','opened','depleted',
                    'expired_disposed','quarantined')),
            quarantine_reason TEXT NOT NULL DEFAULT '',
            disposal_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (expiry_date > received_date),
            CHECK (opened_date IS NULL
                OR (opened_date >= received_date
                    AND opened_date <= expiry_date)),
            CHECK (status != 'opened' OR opened_date IS NOT NULL),
            CHECK (status != 'depleted'
                OR quantity_remaining = 0),
            CHECK ((status = 'quarantined')
                = (quarantine_reason != '')),
            CHECK ((status = 'expired_disposed')
                = (disposal_reason != ''))
        )
        """,
            "CREATE INDEX idx_chemical_products_status"
            " ON chemical_products(status, hazard_class)",
            "CREATE INDEX idx_chemical_products_zone"
            " ON chemical_products(storage_zone, hazard_class)",
            "CREATE INDEX idx_chemical_batches_product" " ON chemical_batches(product_id, status)",
            "CREATE INDEX idx_chemical_batches_expiry" " ON chemical_batches(status, expiry_date)",
        ),
    ),
    (
        51,
        "pollinator colonies and pollination assignments",
        (
            """
        CREATE TABLE pollinator_colonies (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            species TEXT NOT NULL
                CHECK (species IN ('honey_bee','bumble_bee',
                    'mason_bee','hoverfly','blowfly')),
            supplier TEXT NOT NULL,
            strength TEXT NOT NULL DEFAULT 'moderate'
                CHECK (strength IN ('weak','moderate','strong')),
            status TEXT NOT NULL DEFAULT 'ordered'
                CHECK (status IN ('ordered','installed',
                    'active','removed','dead')),
            installed_date TEXT,
            removed_date TEXT,
            location TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'ordered')
                = (installed_date IS NULL)),
            CHECK ((status IN ('removed','dead'))
                = (removed_date IS NOT NULL)),
            CHECK (removed_date IS NULL
                OR removed_date >= installed_date)
        )
        """,
            """
        CREATE TABLE pollination_assignments (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            colony_id INTEGER NOT NULL
                REFERENCES pollinator_colonies(id),
            accession_id INTEGER NOT NULL
                REFERENCES accessions(id),
            crop_name TEXT NOT NULL,
            cage_code TEXT NOT NULL,
            flowering_start TEXT NOT NULL,
            flowering_end TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','active',
                    'completed','cancelled')),
            visits_observed INTEGER
                CHECK (visits_observed IS NULL
                    OR visits_observed >= 0),
            seed_set_percent REAL
                CHECK (seed_set_percent IS NULL
                    OR (seed_set_percent >= 0
                        AND seed_set_percent <= 100)),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (flowering_end > flowering_start),
            CHECK ((status = 'completed')
                = (visits_observed IS NOT NULL)),
            CHECK ((status = 'completed')
                = (seed_set_percent IS NOT NULL))
        )
        """,
            "CREATE INDEX idx_pollinator_colonies_status"
            " ON pollinator_colonies(status, species)",
            "CREATE INDEX idx_pollinator_colonies_species"
            " ON pollinator_colonies(species, strength, status)",
            "CREATE INDEX idx_pollination_assignments_colony"
            " ON pollination_assignments(colony_id, status,"
            " flowering_start)",
            "CREATE INDEX idx_pollination_assignments_accession"
            " ON pollination_assignments(accession_id, status)",
            "CREATE INDEX idx_pollination_assignments_window"
            " ON pollination_assignments(status, flowering_end)",
            "CREATE INDEX idx_pollination_assignments_crop"
            " ON pollination_assignments(crop_name, status)",
        ),
    ),
    (
        52,
        "vault power sources and energy events",
        (
            """
        CREATE TABLE energy_sources (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            kind TEXT NOT NULL
                CHECK (kind IN ('grid','generator','ups','solar')),
            served_zone TEXT NOT NULL
                CHECK (served_zone IN ('base_vault','active_vault',
                    'drying_room','laboratory','whole_site')),
            location TEXT NOT NULL DEFAULT '',
            rated_capacity_kw REAL NOT NULL
                CHECK (rated_capacity_kw > 0),
            fuel_type TEXT NOT NULL DEFAULT 'none'
                CHECK (fuel_type IN ('diesel','petrol','lpg','none')),
            fuel_capacity_litres REAL NOT NULL DEFAULT 0
                CHECK (fuel_capacity_litres >= 0),
            fuel_level_litres REAL NOT NULL DEFAULT 0
                CHECK (fuel_level_litres >= 0
                    AND fuel_level_litres <= fuel_capacity_litres),
            fuel_low_litres REAL NOT NULL DEFAULT 0
                CHECK (fuel_low_litres >= 0
                    AND fuel_low_litres <= fuel_capacity_litres),
            battery_installed_date TEXT,
            battery_due_date TEXT,
            last_test_date TEXT,
            next_test_due_date TEXT,
            last_test_result TEXT NOT NULL DEFAULT ''
                CHECK (last_test_result IN ('','pass','fail')),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','maintenance','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((kind = 'generator')
                = (fuel_type != 'none'
                    AND fuel_capacity_litres > 0
                    AND next_test_due_date IS NOT NULL)),
            CHECK (kind = 'generator'
                OR (fuel_type = 'none'
                    AND fuel_capacity_litres = 0
                    AND fuel_level_litres = 0
                    AND fuel_low_litres = 0
                    AND last_test_date IS NULL
                    AND next_test_due_date IS NULL
                    AND last_test_result = '')),
            CHECK ((kind = 'ups')
                = (battery_installed_date IS NOT NULL
                    AND battery_due_date IS NOT NULL)),
            CHECK (battery_due_date IS NULL
                OR battery_due_date > battery_installed_date),
            CHECK (last_test_date IS NULL
                OR next_test_due_date > last_test_date),
            CHECK ((last_test_date IS NULL)
                = (last_test_result = '')),
            CHECK ((status = 'active') = (status_reason = ''))
        )
        """,
            """
        CREATE TABLE energy_events (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            source_id INTEGER NOT NULL
                REFERENCES energy_sources(id),
            kind TEXT NOT NULL
                CHECK (kind IN ('fuel_delivery','fuel_use',
                    'generator_test','outage','load_reading',
                    'battery_replacement')),
            status TEXT NOT NULL DEFAULT 'recorded'
                CHECK (status IN ('recorded','open','closed')),
            event_date TEXT NOT NULL,
            event_time TEXT NOT NULL DEFAULT ''
                CHECK (event_time = ''
                    OR event_time GLOB '[0-2][0-9]:[0-5][0-9]'),
            quantity_litres REAL NOT NULL DEFAULT 0
                CHECK (quantity_litres >= 0),
            load_kw REAL NOT NULL DEFAULT 0
                CHECK (load_kw >= 0),
            duration_minutes INTEGER NOT NULL DEFAULT 0
                CHECK (duration_minutes >= 0),
            result TEXT NOT NULL DEFAULT ''
                CHECK (result IN ('','pass','fail')),
            cause TEXT NOT NULL DEFAULT ''
                CHECK (cause IN ('','grid_failure',
                    'equipment_fault','fuel_exhaustion',
                    'maintenance','weather','unknown','other')),
            restored_date TEXT,
            restored_time TEXT NOT NULL DEFAULT ''
                CHECK (restored_time = ''
                    OR restored_time GLOB '[0-2][0-9]:[0-5][0-9]'),
            supplier_reference TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((kind = 'outage')
                = (status IN ('open','closed'))),
            CHECK (kind != 'outage' OR event_time != ''),
            CHECK ((status = 'closed')
                = (cause != '' AND restored_date IS NOT NULL
                    AND restored_time != '')),
            CHECK (restored_date IS NULL
                OR restored_date >= event_date),
            CHECK (kind NOT IN ('fuel_delivery','fuel_use')
                OR quantity_litres > 0),
            CHECK (kind != 'generator_test'
                OR (load_kw > 0 AND duration_minutes > 0
                    AND result != '')),
            CHECK (kind = 'generator_test' OR result = ''),
            CHECK (kind != 'load_reading' OR load_kw >= 0),
            CHECK (kind = 'outage' OR cause = '')
        )
        """,
            "CREATE INDEX idx_energy_sources_status" " ON energy_sources(status, kind)",
            "CREATE INDEX idx_energy_sources_zone" " ON energy_sources(served_zone, kind)",
            "CREATE INDEX idx_energy_sources_test_due"
            " ON energy_sources(status, next_test_due_date)",
            "CREATE INDEX idx_energy_sources_battery_due"
            " ON energy_sources(status, battery_due_date)",
            "CREATE INDEX idx_energy_events_source"
            " ON energy_events(source_id, kind, event_date)",
            "CREATE INDEX idx_energy_events_status" " ON energy_events(status, kind, event_date)",
        ),
    ),
    (
        53,
        "irrigation zones tanks schedules runs readings and leaks",
        (
            """
        CREATE TABLE irrigation_zones (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            site_kind TEXT NOT NULL
                CHECK (site_kind IN ('glasshouse','orchard',
                    'regeneration','nursery','field')),
            location TEXT NOT NULL DEFAULT '',
            area_m2 REAL NOT NULL CHECK (area_m2 > 0),
            target_moisture_min_percent REAL NOT NULL
                CHECK (target_moisture_min_percent >= 0
                    AND target_moisture_min_percent <= 100),
            target_moisture_max_percent REAL NOT NULL
                CHECK (target_moisture_max_percent >= 0
                    AND target_moisture_max_percent <= 100),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','paused','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (target_moisture_min_percent
                < target_moisture_max_percent),
            CHECK ((status IN ('paused','retired')) = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE irrigation_tanks (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            source_kind TEXT NOT NULL DEFAULT 'tank'
                CHECK (source_kind IN ('tank','rainwater',
                    'borehole','mains','reservoir')),
            capacity_litres REAL NOT NULL
                CHECK (capacity_litres > 0),
            level_litres REAL NOT NULL DEFAULT 0
                CHECK (level_litres >= 0),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','maintenance','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (level_litres <= capacity_litres),
            CHECK ((status IN ('maintenance','retired')) = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE watering_schedules (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            zone_id INTEGER NOT NULL
                REFERENCES irrigation_zones(id),
            tank_id INTEGER NOT NULL
                REFERENCES irrigation_tanks(id),
            method TEXT NOT NULL DEFAULT 'drip'
                CHECK (method IN ('drip','sprinkler','mist',
                    'flood','hand')),
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            interval_days INTEGER NOT NULL DEFAULT 1
                CHECK (interval_days BETWEEN 1 AND 90),
            planned_volume_litres REAL NOT NULL
                CHECK (planned_volume_litres > 0),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','active',
                    'completed','cancelled')),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (end_date >= start_date),
            CHECK ((status = 'cancelled') = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE watering_runs (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            schedule_id INTEGER REFERENCES watering_schedules(id),
            zone_id INTEGER NOT NULL
                REFERENCES irrigation_zones(id),
            tank_id INTEGER NOT NULL
                REFERENCES irrigation_tanks(id),
            run_date TEXT NOT NULL,
            planned_volume_litres REAL NOT NULL
                CHECK (planned_volume_litres > 0),
            actual_volume_litres REAL
                CHECK (actual_volume_litres IS NULL
                    OR actual_volume_litres > 0),
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','running',
                    'completed','failed','cancelled')),
            started_date TEXT,
            completed_date TEXT,
            operator TEXT NOT NULL DEFAULT '',
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK ((status = 'completed')
                = (actual_volume_litres IS NOT NULL)),
            CHECK ((status = 'completed')
                = (completed_date IS NOT NULL)),
            CHECK (status NOT IN ('running','completed','failed')
                OR started_date IS NOT NULL),
            CHECK (completed_date IS NULL OR started_date IS NULL
                OR completed_date >= started_date),
            CHECK ((status IN ('failed','cancelled'))
                = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE irrigation_moisture_readings (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            zone_id INTEGER NOT NULL
                REFERENCES irrigation_zones(id),
            reading_date TEXT NOT NULL,
            moisture_percent REAL NOT NULL
                CHECK (moisture_percent >= 0
                    AND moisture_percent <= 100),
            depth_cm REAL NOT NULL DEFAULT 15
                CHECK (depth_cm > 0 AND depth_cm <= 300),
            method TEXT NOT NULL DEFAULT 'probe'
                CHECK (method IN ('probe','sensor','gravimetric')),
            target_min_percent REAL NOT NULL
                CHECK (target_min_percent >= 0
                    AND target_min_percent <= 100),
            target_max_percent REAL NOT NULL
                CHECK (target_max_percent >= 0
                    AND target_max_percent <= 100),
            reader TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (target_min_percent < target_max_percent)
        )
        """,
            """
        CREATE TABLE leak_incidents (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            zone_id INTEGER REFERENCES irrigation_zones(id),
            tank_id INTEGER REFERENCES irrigation_tanks(id),
            location TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'medium'
                CHECK (severity IN ('low','medium','high',
                    'critical')),
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','investigating',
                    'repaired','closed')),
            reported_date TEXT NOT NULL,
            closed_date TEXT,
            estimated_loss_litres REAL
                CHECK (estimated_loss_litres IS NULL
                    OR estimated_loss_litres >= 0),
            repair_note TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            CHECK (zone_id IS NOT NULL OR tank_id IS NOT NULL),
            CHECK ((status = 'closed')
                = (closed_date IS NOT NULL)),
            CHECK (status != 'closed' OR repair_note != ''),
            CHECK (status != 'repaired' OR repair_note != ''),
            CHECK (closed_date IS NULL
                OR closed_date >= reported_date)
        )
        """,
            "CREATE INDEX idx_irrigation_zones_status" " ON irrigation_zones(status, site_kind)",
            "CREATE INDEX idx_irrigation_tanks_status" " ON irrigation_tanks(status, source_kind)",
            "CREATE INDEX idx_watering_schedules_zone"
            " ON watering_schedules(zone_id, status,"
            " start_date, end_date)",
            "CREATE INDEX idx_watering_schedules_tank" " ON watering_schedules(tank_id, status)",
            "CREATE INDEX idx_watering_schedules_window" " ON watering_schedules(status, end_date)",
            "CREATE INDEX idx_watering_runs_zone" " ON watering_runs(zone_id, status, run_date)",
            "CREATE INDEX idx_watering_runs_tank" " ON watering_runs(tank_id, status, run_date)",
            "CREATE INDEX idx_watering_runs_schedule" " ON watering_runs(schedule_id, status)",
            "CREATE INDEX idx_irrigation_moisture_readings_zone"
            " ON irrigation_moisture_readings(zone_id, reading_date, id)",
            "CREATE INDEX idx_leak_incidents_queue"
            " ON leak_incidents(status, severity, reported_date)",
            "CREATE INDEX idx_leak_incidents_zone" " ON leak_incidents(zone_id, status)",
            "CREATE INDEX idx_leak_incidents_tank" " ON leak_incidents(tank_id, status)",
        ),
    ),
    (
        54,
        "fleet vehicles drivers trips fuel maintenance and inspections",
        (
            """
        CREATE TABLE fleet_vehicles (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            kind TEXT NOT NULL
                CHECK (kind IN ('motorcycle','pickup','van',
                    'truck','minibus','bus')),
            registration_plate TEXT NOT NULL,
            fuel_type TEXT NOT NULL DEFAULT 'diesel'
                CHECK (fuel_type IN ('diesel','petrol',
                    'hybrid','lpg')),
            manufacture_year INTEGER NOT NULL
                CHECK (manufacture_year BETWEEN 1980 AND 2100),
            passenger_seats INTEGER NOT NULL
                CHECK (passenger_seats BETWEEN 0 AND 100),
            payload_kg REAL NOT NULL CHECK (payload_kg >= 0),
            odometer_km INTEGER NOT NULL DEFAULT 0
                CHECK (odometer_km >= 0),
            expected_litres_per_100km REAL NOT NULL
                CHECK (expected_litres_per_100km > 0),
            service_interval_km INTEGER NOT NULL DEFAULT 10000
                CHECK (service_interval_km BETWEEN 1000 AND 100000),
            service_interval_days INTEGER NOT NULL DEFAULT 180
                CHECK (service_interval_days BETWEEN 30 AND 1095),
            last_service_odometer_km INTEGER NOT NULL DEFAULT 0
                CHECK (last_service_odometer_km >= 0),
            last_service_date TEXT,
            next_service_due_date TEXT,
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','maintenance','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (last_service_odometer_km <= odometer_km),
            CHECK (next_service_due_date IS NULL
                OR last_service_date IS NULL
                OR next_service_due_date >= last_service_date),
            CHECK ((status IN ('maintenance','retired'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE fleet_drivers (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            licence_number TEXT NOT NULL,
            licence_category TEXT NOT NULL
                CHECK (licence_category IN ('a','b','c1','c',
                    'd1','d')),
            licence_expiry_date TEXT NOT NULL,
            medical_expiry_date TEXT,
            phone TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active','suspended','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('suspended','retired'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE fleet_trips (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            vehicle_id INTEGER NOT NULL
                REFERENCES fleet_vehicles(id),
            driver_id INTEGER NOT NULL
                REFERENCES fleet_drivers(id),
            mission_id INTEGER REFERENCES missions(id),
            purpose_kind TEXT NOT NULL DEFAULT 'collecting'
                CHECK (purpose_kind IN ('collecting','field_work',
                    'delivery','maintenance_run','training','other')),
            purpose TEXT NOT NULL,
            destination TEXT NOT NULL DEFAULT '',
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            passengers INTEGER NOT NULL DEFAULT 0
                CHECK (passengers BETWEEN 0 AND 100),
            load_kg REAL NOT NULL DEFAULT 0
                CHECK (load_kg >= 0),
            driving_hours_per_day REAL NOT NULL DEFAULT 0
                CHECK (driving_hours_per_day >= 0
                    AND driving_hours_per_day <= 24),
            status TEXT NOT NULL DEFAULT 'booked'
                CHECK (status IN ('booked','approved',
                    'in_progress','completed','cancelled')),
            approved_by TEXT NOT NULL DEFAULT '',
            start_odometer_km INTEGER
                CHECK (start_odometer_km IS NULL
                    OR start_odometer_km >= 0),
            end_odometer_km INTEGER
                CHECK (end_odometer_km IS NULL
                    OR end_odometer_km >= 0),
            actual_driving_hours REAL
                CHECK (actual_driving_hours IS NULL
                    OR actual_driving_hours >= 0),
            started_date TEXT,
            completed_date TEXT,
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (end_date >= start_date),
            CHECK ((status IN ('in_progress','completed'))
                = (start_odometer_km IS NOT NULL)),
            CHECK ((status IN ('in_progress','completed'))
                = (started_date IS NOT NULL)),
            CHECK ((status = 'completed')
                = (end_odometer_km IS NOT NULL)),
            CHECK ((status = 'completed')
                = (completed_date IS NOT NULL)),
            CHECK ((status = 'completed')
                = (actual_driving_hours IS NOT NULL)),
            CHECK (end_odometer_km IS NULL
                OR start_odometer_km IS NULL
                OR end_odometer_km >= start_odometer_km),
            CHECK (completed_date IS NULL OR started_date IS NULL
                OR completed_date >= started_date),
            CHECK ((status = 'cancelled') = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE fleet_fuel_logs (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            vehicle_id INTEGER NOT NULL
                REFERENCES fleet_vehicles(id),
            trip_id INTEGER REFERENCES fleet_trips(id),
            driver_id INTEGER REFERENCES fleet_drivers(id),
            fuel_date TEXT NOT NULL,
            odometer_km INTEGER NOT NULL CHECK (odometer_km >= 0),
            litres REAL NOT NULL CHECK (litres > 0),
            total_cost_cents INTEGER NOT NULL DEFAULT 0
                CHECK (total_cost_cents >= 0),
            full_tank INTEGER NOT NULL DEFAULT 1
                CHECK (full_tank IN (0, 1)),
            station TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
        )
        """,
            """
        CREATE TABLE fleet_maintenance_jobs (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            vehicle_id INTEGER NOT NULL
                REFERENCES fleet_vehicles(id),
            kind TEXT NOT NULL DEFAULT 'repair'
                CHECK (kind IN ('service','repair','tyre','brake',
                    'engine','electrical','body','other')),
            priority TEXT NOT NULL DEFAULT 'normal'
                CHECK (priority IN ('low','normal','high',
                    'critical')),
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
                CHECK (status IN ('open','in_progress',
                    'completed','cancelled')),
            reported_date TEXT NOT NULL,
            due_date TEXT,
            odometer_km INTEGER NOT NULL DEFAULT 0
                CHECK (odometer_km >= 0),
            workshop TEXT NOT NULL DEFAULT '',
            completed_date TEXT,
            completed_odometer_km INTEGER
                CHECK (completed_odometer_km IS NULL
                    OR completed_odometer_km >= 0),
            cost_cents INTEGER
                CHECK (cost_cents IS NULL OR cost_cents >= 0),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (due_date IS NULL OR due_date >= reported_date),
            CHECK ((status = 'completed')
                = (completed_date IS NOT NULL)),
            CHECK ((status = 'completed')
                = (completed_odometer_km IS NOT NULL)),
            CHECK (completed_date IS NULL
                OR completed_date >= reported_date),
            CHECK ((status = 'cancelled') = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE fleet_inspections (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            vehicle_id INTEGER NOT NULL
                REFERENCES fleet_vehicles(id),
            kind TEXT NOT NULL DEFAULT 'roadworthiness'
                CHECK (kind IN ('roadworthiness','safety',
                    'emissions')),
            inspection_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            result TEXT NOT NULL
                CHECK (result IN ('pass','fail')),
            inspector TEXT NOT NULL,
            odometer_km INTEGER NOT NULL DEFAULT 0
                CHECK (odometer_km >= 0),
            defects TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (expiry_date > inspection_date),
            CHECK (result != 'fail' OR defects != '')
        )
        """,
            "CREATE INDEX idx_fleet_vehicles_status" " ON fleet_vehicles(status, kind)",
            "CREATE INDEX idx_fleet_drivers_status"
            " ON fleet_drivers(status, licence_expiry_date)",
            "CREATE INDEX idx_fleet_trips_vehicle"
            " ON fleet_trips(vehicle_id, status, start_date, end_date)",
            "CREATE INDEX idx_fleet_trips_driver"
            " ON fleet_trips(driver_id, status, start_date, end_date)",
            "CREATE INDEX idx_fleet_trips_window" " ON fleet_trips(status, start_date, end_date)",
            "CREATE INDEX idx_fleet_trips_mission" " ON fleet_trips(mission_id, status)",
            "CREATE INDEX idx_fleet_fuel_logs_vehicle"
            " ON fleet_fuel_logs(vehicle_id, fuel_date, odometer_km)",
            "CREATE INDEX idx_fleet_fuel_logs_trip" " ON fleet_fuel_logs(trip_id)",
            "CREATE INDEX idx_fleet_jobs_vehicle"
            " ON fleet_maintenance_jobs(vehicle_id, status, priority)",
            "CREATE INDEX idx_fleet_jobs_queue"
            " ON fleet_maintenance_jobs(status, priority, due_date)",
            "CREATE INDEX idx_fleet_inspections_vehicle"
            " ON fleet_inspections(vehicle_id, kind, inspection_date)",
        ),
    ),
    (
        55,
        "substrate recipes ingredient lots batches treatments quality allocations",
        (
            """
        CREATE TABLE substrate_recipes (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            crop_group TEXT NOT NULL DEFAULT 'general'
                CHECK (crop_group IN ('general','seedlings',
                    'acid_loving','salt_tolerant','orchids')),
            shelf_life_days INTEGER NOT NULL DEFAULT 90
                CHECK (shelf_life_days BETWEEN 1 AND 1095),
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','active','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status = 'retired') = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE substrate_recipe_components (
            id INTEGER PRIMARY KEY,
            recipe_id INTEGER NOT NULL
                REFERENCES substrate_recipes(id),
            ingredient_kind TEXT NOT NULL
                CHECK (ingredient_kind IN ('peat','coir','bark',
                    'perlite','vermiculite','sand','loam','compost',
                    'grit')),
            proportion_percent REAL NOT NULL
                CHECK (proportion_percent > 0
                    AND proportion_percent <= 100),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            UNIQUE (recipe_id, ingredient_kind)
        )
        """,
            """
        CREATE TABLE substrate_ingredient_lots (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            ingredient_kind TEXT NOT NULL
                CHECK (ingredient_kind IN ('peat','coir','bark',
                    'perlite','vermiculite','sand','loam','compost',
                    'grit')),
            supplier TEXT NOT NULL DEFAULT '',
            initial_volume_litres REAL NOT NULL
                CHECK (initial_volume_litres > 0),
            remaining_volume_litres REAL NOT NULL
                CHECK (remaining_volume_litres >= 0),
            received_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            storage_kind TEXT NOT NULL DEFAULT 'dry_store'
                CHECK (storage_kind IN ('dry_store','glasshouse',
                    'cold_store','outdoor','covered_bay')),
            storage_location TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'available'
                CHECK (status IN ('available','quarantined',
                    'depleted','expired','retired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (expiry_date >= received_date),
            CHECK (remaining_volume_litres <= initial_volume_litres),
            CHECK ((status IN ('quarantined','expired','retired'))
                = (status_reason != '')),
            CHECK (status != 'depleted'
                OR remaining_volume_litres = 0)
        )
        """,
            """
        CREATE TABLE substrate_batches (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            recipe_id INTEGER NOT NULL
                REFERENCES substrate_recipes(id),
            volume_litres REAL NOT NULL CHECK (volume_litres > 0),
            mixed_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            storage_kind TEXT NOT NULL DEFAULT 'dry_store'
                CHECK (storage_kind IN ('dry_store','glasshouse',
                    'cold_store','outdoor','covered_bay')),
            storage_location TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'mixed'
                CHECK (status IN ('mixed','treated','ready',
                    'quarantined','expired','disposed')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (expiry_date >= mixed_date),
            CHECK ((status IN ('quarantined','expired','disposed'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE substrate_batch_ingredients (
            id INTEGER PRIMARY KEY,
            batch_id INTEGER NOT NULL
                REFERENCES substrate_batches(id),
            ingredient_lot_id INTEGER NOT NULL
                REFERENCES substrate_ingredient_lots(id),
            ingredient_kind TEXT NOT NULL
                CHECK (ingredient_kind IN ('peat','coir','bark',
                    'perlite','vermiculite','sand','loam','compost',
                    'grit')),
            volume_litres REAL NOT NULL CHECK (volume_litres > 0),
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            UNIQUE (batch_id, ingredient_lot_id)
        )
        """,
            """
        CREATE TABLE substrate_treatment_runs (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            batch_id INTEGER NOT NULL
                REFERENCES substrate_batches(id),
            method TEXT NOT NULL DEFAULT 'pasteurisation'
                CHECK (method IN ('steam_sterilisation',
                    'pasteurisation','solarisation','hot_water')),
            planned_date TEXT NOT NULL,
            completed_date TEXT,
            temperature_c REAL
                CHECK (temperature_c IS NULL
                    OR (temperature_c >= 0 AND temperature_c <= 200)),
            duration_minutes INTEGER
                CHECK (duration_minutes IS NULL
                    OR duration_minutes BETWEEN 1 AND 10080),
            operator TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'planned'
                CHECK (status IN ('planned','completed',
                    'failed','cancelled')),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('completed','failed'))
                = (completed_date IS NOT NULL)),
            CHECK (status != 'completed'
                OR (temperature_c IS NOT NULL
                    AND duration_minutes IS NOT NULL)),
            CHECK ((status IN ('failed','cancelled'))
                = (closed_reason != ''))
        )
        """,
            """
        CREATE TABLE substrate_quality_tests (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            batch_id INTEGER NOT NULL
                REFERENCES substrate_batches(id),
            crop_group TEXT NOT NULL
                CHECK (crop_group IN ('general','seedlings',
                    'acid_loving','salt_tolerant','orchids')),
            test_date TEXT NOT NULL,
            ph REAL NOT NULL CHECK (ph >= 0 AND ph <= 14),
            ec_ms_cm REAL NOT NULL
                CHECK (ec_ms_cm >= 0 AND ec_ms_cm <= 20),
            ph_min REAL NOT NULL CHECK (ph_min >= 0 AND ph_min <= 14),
            ph_max REAL NOT NULL CHECK (ph_max >= 0 AND ph_max <= 14),
            ec_min REAL NOT NULL
                CHECK (ec_min >= 0 AND ec_min <= 20),
            ec_max REAL NOT NULL
                CHECK (ec_max >= 0 AND ec_max <= 20),
            tester TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (ph_min < ph_max),
            CHECK (ec_min < ec_max)
        )
        """,
            """
        CREATE TABLE substrate_allocations (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            batch_id INTEGER NOT NULL
                REFERENCES substrate_batches(id),
            destination_kind TEXT NOT NULL DEFAULT 'bench'
                CHECK (destination_kind IN ('bench','trial',
                    'regeneration','glasshouse','nursery')),
            destination_code TEXT NOT NULL,
            volume_litres REAL NOT NULL CHECK (volume_litres > 0),
            allocated_date TEXT NOT NULL,
            closed_date TEXT,
            status TEXT NOT NULL DEFAULT 'allocated'
                CHECK (status IN ('allocated','used',
                    'returned','cancelled')),
            closed_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status != 'allocated')
                = (closed_date IS NOT NULL)),
            CHECK (closed_date IS NULL
                OR closed_date >= allocated_date),
            CHECK ((status IN ('returned','cancelled'))
                = (closed_reason != ''))
        )
        """,
            "CREATE INDEX idx_substrate_recipes_status" " ON substrate_recipes(status, crop_group)",
            "CREATE INDEX idx_substrate_components_recipe"
            " ON substrate_recipe_components(recipe_id, ingredient_kind)",
            "CREATE INDEX idx_substrate_lots_stock"
            " ON substrate_ingredient_lots(ingredient_kind, status,"
            " expiry_date)",
            "CREATE INDEX idx_substrate_batches_status"
            " ON substrate_batches(status, expiry_date)",
            "CREATE INDEX idx_substrate_batches_recipe"
            " ON substrate_batches(recipe_id, status, mixed_date)",
            "CREATE INDEX idx_substrate_batch_ingredients_batch"
            " ON substrate_batch_ingredients(batch_id, ingredient_kind)",
            "CREATE INDEX idx_substrate_batch_ingredients_lot"
            " ON substrate_batch_ingredients(ingredient_lot_id)",
            "CREATE INDEX idx_substrate_treatments_batch"
            " ON substrate_treatment_runs(batch_id, status, planned_date)",
            "CREATE INDEX idx_substrate_quality_batch"
            " ON substrate_quality_tests(batch_id, test_date, id)",
            "CREATE INDEX idx_substrate_allocations_batch"
            " ON substrate_allocations(batch_id, status, allocated_date)",
            "CREATE INDEX idx_substrate_allocations_destination"
            " ON substrate_allocations(destination_kind, destination_code,"
            " status)",
        ),
    ),
    (
        56,
        "soil fields samples lab batches nutrient panels amendment plans resampling",
        (
            """
            CREATE TABLE soil_fields (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                crop_group TEXT NOT NULL DEFAULT 'general'
                    CHECK (crop_group IN ('cereals','pulses','oilseeds',
                        'vegetables','root_tubers','forage','fibre',
                        'general')),
                area_hectares REAL NOT NULL
                    CHECK (area_hectares > 0 AND area_hectares <= 100000),
                texture TEXT NOT NULL DEFAULT 'loam'
                    CHECK (texture IN ('sand','loamy_sand','sandy_loam',
                        'loam','silt_loam','clay_loam','clay','peat')),
                irrigation_kind TEXT NOT NULL DEFAULT 'rainfed'
                    CHECK (irrigation_kind IN ('rainfed','flood','drip',
                        'sprinkler','furrow','none')),
                location TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active','resting','retired')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'retired') = (status_reason != ''))
            )
            """,
            """
            CREATE TABLE soil_samples (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                field_id INTEGER NOT NULL REFERENCES soil_fields(id),
                sample_kind TEXT NOT NULL DEFAULT 'routine'
                    CHECK (sample_kind IN ('baseline','routine',
                        'diagnostic','resample','verification')),
                sampled_date TEXT NOT NULL,
                received_date TEXT,
                sampler TEXT NOT NULL,
                depth_top_cm INTEGER NOT NULL DEFAULT 0
                    CHECK (depth_top_cm BETWEEN 0 AND 200),
                depth_bottom_cm INTEGER NOT NULL DEFAULT 20
                    CHECK (depth_bottom_cm BETWEEN 1 AND 300),
                core_count INTEGER NOT NULL DEFAULT 15
                    CHECK (core_count BETWEEN 1 AND 500),
                moisture_condition TEXT NOT NULL DEFAULT 'moist'
                    CHECK (moisture_condition IN ('dry','moist',
                        'field_capacity','saturated','frozen')),
                status TEXT NOT NULL DEFAULT 'collected'
                    CHECK (status IN ('collected','received',
                        'in_analysis','reported','rejected','archived')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (depth_bottom_cm > depth_top_cm),
                CHECK (received_date IS NULL
                    OR received_date >= sampled_date),
                CHECK ((status = 'rejected') = (status_reason != ''))
            )
            """,
            """
            CREATE TABLE soil_lab_batches (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                suite TEXT NOT NULL DEFAULT 'standard'
                    CHECK (suite IN ('basic','standard','comprehensive',
                        'salinity')),
                lab_name TEXT NOT NULL DEFAULT '',
                planned_date TEXT NOT NULL,
                started_date TEXT,
                completed_date TEXT,
                analyst TEXT NOT NULL DEFAULT '',
                capacity_samples INTEGER NOT NULL DEFAULT 40
                    CHECK (capacity_samples BETWEEN 1 AND 1000),
                fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (fee_cents >= 0),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','running','completed',
                        'failed','cancelled')),
                closed_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (started_date IS NULL
                    OR started_date >= planned_date),
                CHECK (completed_date IS NULL
                    OR completed_date >= planned_date),
                CHECK (status != 'completed'
                    OR (started_date IS NOT NULL
                        AND completed_date IS NOT NULL)),
                CHECK ((status IN ('failed','cancelled'))
                    = (closed_reason != ''))
            )
            """,
            """
            CREATE TABLE soil_batch_samples (
                id INTEGER PRIMARY KEY,
                batch_id INTEGER NOT NULL
                    REFERENCES soil_lab_batches(id),
                sample_id INTEGER NOT NULL REFERENCES soil_samples(id),
                position INTEGER NOT NULL CHECK (position >= 1),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (batch_id, sample_id),
                UNIQUE (batch_id, position)
            )
            """,
            """
            CREATE TABLE soil_nutrient_panels (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                sample_id INTEGER NOT NULL REFERENCES soil_samples(id),
                batch_id INTEGER NOT NULL
                    REFERENCES soil_lab_batches(id),
                crop_group TEXT NOT NULL
                    CHECK (crop_group IN ('cereals','pulses','oilseeds',
                        'vegetables','root_tubers','forage','fibre',
                        'general')),
                analysis_date TEXT NOT NULL,
                analyst TEXT NOT NULL,
                ph REAL NOT NULL CHECK (ph >= 0 AND ph <= 14),
                ec_ds_m REAL NOT NULL
                    CHECK (ec_ds_m >= 0 AND ec_ds_m <= 50),
                organic_matter_percent REAL NOT NULL
                    CHECK (organic_matter_percent >= 0
                        AND organic_matter_percent <= 100),
                nitrogen_mg_kg REAL NOT NULL
                    CHECK (nitrogen_mg_kg >= 0
                        AND nitrogen_mg_kg <= 10000),
                phosphorus_mg_kg REAL NOT NULL
                    CHECK (phosphorus_mg_kg >= 0
                        AND phosphorus_mg_kg <= 10000),
                potassium_mg_kg REAL NOT NULL
                    CHECK (potassium_mg_kg >= 0
                        AND potassium_mg_kg <= 100000),
                calcium_mg_kg REAL
                    CHECK (calcium_mg_kg IS NULL OR calcium_mg_kg >= 0),
                magnesium_mg_kg REAL
                    CHECK (magnesium_mg_kg IS NULL
                        OR magnesium_mg_kg >= 0),
                sulphur_mg_kg REAL
                    CHECK (sulphur_mg_kg IS NULL OR sulphur_mg_kg >= 0),
                zinc_mg_kg REAL
                    CHECK (zinc_mg_kg IS NULL OR zinc_mg_kg >= 0),
                boron_mg_kg REAL
                    CHECK (boron_mg_kg IS NULL OR boron_mg_kg >= 0),
                iron_mg_kg REAL
                    CHECK (iron_mg_kg IS NULL OR iron_mg_kg >= 0),
                manganese_mg_kg REAL
                    CHECK (manganese_mg_kg IS NULL
                        OR manganese_mg_kg >= 0),
                copper_mg_kg REAL
                    CHECK (copper_mg_kg IS NULL OR copper_mg_kg >= 0),
                ph_min REAL NOT NULL, ph_max REAL NOT NULL,
                ec_min REAL NOT NULL, ec_max REAL NOT NULL,
                organic_matter_min REAL NOT NULL,
                organic_matter_max REAL NOT NULL,
                nitrogen_min REAL NOT NULL, nitrogen_max REAL NOT NULL,
                phosphorus_min REAL NOT NULL,
                phosphorus_max REAL NOT NULL,
                potassium_min REAL NOT NULL,
                potassium_max REAL NOT NULL,
                verified_by TEXT NOT NULL DEFAULT '',
                verified_date TEXT,
                status TEXT NOT NULL DEFAULT 'recorded'
                    CHECK (status IN ('recorded','verified',
                        'superseded')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (ph_min < ph_max AND ec_min < ec_max),
                CHECK (organic_matter_min < organic_matter_max),
                CHECK (nitrogen_min < nitrogen_max),
                CHECK (phosphorus_min < phosphorus_max),
                CHECK (potassium_min < potassium_max),
                CHECK (verified_by = '' OR verified_by != analyst),
                CHECK ((status = 'verified')
                    = (verified_by != '' AND verified_date IS NOT NULL)
                    OR status = 'superseded'),
                CHECK ((status = 'superseded')
                    = (status_reason != ''))
            )
            """,
            """
            CREATE TABLE soil_amendment_plans (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                field_id INTEGER NOT NULL REFERENCES soil_fields(id),
                panel_id INTEGER NOT NULL
                    REFERENCES soil_nutrient_panels(id),
                crop_group TEXT NOT NULL
                    CHECK (crop_group IN ('cereals','pulses','oilseeds',
                        'vegetables','root_tubers','forage','fibre',
                        'general')),
                planned_date TEXT NOT NULL,
                target_date TEXT NOT NULL,
                applied_date TEXT,
                verified_date TEXT,
                verification_panel_id INTEGER
                    REFERENCES soil_nutrient_panels(id),
                estimated_cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (estimated_cost_cents >= 0),
                actual_cost_cents INTEGER
                    CHECK (actual_cost_cents IS NULL
                        OR actual_cost_cents >= 0),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','approved','applied',
                        'verified','cancelled')),
                closed_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (target_date >= planned_date),
                CHECK (applied_date IS NULL
                    OR applied_date >= planned_date),
                CHECK (verified_date IS NULL
                    OR (applied_date IS NOT NULL
                        AND verified_date >= applied_date)),
                CHECK ((status IN ('applied','verified'))
                    = (applied_date IS NOT NULL)),
                CHECK ((status = 'verified')
                    = (verified_date IS NOT NULL
                        AND verification_panel_id IS NOT NULL)),
                CHECK ((status = 'cancelled') = (closed_reason != ''))
            )
            """,
            """
            CREATE TABLE soil_amendment_lines (
                id INTEGER PRIMARY KEY,
                plan_id INTEGER NOT NULL
                    REFERENCES soil_amendment_plans(id),
                amendment_kind TEXT NOT NULL
                    CHECK (amendment_kind IN ('lime','dolomitic_lime',
                        'gypsum','elemental_sulphur','compost','manure',
                        'cover_crop','nitrogen_fertiliser',
                        'phosphate_fertiliser','potash_fertiliser',
                        'zinc_sulphate','borax','epsom_salt',
                        'leaching_irrigation','drainage_work')),
                target_analyte TEXT NOT NULL
                    CHECK (target_analyte IN ('ph','ec_ds_m',
                        'organic_matter_percent','nitrogen_mg_kg',
                        'phosphorus_mg_kg','potassium_mg_kg',
                        'calcium_mg_kg','magnesium_mg_kg',
                        'sulphur_mg_kg','zinc_mg_kg','boron_mg_kg',
                        'iron_mg_kg','manganese_mg_kg','copper_mg_kg',
                        'structure')),
                rate_kg_per_hectare REAL NOT NULL DEFAULT 0
                    CHECK (rate_kg_per_hectare >= 0
                        AND rate_kg_per_hectare <= 100000),
                application_method TEXT NOT NULL DEFAULT 'broadcast'
                    CHECK (application_method IN ('broadcast',
                        'incorporated','banded','foliar','fertigation',
                        'surface')),
                timing TEXT NOT NULL DEFAULT '',
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                UNIQUE (plan_id, amendment_kind, target_analyte)
            )
            """,
            """
            CREATE TABLE soil_resampling_schedules (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                field_id INTEGER NOT NULL REFERENCES soil_fields(id),
                basis_panel_id INTEGER
                    REFERENCES soil_nutrient_panels(id),
                sample_kind TEXT NOT NULL DEFAULT 'resample'
                    CHECK (sample_kind IN ('baseline','routine',
                        'diagnostic','resample','verification')),
                due_date TEXT NOT NULL,
                interval_days INTEGER NOT NULL DEFAULT 365
                    CHECK (interval_days BETWEEN 1 AND 3650),
                depth_top_cm INTEGER NOT NULL DEFAULT 0
                    CHECK (depth_top_cm BETWEEN 0 AND 200),
                depth_bottom_cm INTEGER NOT NULL DEFAULT 20
                    CHECK (depth_bottom_cm BETWEEN 1 AND 300),
                completed_sample_id INTEGER
                    REFERENCES soil_samples(id),
                completed_date TEXT,
                status TEXT NOT NULL DEFAULT 'scheduled'
                    CHECK (status IN ('scheduled','completed','missed',
                        'cancelled')),
                closed_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (depth_bottom_cm > depth_top_cm),
                CHECK ((status = 'completed')
                    = (completed_sample_id IS NOT NULL
                        AND completed_date IS NOT NULL)),
                CHECK ((status IN ('missed','cancelled'))
                    = (closed_reason != ''))
            )
            """,
            "CREATE INDEX idx_soil_fields_status" " ON soil_fields(status, crop_group)",
            "CREATE INDEX idx_soil_samples_field"
            " ON soil_samples(field_id, status, sampled_date)",
            "CREATE INDEX idx_soil_samples_status" " ON soil_samples(status, sampled_date)",
            "CREATE INDEX idx_soil_batches_status" " ON soil_lab_batches(status, planned_date)",
            "CREATE INDEX idx_soil_batch_samples_batch"
            " ON soil_batch_samples(batch_id, position)",
            "CREATE INDEX idx_soil_batch_samples_sample" " ON soil_batch_samples(sample_id)",
            "CREATE INDEX idx_soil_panels_sample"
            " ON soil_nutrient_panels(sample_id, analysis_date, id)",
            "CREATE INDEX idx_soil_panels_batch" " ON soil_nutrient_panels(batch_id, status)",
            "CREATE INDEX idx_soil_panels_status" " ON soil_nutrient_panels(status, analysis_date)",
            "CREATE INDEX idx_soil_plans_field"
            " ON soil_amendment_plans(field_id, status, target_date)",
            "CREATE INDEX idx_soil_plans_panel" " ON soil_amendment_plans(panel_id)",
            "CREATE INDEX idx_soil_lines_plan" " ON soil_amendment_lines(plan_id, amendment_kind)",
            "CREATE INDEX idx_soil_schedules_field"
            " ON soil_resampling_schedules(field_id, status, due_date)",
            "CREATE INDEX idx_soil_schedules_due" " ON soil_resampling_schedules(status, due_date)",
        ),
    ),
    (
        57,
        "seed certification schemes applications inspections lab tests decisions labels appeals",
        (
            """
        CREATE TABLE cert_schemes (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            authority TEXT NOT NULL,
            crop_group TEXT NOT NULL DEFAULT 'general'
                CHECK (crop_group IN ('cereals','pulses','oilseeds',
                    'vegetables','root_tubers','forage','fibre',
                    'general')),
            application_fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (application_fee_cents >= 0),
            inspection_fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (inspection_fee_cents >= 0),
            lab_fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (lab_fee_cents >= 0),
            label_fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (label_fee_cents >= 0),
            created_at TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            status_reason TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','active','suspended',
                    'retired')),
            CHECK ((status IN ('suspended','retired'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE cert_class_standards (
            id INTEGER PRIMARY KEY,
            scheme_id INTEGER NOT NULL REFERENCES cert_schemes(id),
            seed_class TEXT NOT NULL
                CHECK (seed_class IN ('pre_basic','basic','certified')),
            label_colour TEXT NOT NULL,
            min_isolation_m REAL NOT NULL CHECK (min_isolation_m >= 0),
            max_off_types_per_10000 REAL NOT NULL
                CHECK (max_off_types_per_10000 >= 0),
            max_weeds_per_m2 REAL NOT NULL CHECK (max_weeds_per_m2 >= 0),
            max_disease_percent REAL NOT NULL
                CHECK (max_disease_percent BETWEEN 0 AND 100),
            max_weed_seeds_per_kg INTEGER NOT NULL
                CHECK (max_weed_seeds_per_kg >= 0),
            max_other_seed_percent REAL NOT NULL
                CHECK (max_other_seed_percent BETWEEN 0 AND 100),
            max_moisture_percent REAL NOT NULL
                CHECK (max_moisture_percent BETWEEN 0 AND 100),
            min_germination_percent REAL NOT NULL
                CHECK (min_germination_percent BETWEEN 0 AND 100),
            min_purity_percent REAL NOT NULL
                CHECK (min_purity_percent BETWEEN 0 AND 100),
            created_at TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            UNIQUE (scheme_id, seed_class)
        )
        """,
            """
        CREATE TABLE cert_applications (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            scheme_id INTEGER NOT NULL REFERENCES cert_schemes(id),
            seed_lot_id INTEGER REFERENCES seed_lots(id),
            crop_name TEXT NOT NULL,
            variety_name TEXT NOT NULL,
            crop_group TEXT NOT NULL DEFAULT 'general'
                CHECK (crop_group IN ('cereals','pulses','oilseeds',
                    'vegetables','root_tubers','forage','fibre',
                    'general')),
            requested_class TEXT NOT NULL DEFAULT 'certified'
                CHECK (requested_class IN ('pre_basic','basic',
                    'certified')),
            parent_class TEXT NOT NULL DEFAULT 'basic'
                CHECK (parent_class IN ('pre_basic','basic',
                    'certified')),
            applicant TEXT NOT NULL,
            field_location TEXT NOT NULL DEFAULT '',
            area_hectares REAL NOT NULL DEFAULT 0
                CHECK (area_hectares >= 0 AND area_hectares <= 100000),
            declared_quantity_kg REAL NOT NULL DEFAULT 0
                CHECK (declared_quantity_kg >= 0),
            sowing_date TEXT,
            submitted_date TEXT,
            decision_due_date TEXT,
            fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (fee_cents >= 0),
            status TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft','submitted','in_progress',
                    'decided','withdrawn','expired')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('withdrawn','expired'))
                = (status_reason != '')),
            CHECK ((status = 'draft') = (submitted_date IS NULL)
                OR status = 'withdrawn'),
            CHECK (decision_due_date IS NULL
                OR submitted_date IS NULL
                OR decision_due_date >= submitted_date)
        )
        """,
            """
        CREATE TABLE cert_field_inspections (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            application_id INTEGER NOT NULL
                REFERENCES cert_applications(id),
            inspection_kind TEXT NOT NULL DEFAULT 'flowering'
                CHECK (inspection_kind IN ('pre_flowering',
                    'flowering','pre_harvest')),
            inspector TEXT NOT NULL,
            inspection_date TEXT NOT NULL,
            isolation_distance_m REAL NOT NULL
                CHECK (isolation_distance_m >= 0),
            plants_examined INTEGER NOT NULL
                CHECK (plants_examined BETWEEN 1 AND 10000000),
            off_type_count INTEGER NOT NULL
                CHECK (off_type_count >= 0),
            weeds_per_m2 REAL NOT NULL CHECK (weeds_per_m2 >= 0),
            disease_percent REAL NOT NULL
                CHECK (disease_percent BETWEEN 0 AND 100),
            max_disease_percent REAL NOT NULL
                CHECK (max_disease_percent BETWEEN 0 AND 100),
            max_weeds_per_m2 REAL NOT NULL CHECK (max_weeds_per_m2 >= 0),
            max_off_types_per_10000 REAL NOT NULL
                CHECK (max_off_types_per_10000 >= 0),
            min_isolation_m REAL NOT NULL CHECK (min_isolation_m >= 0),
            verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
            failure_reasons TEXT NOT NULL DEFAULT '',
            verified_by TEXT NOT NULL DEFAULT '',
            verified_date TEXT,
            status TEXT NOT NULL DEFAULT 'recorded'
                CHECK (status IN ('recorded','verified','superseded')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((verdict = 'fail') = (failure_reasons != '')),
            CHECK ((status = 'superseded') = (status_reason != '')),
            CHECK ((status = 'verified')
                = (verified_by != '' AND verified_date IS NOT NULL)
                OR status = 'superseded')
        )
        """,
            """
        CREATE TABLE cert_lab_tests (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            application_id INTEGER NOT NULL
                REFERENCES cert_applications(id),
            sample_code TEXT NOT NULL,
            lab_name TEXT NOT NULL DEFAULT '',
            analyst TEXT NOT NULL,
            test_date TEXT NOT NULL,
            purity_percent REAL NOT NULL
                CHECK (purity_percent BETWEEN 0 AND 100),
            germination_percent REAL NOT NULL
                CHECK (germination_percent BETWEEN 0 AND 100),
            moisture_percent REAL NOT NULL
                CHECK (moisture_percent BETWEEN 0 AND 100),
            other_seed_percent REAL NOT NULL DEFAULT 0
                CHECK (other_seed_percent BETWEEN 0 AND 100),
            inert_percent REAL NOT NULL DEFAULT 0
                CHECK (inert_percent BETWEEN 0 AND 100),
            weed_seeds_per_kg INTEGER NOT NULL DEFAULT 0
                CHECK (weed_seeds_per_kg >= 0),
            min_purity_percent REAL NOT NULL
                CHECK (min_purity_percent BETWEEN 0 AND 100),
            min_germination_percent REAL NOT NULL
                CHECK (min_germination_percent BETWEEN 0 AND 100),
            max_moisture_percent REAL NOT NULL
                CHECK (max_moisture_percent BETWEEN 0 AND 100),
            max_other_seed_percent REAL NOT NULL
                CHECK (max_other_seed_percent BETWEEN 0 AND 100),
            max_weed_seeds_per_kg INTEGER NOT NULL
                CHECK (max_weed_seeds_per_kg >= 0),
            notes TEXT NOT NULL DEFAULT '',
            status_reason TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'recorded'
                CHECK (status IN ('recorded','verified','superseded')),
            verified_date TEXT,
            verified_by TEXT NOT NULL DEFAULT '',
            failure_reasons TEXT NOT NULL DEFAULT '',
            verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
            created_at TEXT NOT NULL,
            CHECK ((status = 'verified')
                = (verified_by != '' AND verified_date IS NOT NULL)
                OR status = 'superseded'),
            CHECK ((status = 'superseded') = (status_reason != '')),
            CHECK ((verdict = 'fail') = (failure_reasons != ''))
        )
        """,
            """
        CREATE TABLE cert_decisions (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            application_id INTEGER NOT NULL
                REFERENCES cert_applications(id),
            decision TEXT NOT NULL
                CHECK (decision IN ('certify','downgrade','reject')),
            awarded_class TEXT
                CHECK (awarded_class IS NULL OR awarded_class IN
                    ('pre_basic','basic','certified')),
            decided_by TEXT NOT NULL,
            checked_by TEXT NOT NULL,
            decision_date TEXT NOT NULL,
            expiry_date TEXT,
            certificate_number TEXT NOT NULL DEFAULT '',
            rationale TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'issued'
                CHECK (status IN ('issued','appealed','superseded')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((decision = 'reject')
                = (awarded_class IS NULL
                    AND certificate_number = ''
                    AND expiry_date IS NULL)),
            CHECK (decided_by != checked_by),
            CHECK ((status = 'superseded') = (status_reason != '')),
            CHECK (expiry_date IS NULL OR expiry_date >= decision_date)
        )
        """,
            """
        CREATE TABLE cert_labels (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            decision_id INTEGER NOT NULL REFERENCES cert_decisions(id),
            application_id INTEGER NOT NULL
                REFERENCES cert_applications(id),
            label_kind TEXT NOT NULL DEFAULT 'official'
                CHECK (label_kind IN ('official','supplier')),
            seed_class TEXT NOT NULL
                CHECK (seed_class IN ('pre_basic','basic','certified')),
            label_colour TEXT NOT NULL,
            serial_start INTEGER NOT NULL CHECK (serial_start >= 0),
            serial_end INTEGER NOT NULL CHECK (serial_end >= 0),
            issued_count INTEGER NOT NULL CHECK (issued_count >= 1),
            voided_count INTEGER NOT NULL DEFAULT 0
                CHECK (voided_count >= 0),
            used_count INTEGER NOT NULL DEFAULT 0
                CHECK (used_count >= 0),
            package_size_kg REAL NOT NULL DEFAULT 0
                CHECK (package_size_kg >= 0),
            fee_cents INTEGER NOT NULL DEFAULT 0
                CHECK (fee_cents >= 0),
            issued_by TEXT NOT NULL,
            issued_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'issued'
                CHECK (status IN ('issued','partially_voided',
                    'voided','exhausted')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK (serial_end - serial_start + 1 = issued_count),
            CHECK (voided_count + used_count <= issued_count),
            CHECK ((status IN ('partially_voided','voided'))
                = (status_reason != ''))
        )
        """,
            """
        CREATE TABLE cert_appeals (
            id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
            decision_id INTEGER NOT NULL REFERENCES cert_decisions(id),
            application_id INTEGER NOT NULL
                REFERENCES cert_applications(id),
            appellant TEXT NOT NULL,
            grounds TEXT NOT NULL,
            lodged_date TEXT NOT NULL,
            reviewer TEXT NOT NULL DEFAULT '',
            resolution TEXT NOT NULL DEFAULT '',
            resolved_date TEXT,
            status TEXT NOT NULL DEFAULT 'lodged'
                CHECK (status IN ('lodged','under_review','upheld',
                    'overturned','withdrawn')),
            status_reason TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
            CHECK ((status IN ('upheld','overturned'))
                = (resolution != '' AND resolved_date IS NOT NULL)),
            CHECK ((status = 'withdrawn') = (status_reason != '')),
            CHECK (resolved_date IS NULL OR resolved_date >= lodged_date)
        )
        """,
            "CREATE INDEX idx_cert_schemes_status" " ON cert_schemes(status, crop_group)",
            "CREATE INDEX idx_cert_standards" " ON cert_class_standards(scheme_id, seed_class)",
            "CREATE INDEX idx_cert_applications_status"
            " ON cert_applications(status, decision_due_date)",
            "CREATE INDEX idx_cert_applications_scheme"
            " ON cert_applications(scheme_id, status, requested_class)",
            "CREATE INDEX idx_cert_applications_lot" " ON cert_applications(seed_lot_id, status)",
            "CREATE INDEX idx_cert_inspections_application"
            " ON cert_field_inspections(application_id, inspection_date, id)",
            "CREATE INDEX idx_cert_inspections_status"
            " ON cert_field_inspections(status, verdict, inspection_date)",
            "CREATE INDEX idx_cert_lab_tests_application"
            " ON cert_lab_tests(application_id, test_date, id)",
            "CREATE INDEX idx_cert_lab_status" " ON cert_lab_tests(status, verdict, test_date)",
            "CREATE INDEX idx_cert_decisions_application"
            " ON cert_decisions(application_id, decision_date, id)",
            "CREATE INDEX idx_cert_decisions_status"
            " ON cert_decisions(status, decision, expiry_date)",
            "CREATE INDEX idx_cert_labels_decision" " ON cert_labels(decision_id, status)",
            "CREATE INDEX idx_cert_labels_application" " ON cert_labels(application_id, status)",
            "CREATE INDEX idx_cert_appeals_decision" " ON cert_appeals(decision_id, status)",
            "CREATE INDEX idx_cert_appeals_status" " ON cert_appeals(status, lodged_date)",
        ),
    ),
    (
        58,
        "seed lot blending recipes components runs draws homogeneity samples releases",
        (
            """
            CREATE TABLE blend_recipes (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                blend_kind TEXT NOT NULL DEFAULT 'variety_mixture'
                    CHECK (blend_kind IN ('variety_mixture',
                        'species_mixture','lot_consolidation',
                        'formulated_coating','restoration_mix')),
                purpose TEXT NOT NULL DEFAULT 'commercial_sowing'
                    CHECK (purpose IN ('commercial_sowing',
                        'conservation_distribution','research_trial',
                        'restoration','certified_production',
                        'internal_stock')),
                target_batch_kg REAL NOT NULL DEFAULT 0
                    CHECK (target_batch_kg >= 0),
                tolerance_percent REAL NOT NULL DEFAULT 2
                    CHECK (tolerance_percent BETWEEN 0 AND 100),
                target_marker_percent REAL NOT NULL DEFAULT 0
                    CHECK (target_marker_percent BETWEEN 0 AND 100),
                max_marker_deviation_percent REAL NOT NULL DEFAULT 5
                    CHECK (max_marker_deviation_percent BETWEEN 0 AND 100),
                max_cv_percent REAL NOT NULL DEFAULT 5
                    CHECK (max_cv_percent BETWEEN 0 AND 100),
                min_samples INTEGER NOT NULL DEFAULT 5
                    CHECK (min_samples BETWEEN 1 AND 1000),
                min_germination_percent REAL NOT NULL DEFAULT 0
                    CHECK (min_germination_percent BETWEEN 0 AND 100),
                min_purity_percent REAL NOT NULL DEFAULT 0
                    CHECK (min_purity_percent BETWEEN 0 AND 100),
                max_moisture_percent REAL NOT NULL DEFAULT 100
                    CHECK (max_moisture_percent BETWEEN 0 AND 100),
                run_fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (run_fee_cents >= 0),
                sample_fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (sample_fee_cents >= 0),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','active','suspended',
                        'retired')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status IN ('suspended','retired'))
                    = (status_reason != ''))
            )
            """,
            """
            CREATE TABLE blend_components (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                recipe_id INTEGER NOT NULL REFERENCES blend_recipes(id),
                seed_lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                component_role TEXT NOT NULL DEFAULT 'primary'
                    CHECK (component_role IN ('primary','secondary',
                        'companion','filler','carrier')),
                proportion_percent REAL NOT NULL
                    CHECK (proportion_percent > 0
                        AND proportion_percent <= 100),
                unit_cost_cents_per_kg INTEGER NOT NULL DEFAULT 0
                    CHECK (unit_cost_cents_per_kg >= 0),
                sequence INTEGER NOT NULL DEFAULT 0
                    CHECK (sequence >= 0),
                status TEXT NOT NULL DEFAULT 'included'
                    CHECK (status IN ('included','removed')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'removed') = (status_reason != '')),
                UNIQUE (recipe_id, seed_lot_id)
            )
            """,
            """
            CREATE TABLE blend_runs (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                recipe_id INTEGER NOT NULL REFERENCES blend_recipes(id),
                output_lot_code TEXT NOT NULL DEFAULT '',
                operator TEXT NOT NULL,
                equipment TEXT NOT NULL DEFAULT '',
                planned_batch_kg REAL NOT NULL
                    CHECK (planned_batch_kg > 0),
                additive_kg REAL NOT NULL DEFAULT 0
                    CHECK (additive_kg >= 0),
                output_kg REAL NOT NULL DEFAULT 0
                    CHECK (output_kg >= 0),
                blend_round INTEGER NOT NULL DEFAULT 1
                    CHECK (blend_round >= 1),
                planned_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                started_date TEXT,
                completed_date TEXT,
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','in_progress','blended',
                        'quarantined','released','rejected','cancelled')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status IN ('quarantined','rejected','cancelled'))
                    = (status_reason != '')),
                CHECK (due_date >= planned_date),
                CHECK (started_date IS NULL OR started_date >= planned_date),
                CHECK (completed_date IS NULL OR started_date IS NULL
                    OR completed_date >= started_date),
                CHECK ((status IN ('blended','released'))
                    <= (completed_date IS NOT NULL AND output_kg > 0))
            )
            """,
            """
            CREATE TABLE blend_draws (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                run_id INTEGER NOT NULL REFERENCES blend_runs(id),
                component_id INTEGER NOT NULL
                    REFERENCES blend_components(id),
                seed_lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                blend_round INTEGER NOT NULL DEFAULT 1
                    CHECK (blend_round >= 1),
                target_proportion_percent REAL NOT NULL
                    CHECK (target_proportion_percent > 0
                        AND target_proportion_percent <= 100),
                planned_kg REAL NOT NULL CHECK (planned_kg >= 0),
                drawn_kg REAL NOT NULL DEFAULT 0 CHECK (drawn_kg >= 0),
                unit_cost_cents_per_kg INTEGER NOT NULL DEFAULT 0
                    CHECK (unit_cost_cents_per_kg >= 0),
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                drawn_by TEXT NOT NULL DEFAULT '',
                drawn_date TEXT,
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','recorded','superseded')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((status = 'superseded') = (status_reason != '')),
                CHECK ((status = 'recorded')
                    = (drawn_kg > 0 AND drawn_by != ''
                        AND drawn_date IS NOT NULL)
                    OR status = 'superseded')
            )
            """,
            """
            CREATE TABLE blend_samples (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                run_id INTEGER NOT NULL REFERENCES blend_runs(id),
                blend_round INTEGER NOT NULL DEFAULT 1
                    CHECK (blend_round >= 1),
                sample_point TEXT NOT NULL DEFAULT 'middle'
                    CHECK (sample_point IN ('start','quarter','middle',
                        'three_quarter','end','discharge','retained')),
                sampler TEXT NOT NULL,
                sample_date TEXT NOT NULL,
                sample_kg REAL NOT NULL DEFAULT 0 CHECK (sample_kg >= 0),
                marker_percent REAL NOT NULL
                    CHECK (marker_percent BETWEEN 0 AND 100),
                germination_percent REAL NOT NULL DEFAULT 0
                    CHECK (germination_percent BETWEEN 0 AND 100),
                purity_percent REAL NOT NULL DEFAULT 0
                    CHECK (purity_percent BETWEEN 0 AND 100),
                moisture_percent REAL NOT NULL DEFAULT 0
                    CHECK (moisture_percent BETWEEN 0 AND 100),
                target_marker_percent REAL NOT NULL
                    CHECK (target_marker_percent BETWEEN 0 AND 100),
                max_marker_deviation_percent REAL NOT NULL
                    CHECK (max_marker_deviation_percent BETWEEN 0 AND 100),
                verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
                failure_reasons TEXT NOT NULL DEFAULT '',
                verified_by TEXT NOT NULL DEFAULT '',
                verified_date TEXT,
                status TEXT NOT NULL DEFAULT 'recorded'
                    CHECK (status IN ('recorded','verified','superseded')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK ((verdict = 'fail') = (failure_reasons != '')),
                CHECK ((status = 'superseded') = (status_reason != '')),
                CHECK ((status = 'verified')
                    = (verified_by != '' AND verified_date IS NOT NULL)
                    OR status = 'superseded')
            )
            """,
            """
            CREATE TABLE blend_releases (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                run_id INTEGER NOT NULL REFERENCES blend_runs(id),
                decision TEXT NOT NULL
                    CHECK (decision IN ('release','quarantine','reject')),
                decided_by TEXT NOT NULL,
                checked_by TEXT NOT NULL,
                decision_date TEXT NOT NULL,
                expiry_date TEXT,
                rationale TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'issued'
                    CHECK (status IN ('issued','superseded')),
                status_reason TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                CHECK (decided_by != checked_by),
                CHECK ((decision = 'release') = (expiry_date IS NOT NULL)),
                CHECK ((status = 'superseded') = (status_reason != '')),
                CHECK (expiry_date IS NULL OR expiry_date >= decision_date)
            )
            """,
            "CREATE INDEX idx_blend_recipes_status"
            " ON blend_recipes(status, blend_kind, purpose)",
            "CREATE INDEX idx_blend_components_recipe"
            " ON blend_components(recipe_id, status, sequence)",
            "CREATE INDEX idx_blend_components_lot" " ON blend_components(seed_lot_id, status)",
            "CREATE INDEX idx_blend_runs_recipe" " ON blend_runs(recipe_id, status, planned_date)",
            "CREATE INDEX idx_blend_runs_status" " ON blend_runs(status, due_date)",
            "CREATE INDEX idx_blend_draws_run" " ON blend_draws(run_id, blend_round, status)",
            "CREATE INDEX idx_blend_draws_lot" " ON blend_draws(seed_lot_id, status)",
            "CREATE INDEX idx_blend_samples_run"
            " ON blend_samples(run_id, blend_round, status, verdict)",
            "CREATE INDEX idx_blend_samples_status"
            " ON blend_samples(status, verdict, sample_date)",
            "CREATE INDEX idx_blend_releases_run"
            " ON blend_releases(run_id, status, decision_date)",
            "CREATE INDEX idx_blend_releases_status"
            " ON blend_releases(status, decision, expiry_date)",
        ),
    ),
)
