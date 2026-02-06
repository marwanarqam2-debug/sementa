"""Schema era: migrations 53 to 55.

Append-only; assembled in order by schema_latest.py.
"""

from sementa.schema_types import Migration

MIGRATIONS_53_55: tuple[Migration, ...] = (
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
)
