"""Latest schema era: migrations 32 onward.

Split from schema_current.py when the current era filled; migrations
stay append-only and assembled in order by schema.py.
"""

from sementa.schema_foundation import Migration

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
)
