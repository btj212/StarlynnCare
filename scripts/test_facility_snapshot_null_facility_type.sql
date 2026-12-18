-- Predicate fixture for migration 0091.
--
-- Not executed in CI or in the session that added 0091. This repo has no
-- Postgres test harness, and that session must not connect to a database.
-- scripts/test_facility_snapshot_null_facility_type.ts reads these rows and
-- checks the same expectations. A person can run this file later with
-- psql against an empty local database. It uses a temporary table only.
-- It does not call facility_snapshot and it does not read live homes.
--
-- Why these rows exist: a NULL facility_type makes
--   facility_type = 'Nursing Home'
-- NULL, NULL OR false NULL, and NOT NULL NULL. The peer WHERE then drops
-- the row. Homes with a real facility_type, a blank facility_type, or an
-- NF / Nursing Care Facility license must stay on the 0089 result.

DROP TABLE IF EXISTS snapshot_peer_fixture;
CREATE TEMP TABLE snapshot_peer_fixture (
  id text PRIMARY KEY,
  facility_type text,
  license_type text,
  beds int,
  state_code text,
  serves_memory_care boolean
);

INSERT INTO snapshot_peer_fixture
  (id, facility_type, license_type, beds, state_code, serves_memory_care)
VALUES
  ('hidden_manor', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_02', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_03', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_04', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_05', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_06', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_07', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_08', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_09', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_10', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_peer_11', NULL, 'Assisted Living Home', 10, 'AZ', true),
  ('null_overall_only', NULL, 'Assisted Living Home', 10, 'AZ', false),
  ('typed_01', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_02', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_03', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_04', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_05', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_06', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_07', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_08', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_09', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_10', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_11', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('typed_12', 'RCFE', 'Assisted Living Home', 10, 'AZ', true),
  ('nursing_home', 'Nursing Home', 'Assisted Living Home', 10, 'AZ', true),
  ('nf_license', NULL, 'NF', 10, 'AZ', false),
  ('blank_type', '', 'Assisted Living Home', 10, 'AZ', true),
  ('other_state', NULL, 'Assisted Living Home', 10, 'UT', true),
  ('other_band', NULL, 'Assisted Living Home', 80, 'AZ', true);

-- old_kept is true only when 0089's NOT (...) is true. A NULL result is
-- not true, which is the same as the peer WHERE dropping the row.
DROP TABLE IF EXISTS snapshot_peer_flags;
CREATE TEMP TABLE snapshot_peer_flags AS
SELECT
  id,
  facility_type,
  license_type,
  beds,
  state_code,
  serves_memory_care,
  ((NOT (facility_type = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))) IS TRUE) AS old_kept,
  ((facility_type = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility')) IS TRUE) AS old_nursing,
  ((NOT (coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))) IS TRUE) AS new_kept,
  ((coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility')) IS TRUE) AS new_nursing,
  state_code = 'AZ'
    AND license_type = 'Assisted Living Home'
    AND (CASE WHEN beds IS NULL THEN 'unknown'
              WHEN beds <= 6 THEN 'xs'
              WHEN beds <= 24 THEN 'small'
              WHEN beds <= 60 THEN 'medium'
              WHEN beds <= 100 THEN 'large'
              ELSE 'xl' END) = 'small' AS same_cohort
FROM snapshot_peer_fixture;

DO $$
DECLARE
  null_type_old int;
  null_type_new int;
  null_type_mc_old int;
  null_type_mc_new int;
  typed_old int;
  typed_new int;
  subject_old_kept boolean;
  subject_new_kept boolean;
  subject_old_nursing boolean;
  subject_new_nursing boolean;
BEGIN
  -- Same state, same small bed band, same Assisted Living Home license.
  -- 0089 drops every NULL facility_type row. 0091 keeps them. Twelve is
  -- past the page's minimum of 10 peers, which this migration does not change.
  SELECT
    count(*) FILTER (WHERE facility_type IS NULL AND old_kept),
    count(*) FILTER (WHERE facility_type IS NULL AND new_kept),
    count(*) FILTER (WHERE facility_type IS NULL AND serves_memory_care AND old_kept),
    count(*) FILTER (WHERE facility_type IS NULL AND serves_memory_care AND new_kept),
    count(*) FILTER (WHERE facility_type = 'RCFE' AND serves_memory_care AND old_kept),
    count(*) FILTER (WHERE facility_type = 'RCFE' AND serves_memory_care AND new_kept)
  INTO null_type_old, null_type_new, null_type_mc_old, null_type_mc_new, typed_old, typed_new
  FROM snapshot_peer_flags
  WHERE same_cohort;

  IF null_type_old <> 0 THEN
    RAISE EXCEPTION '0089 must drop every NULL facility_type peer, got %', null_type_old;
  END IF;
  IF null_type_new <> 12 THEN
    RAISE EXCEPTION '0091 must keep the NULL facility_type cohort, got %', null_type_new;
  END IF;
  IF null_type_mc_old <> 0 THEN
    RAISE EXCEPTION '0089 must drop NULL facility_type memory-care peers, got %', null_type_mc_old;
  END IF;
  IF null_type_mc_new <> 11 THEN
    RAISE EXCEPTION '0091 must keep NULL facility_type memory-care peers, got %', null_type_mc_new;
  END IF;
  IF typed_old <> 12 OR typed_new <> 12 THEN
    RAISE EXCEPTION 'memory-care homes with facility_type set must be unchanged, old % new %', typed_old, typed_new;
  END IF;
  IF EXISTS (
    SELECT 1 FROM snapshot_peer_flags
    WHERE facility_type = 'RCFE'
      AND (old_kept IS DISTINCT FROM new_kept OR old_nursing IS DISTINCT FROM new_nursing)
  ) THEN
    RAISE EXCEPTION 'a home with facility_type set changed cohort';
  END IF;

  SELECT f.old_kept, f.new_kept, f.old_nursing, f.new_nursing
  INTO subject_old_kept, subject_new_kept, subject_old_nursing, subject_new_nursing
  FROM snapshot_peer_flags AS f
  WHERE f.id = 'hidden_manor';
  IF subject_old_kept OR NOT subject_new_kept OR subject_old_nursing OR subject_new_nursing THEN
    RAISE EXCEPTION 'hidden_manor must be out under 0089 and in, not nursing, under 0091';
  END IF;

  SELECT f.old_kept, f.new_kept, f.old_nursing, f.new_nursing
  INTO subject_old_kept, subject_new_kept, subject_old_nursing, subject_new_nursing
  FROM snapshot_peer_flags AS f
  WHERE f.id = 'nursing_home';
  IF NOT (subject_old_nursing AND subject_new_nursing AND NOT subject_old_kept AND NOT subject_new_kept) THEN
    RAISE EXCEPTION 'facility_type Nursing Home must stay nursing and stay out of the elder set';
  END IF;

  SELECT f.old_kept, f.new_kept, f.old_nursing, f.new_nursing
  INTO subject_old_kept, subject_new_kept, subject_old_nursing, subject_new_nursing
  FROM snapshot_peer_flags AS f
  WHERE f.id = 'nf_license';
  IF NOT (subject_old_nursing AND subject_new_nursing AND NOT subject_old_kept AND NOT subject_new_kept) THEN
    RAISE EXCEPTION 'an NF license must stay nursing when facility_type is NULL';
  END IF;

  SELECT f.old_kept, f.new_kept, f.old_nursing, f.new_nursing
  INTO subject_old_kept, subject_new_kept, subject_old_nursing, subject_new_nursing
  FROM snapshot_peer_flags AS f
  WHERE f.id = 'blank_type';
  IF NOT (subject_old_kept AND subject_new_kept AND NOT subject_old_nursing AND NOT subject_new_nursing) THEN
    RAISE EXCEPTION 'a blank facility_type was already not nursing';
  END IF;

  IF EXISTS (
    SELECT 1 FROM snapshot_peer_flags AS f
    WHERE f.same_cohort AND f.new_kept AND f.id IN ('other_state', 'other_band', 'nursing_home', 'nf_license')
  ) THEN
    RAISE EXCEPTION 'nursing, another state, or another bed band entered the peer set';
  END IF;

  SELECT f.new_kept INTO subject_new_kept FROM snapshot_peer_flags AS f WHERE f.id = 'other_state';
  IF NOT subject_new_kept THEN
    RAISE EXCEPTION 'another state must still pass the nursing predicate';
  END IF;
  IF EXISTS (SELECT 1 FROM snapshot_peer_flags AS f WHERE f.same_cohort AND f.id = 'other_state') THEN
    RAISE EXCEPTION 'another state joined the Arizona cohort';
  END IF;

  SELECT f.new_kept INTO subject_new_kept FROM snapshot_peer_flags AS f WHERE f.id = 'other_band';
  IF NOT subject_new_kept THEN
    RAISE EXCEPTION 'another bed band must still pass the nursing predicate';
  END IF;
  IF EXISTS (SELECT 1 FROM snapshot_peer_flags AS f WHERE f.same_cohort AND f.id = 'other_band') THEN
    RAISE EXCEPTION 'another bed band joined the small cohort';
  END IF;
END $$;

-- Grade is not selected here. facility_snapshot sets v_letter only in
-- `if v_sev_pct is not null and v_has_insp then`. v_sev_pct is filled from
-- the peer array. When that array is empty the letter stays null. 0091 does
-- not change that IF. hidden_manor is in the new peer set above and out of
-- the old one, which is what lets the existing grade rule return a letter.
-- This file does not call facility_snapshot.
