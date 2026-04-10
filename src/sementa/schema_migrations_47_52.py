"""Schema era: migrations 47 to 52.

Append-only; assembled in order by schema_latest.py.
"""

from sementa.schema_types import Migration

MIGRATIONS_47_52: tuple[Migration, ...] = (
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
)
