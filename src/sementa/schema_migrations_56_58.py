"""Schema era: migrations 56 to 58.

Append-only; assembled in order by schema_latest.py.
"""

from sementa.schema_types import Migration

MIGRATIONS_56_58: tuple[Migration, ...] = (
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
