-- Per-state counts for /data, /methodology, the state "how to check" guides
-- and the serious-citations research page, in one query.
--
-- loadStateMemoryCareStats walked every state's facility ids, inspections and
-- deficiencies in 150-id batches. During deploys /data and the Illinois guide
-- ran past Next's 60 s static generation limit (2026-12-16). This returns the
-- same numbers for all states in about 2 s.
--
-- Same rules as the TypeScript it replaces:
--   published: publishable facilities in the state.
--   with_inspection / newest: homes with a dated visit on or before p_today.
--   findings: deficiency rows on visits from p_cutoff to p_today. Oregon rows
--     with a null or blank code are skipped (isHiddenOrAttachedRow).
--   uncoded: those findings with no class and no severity.
--   serious_homes: homes with a finding of class 'Type A' or severity >= 3.
CREATE OR REPLACE FUNCTION public.state_memory_care_stats(p_cutoff date, p_today date)
RETURNS TABLE(
  state_code text,
  published integer,
  with_inspection integer,
  newest date,
  findings integer,
  uncoded integer,
  serious_homes integer
)
LANGUAGE sql
STABLE
AS $function$
  WITH f AS (
    SELECT id, state_code::text AS st FROM facilities WHERE publishable = true
  ),
  insp AS (
    SELECT i.id, i.facility_id, i.inspection_date, f.st
    FROM inspections i
    JOIN f ON f.id = i.facility_id
    WHERE i.inspection_date IS NOT NULL
      AND i.inspection_date <= p_today
  ),
  wi AS (
    SELECT st, COUNT(DISTINCT facility_id)::integer AS homes, MAX(inspection_date) AS newest
    FROM insp GROUP BY st
  ),
  fd AS (
    SELECT insp.st, insp.facility_id, d.class, d.severity
    FROM insp
    JOIN deficiencies d ON d.inspection_id = insp.id
    WHERE insp.inspection_date >= p_cutoff
      AND NOT (insp.st = 'OR' AND (d.code IS NULL OR btrim(d.code) = ''))
  ),
  fa AS (
    SELECT
      st,
      COUNT(*)::integer AS findings,
      COUNT(*) FILTER (WHERE class IS NULL AND severity IS NULL)::integer AS uncoded,
      COUNT(DISTINCT facility_id) FILTER (WHERE class = 'Type A' OR COALESCE(severity, 0) >= 3)::integer AS serious_homes
    FROM fd GROUP BY st
  ),
  pub AS (
    SELECT st, COUNT(*)::integer AS published FROM f GROUP BY st
  )
  SELECT
    pub.st,
    pub.published,
    COALESCE(wi.homes, 0),
    wi.newest,
    COALESCE(fa.findings, 0),
    COALESCE(fa.uncoded, 0),
    COALESCE(fa.serious_homes, 0)
  FROM pub
  LEFT JOIN wi USING (st)
  LEFT JOIN fa USING (st)
$function$;

GRANT EXECUTE ON FUNCTION public.state_memory_care_stats(date, date) TO anon, authenticated;
