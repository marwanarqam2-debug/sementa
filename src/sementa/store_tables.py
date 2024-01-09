"""The closed table registry the store interpolates identifiers from.

Split from store.py so the allowlist -- which grows with every
migration -- has one obvious home. New tables join KNOWN_TABLES
in the same commit as their migration.
"""

# Identifiers cannot be bound parameters, so table names interpolated
# by the helpers below must come from this closed set; anything else
# is refused, never interpolated. New tables join the set in the same
# commit as their migration.
KNOWN_TABLES: frozenset[str] = frozenset(
    {
        "taxa",
        "donors",
        "missions",
        "accessions",
        "chambers",
        "seed_lots",
        "viability_tests",
        "audit_log",
        "recipients",
        "distribution_requests",
        "distribution_items",
        "regeneration_cycles",
        "grow_out_plots",
        "trait_definitions",
        "trait_scale_values",
        "characterization_observations",
        "quarantine_cases",
        "quarantine_inspections",
        "quarantine_treatments",
        "phyto_certificates",
        "partner_sites",
        "safety_deposits",
        "permits",
        "invoices",
        "invoice_payments",
        "chamber_readings",
        "alert_acknowledgements",
        "mission_sites",
        "mission_participants",
        "health_tests",
        "dormancy_treatments",
        "operators",
        "access_policy",
        "inventory_audits",
        "audit_counts",
        "partner_agreements",
        "work_tasks",
        "processing_batches",
        "equipment",
        "taxon_synonyms",
        "risks",
        "risk_actions",
        "calibrations",
        "shipments",
        "site_profiles",
        "operator_competencies",
        "longevity_assessments",
        "cryo_units",
        "cryo_events",
        "community_banks",
        "seed_loans",
        "field_trials",
        "trial_observations",
        "distribution_feedback",
        "herbarium_vouchers",
        "voucher_determinations",
        "voucher_loans",
        "screening_protocols",
        "screening_runs",
        "screening_scores",
        "grants",
        "grant_report_deadlines",
        "budget_lines",
        "budget_reallocations",
        "commitments",
        "expenditures",
        "federation_nodes",
        "sync_packages",
        "sync_package_counts",
        "sync_conflicts",
        "catalogue_editions",
        "catalogue_entries",
        "catalogue_releases",
        "node_heartbeats",
        "monitored_populations",
        "population_censuses",
        "allele_snapshots",
        "marker_panels",
        "genotype_samples",
        "allele_calls",
    }
)

# Tables whose rows carry a creation timestamp (see
# records.TimestampedRecord); insert() stamps it when the caller
# did not supply one, so the value is generated in exactly one place.
TIMESTAMPED_TABLES: frozenset[str] = KNOWN_TABLES - {
    "access_policy",
    "distribution_items",
    "grow_out_plots",
    "trait_scale_values",
    "quarantine_inspections",
    "quarantine_treatments",
}
