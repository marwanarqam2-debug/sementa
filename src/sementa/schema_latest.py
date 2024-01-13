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
)
