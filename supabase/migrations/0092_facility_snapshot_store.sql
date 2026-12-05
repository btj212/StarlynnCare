-- Migration 0092: facility_snapshot_store
--
-- Nightly precomputed facility_snapshot JSON so a cache miss does not run
-- the live peer RPC. Migrations 0009, 0024, and 0030 said to swap when p95
-- exceeded 400ms. Snapshot statement timeouts passed that years ago.
-- Do not edit 0091.

CREATE TABLE IF NOT EXISTS facility_snapshot_store (
  facility_id uuid PRIMARY KEY REFERENCES facilities(id) ON DELETE CASCADE,
  snapshot jsonb NOT NULL,
  computed_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE facility_snapshot_store ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public can read facility_snapshot_store"
  ON facility_snapshot_store
  FOR SELECT
  USING (true);

GRANT SELECT ON facility_snapshot_store TO anon, authenticated;

COMMENT ON TABLE facility_snapshot_store IS
  'Full facility_snapshot() payload, refreshed by scrapers/refresh_snapshot_cache.py. Profile pages read this first and fall back to the live RPC only when no row exists.';
