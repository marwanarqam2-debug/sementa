"""Schema era: migration 59 (nursery transplant production).

Append-only like every era before it: this module carries the
single migration that adds the nursery_ tables, and
schema_latest assembles it after MIGRATIONS_56_58 so versions
stay contiguous 1..59. CHECK constraints mirror the
NURSERY_* vocabularies in declarations_operations_d exactly,
and the tray arithmetic -- cells sown is trays times cells
per tray, seed sown is cells times seeds per cell, a count
partitions the cells it checked -- is stated in the schema as
well as the operations, so geometry cannot drift between
layers.
"""

from sementa.schema_types import Migration

MIGRATIONS_59: tuple[Migration, ...] = (
    (
        59,
        "nursery protocols batches counts transplants hardening dispatches",
        (
            """
            CREATE TABLE nursery_protocols (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
                crop_name TEXT NOT NULL,
                tray_kind TEXT NOT NULL DEFAULT 'plug_tray'
                    CHECK (tray_kind IN ('plug_tray','seed_flat',
                        'cell_pack','root_trainer','soil_block')),
                purpose TEXT NOT NULL DEFAULT 'regeneration'
                    CHECK (purpose IN ('regeneration','grow_out',
                        'restoration','research_trial',
                        'conservation_distribution',
                        'commercial_dispatch')),
                bench_kind TEXT NOT NULL DEFAULT 'germination_bench'
                    CHECK (bench_kind IN ('germination_bench',
                        'heated_bench','mist_bench','shade_bench')),
                cells_per_tray INTEGER NOT NULL DEFAULT 128
                    CHECK (cells_per_tray BETWEEN 1 AND 10000),
                seeds_per_cell INTEGER NOT NULL DEFAULT 1
                    CHECK (seeds_per_cell BETWEEN 1 AND 100),
                bench_capacity_cells INTEGER NOT NULL DEFAULT 0
                    CHECK (bench_capacity_cells >= 0),
                min_emergence_percent REAL NOT NULL DEFAULT 70
                    CHECK (min_emergence_percent BETWEEN 0 AND 100),
                min_count_coverage_percent REAL NOT NULL DEFAULT 50
                    CHECK (min_count_coverage_percent
                        BETWEEN 0 AND 100),
                max_abnormal_percent REAL NOT NULL DEFAULT 10
                    CHECK (max_abnormal_percent BETWEEN 0 AND 100),
                germination_min_days INTEGER NOT NULL DEFAULT 5
                    CHECK (germination_min_days BETWEEN 0 AND 365),
                germination_max_days INTEGER NOT NULL DEFAULT 21
                    CHECK (germination_max_days BETWEEN 0 AND 365),
                min_survival_percent REAL NOT NULL DEFAULT 85
                    CHECK (min_survival_percent BETWEEN 0 AND 100),
                survival_check_days INTEGER NOT NULL DEFAULT 3
                    CHECK (survival_check_days BETWEEN 0 AND 365),
                min_hardening_days INTEGER NOT NULL DEFAULT 7
                    CHECK (min_hardening_days BETWEEN 1 AND 365),
                dispatch_validity_days INTEGER NOT NULL DEFAULT 14
                    CHECK (dispatch_validity_days BETWEEN 1 AND 30),
                target_height_cm REAL NOT NULL DEFAULT 0
                    CHECK (target_height_cm BETWEEN 0 AND 1000),
                batch_fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (batch_fee_cents >= 0),
                per_tray_cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (per_tray_cost_cents >= 0),
                count_fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (count_fee_cents >= 0),
                dispatch_fee_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (dispatch_fee_cents >= 0),
                status TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft','active','suspended','retired')),
                status_reason TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                CHECK ((status IN ('suspended','retired'))
                    = (status_reason != ''))
            )
            """,
            """
            CREATE TABLE nursery_batches (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                protocol_id INTEGER NOT NULL REFERENCES nursery_protocols(id),
                seed_lot_id INTEGER NOT NULL REFERENCES seed_lots(id),
                grower TEXT NOT NULL,
                bench_location TEXT NOT NULL DEFAULT '',
                substrate_name TEXT NOT NULL DEFAULT '',
                substrate_expiry_date TEXT,
                trays_sown INTEGER NOT NULL
                    CHECK (trays_sown BETWEEN 1 AND 100000),
                cells_per_tray INTEGER NOT NULL
                    CHECK (cells_per_tray BETWEEN 1 AND 10000),
                seeds_per_cell INTEGER NOT NULL
                    CHECK (seeds_per_cell BETWEEN 1 AND 100),
                cells_sown INTEGER NOT NULL CHECK (cells_sown > 0),
                seeds_sown INTEGER NOT NULL CHECK (seeds_sown > 0),
                planned_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                sown_date TEXT,
                pricking_started_date TEXT,
                hardening_started_date TEXT,
                ready_date TEXT,
                dispatched_date TEXT,
                dispatched_count INTEGER NOT NULL DEFAULT 0
                    CHECK (dispatched_count >= 0),
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned','sown','pricking',
                        'hardening','ready','dispatched',
                        'quarantined','rejected','cancelled')),
                status_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (cells_sown = trays_sown * cells_per_tray),
                CHECK (seeds_sown = cells_sown * seeds_per_cell),
                CHECK ((status IN ('quarantined','rejected',
                    'cancelled')) = (status_reason != '')),
                CHECK (due_date >= planned_date),
                CHECK (sown_date IS NULL OR sown_date >= planned_date),
                CHECK ((status IN ('sown','pricking','hardening',
                    'ready','dispatched'))
                    <= (sown_date IS NOT NULL)),
                CHECK ((status IN ('ready','dispatched'))
                    <= (ready_date IS NOT NULL)),
                CHECK ((status = 'dispatched')
                    <= (dispatched_date IS NOT NULL
                        AND dispatched_count > 0))
            )
            """,
            """
            CREATE TABLE nursery_counts (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                batch_id INTEGER NOT NULL REFERENCES nursery_batches(id),
                counted_by TEXT NOT NULL,
                count_date TEXT NOT NULL,
                cells_checked INTEGER NOT NULL
                    CHECK (cells_checked > 0),
                cells_with_seedling INTEGER NOT NULL
                    CHECK (cells_with_seedling >= 0),
                empty_cells INTEGER NOT NULL CHECK (empty_cells >= 0),
                abnormal_cells INTEGER NOT NULL
                    CHECK (abnormal_cells >= 0),
                emerged_seedlings INTEGER NOT NULL
                    CHECK (emerged_seedlings >= 0),
                emergence_percent REAL NOT NULL
                    CHECK (emergence_percent BETWEEN 0 AND 100),
                abnormal_percent REAL NOT NULL
                    CHECK (abnormal_percent BETWEEN 0 AND 100),
                min_emergence_percent REAL NOT NULL
                    CHECK (min_emergence_percent BETWEEN 0 AND 100),
                max_abnormal_percent REAL NOT NULL
                    CHECK (max_abnormal_percent BETWEEN 0 AND 100),
                verdict TEXT NOT NULL CHECK (verdict IN ('pass','fail')),
                failure_reasons TEXT NOT NULL DEFAULT '',
                verified_by TEXT NOT NULL DEFAULT '', verified_date TEXT,
                status TEXT NOT NULL DEFAULT 'recorded'
                    CHECK (status IN ('recorded','verified',
                        'superseded')),
                status_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (cells_with_seedling + empty_cells
                    + abnormal_cells = cells_checked),
                CHECK ((verdict = 'fail') = (failure_reasons != '')),
                CHECK ((status = 'superseded')
                    = (status_reason != '')),
                CHECK (status = 'superseded' OR (status = 'verified')
                    = (verified_by != '' AND verified_date IS NOT NULL))
            )
            """,
            """
            CREATE TABLE nursery_transplants (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                batch_id INTEGER NOT NULL REFERENCES nursery_batches(id),
                transplanted_by TEXT NOT NULL,
                transplant_date TEXT NOT NULL,
                destination_kind TEXT NOT NULL DEFAULT 'pot'
                    CHECK (destination_kind IN ('larger_cell','pot',
                        'soil_block','grow_bag','field_bed')),
                destination_location TEXT NOT NULL DEFAULT '',
                destination_capacity INTEGER NOT NULL DEFAULT 0
                    CHECK (destination_capacity >= 0),
                seedlings_moved INTEGER NOT NULL
                    CHECK (seedlings_moved > 0),
                pots_filled INTEGER NOT NULL
                    CHECK (pots_filled > 0),
                handling_losses INTEGER NOT NULL DEFAULT 0
                    CHECK (handling_losses >= 0),
                survivors_count INTEGER NOT NULL DEFAULT 0
                    CHECK (survivors_count >= 0),
                survival_percent REAL NOT NULL DEFAULT 0
                    CHECK (survival_percent BETWEEN 0 AND 100),
                checked_by TEXT NOT NULL DEFAULT '',
                checked_date TEXT,
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                status TEXT NOT NULL DEFAULT 'moved'
                    CHECK (status IN ('moved','survival_checked',
                        'superseded')),
                status_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (pots_filled <= seedlings_moved),
                CHECK (handling_losses < seedlings_moved),
                CHECK (survivors_count
                    <= seedlings_moved - handling_losses),
                CHECK ((status = 'superseded')
                    = (status_reason != '')),
                CHECK (status = 'superseded'
                    OR (status = 'survival_checked')
                    = (checked_by != '' AND checked_date IS NOT NULL))
            )
            """,
            """
            CREATE TABLE nursery_hardening (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                batch_id INTEGER NOT NULL REFERENCES nursery_batches(id),
                regime TEXT NOT NULL DEFAULT 'outdoor_yard'
                    CHECK (regime IN ('shade_cloth','wind_exposure',
                        'reduced_watering','cold_frame',
                        'outdoor_yard','combined')),
                location TEXT NOT NULL DEFAULT '',
                started_by TEXT NOT NULL,
                started_date TEXT NOT NULL,
                finished_date TEXT,
                checked_by TEXT NOT NULL DEFAULT '',
                seedlings_in INTEGER NOT NULL CHECK (seedlings_in > 0),
                seedlings_out INTEGER NOT NULL DEFAULT 0
                    CHECK (seedlings_out >= 0),
                losses INTEGER NOT NULL DEFAULT 0 CHECK (losses >= 0),
                min_days INTEGER NOT NULL CHECK (min_days >= 1),
                days_hardened INTEGER NOT NULL DEFAULT 0
                    CHECK (days_hardened >= 0),
                cost_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (cost_cents >= 0),
                status TEXT NOT NULL DEFAULT 'under_way'
                    CHECK (status IN ('under_way','completed',
                        'superseded')),
                status_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (seedlings_out + losses <= seedlings_in),
                CHECK ((status = 'superseded')
                    = (status_reason != '')),
                CHECK (status = 'superseded'
                    OR (status = 'completed')
                    = (finished_date IS NOT NULL AND checked_by != ''
                        AND seedlings_out > 0
                        AND days_hardened >= min_days)),
                CHECK (finished_date IS NULL
                    OR finished_date >= started_date)
            )
            """,
            """
            CREATE TABLE nursery_dispatches (
                id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
                batch_id INTEGER NOT NULL REFERENCES nursery_batches(id),
                decision TEXT NOT NULL
                    CHECK (decision IN ('dispatch','hold','reject')),
                decided_by TEXT NOT NULL,
                checked_by TEXT NOT NULL,
                decision_date TEXT NOT NULL,
                expiry_date TEXT,
                recipient_name TEXT NOT NULL DEFAULT '',
                quantity INTEGER NOT NULL DEFAULT 0
                    CHECK (quantity >= 0),
                rationale TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'issued'
                    CHECK (status IN ('issued','superseded')),
                status_reason TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                CHECK (decided_by != checked_by),
                CHECK ((decision = 'dispatch')
                    = (expiry_date IS NOT NULL AND quantity > 0
                        AND recipient_name != '')),
                CHECK (decision = 'dispatch' OR quantity = 0),
                CHECK ((status = 'superseded')
                    = (status_reason != '')),
                CHECK (expiry_date IS NULL
                    OR expiry_date >= decision_date)
            )
            """,
            "CREATE INDEX idx_nursery_protocols_status"
            " ON nursery_protocols(status, tray_kind, purpose)",
            "CREATE INDEX idx_nursery_batches_protocol"
            " ON nursery_batches(protocol_id, status, planned_date)",
            "CREATE INDEX idx_nursery_batches_lot" " ON nursery_batches(seed_lot_id, status)",
            "CREATE INDEX idx_nursery_batches_status" " ON nursery_batches(status, due_date)",
            "CREATE INDEX idx_nursery_counts_batch"
            " ON nursery_counts(batch_id, status, count_date)",
            "CREATE INDEX idx_nursery_counts_status"
            " ON nursery_counts(status, verdict, count_date)",
            "CREATE INDEX idx_nursery_transplants_batch"
            " ON nursery_transplants(batch_id, status, transplant_date)",
            "CREATE INDEX idx_nursery_hardening_batch"
            " ON nursery_hardening(batch_id, status, started_date)",
            "CREATE INDEX idx_nursery_dispatches_batch"
            " ON nursery_dispatches(batch_id, status, decision_date)",
            "CREATE INDEX idx_nursery_dispatches_status"
            " ON nursery_dispatches(status, decision, expiry_date)",
        ),
    ),
)
