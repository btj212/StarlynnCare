-- state_memory_care_stats, rewritten to run inside the anon role's 3 s
-- statement_timeout. The 0103 version hashed every deficiency row (about
-- 1.9 s idle) and timed out under build load, so /data showed "The state
-- counts could not be loaded." This walks each published home's visits and
-- citations through their indexes (about 0.6 s). Same rules and results:
-- all 11 states matched 0103 exactly on 2026-12-17.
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
  SELECT
    f.state_code::text,
    COUNT(DISTINCT f.id)::integer,
    (COUNT(DISTINCT f.id) FILTER (WHERE x.n_visits > 0))::integer,
    MAX(x.newest),
    COALESCE(SUM(x.findings), 0)::integer,
    COALESCE(SUM(x.uncoded), 0)::integer,
    (COUNT(DISTINCT f.id) FILTER (WHERE x.serious > 0))::integer
  FROM facilities f
  LEFT JOIN LATERAL (
    SELECT
      COUNT(*) AS n_visits,
      MAX(i.inspection_date) AS newest,
      COALESCE(SUM(d.findings), 0) AS findings,
      COALESCE(SUM(d.uncoded), 0) AS uncoded,
      COALESCE(SUM(d.serious), 0) AS serious
    FROM inspections i
    LEFT JOIN LATERAL (
      SELECT
        COUNT(*) AS findings,
        COUNT(*) FILTER (WHERE dd.class IS NULL AND dd.severity IS NULL) AS uncoded,
        COUNT(*) FILTER (WHERE dd.class = 'Type A' OR COALESCE(dd.severity, 0) >= 3) AS serious
      FROM deficiencies dd
      WHERE dd.inspection_id = i.id
        AND i.inspection_date >= p_cutoff
        AND NOT (f.state_code = 'OR' AND COALESCE(btrim(dd.code), '') = '')
    ) d ON true
    WHERE i.facility_id = f.id
      AND i.inspection_date IS NOT NULL
      AND i.inspection_date <= p_today
  ) x ON true
  WHERE f.publishable = true
  GROUP BY f.state_code
$function$;
