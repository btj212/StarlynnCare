-- Legacy California rows (positional loader, no CDSS report key) that a keyed
-- report replaced at load time (scrapers/ccld_citations_ingest.py,
-- replace_legacy_twins). Kept so any replacement can be undone.
CREATE SCHEMA IF NOT EXISTS backup;

CREATE TABLE IF NOT EXISTS backup.ca_legacy_replaced (
  inspection_id          uuid        NOT NULL,
  replaced_by_report_key text        NOT NULL,
  inspection_row         jsonb       NOT NULL,
  deficiency_rows        jsonb       NOT NULL DEFAULT '[]'::jsonb,
  replaced_at            timestamptz NOT NULL DEFAULT now()
);
