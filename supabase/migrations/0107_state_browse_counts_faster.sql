-- 0107 (renumbered from 0106, which #382 took for facility_snapshot).
-- state_browse_counts, rewritten so each page of the browse list stays well
-- inside the anon role's 3 s statement_timeout.
--
-- The 0100 version joined every visit to every citation and used
-- COUNT(DISTINCT i.id), which sorted ~50k joined rows per call and spilled to
-- disk ("external merge"). loadStateFacilitiesBrowse pages through the RPC
-- 1,000 rows at a time, so California ran that full sort six times (about
-- 0.67 s each when idle) and the calls timed out under load (Vercel errors
-- through 2026-12-17). This version walks each published home's visits and
-- citations through their indexes (the 0104 pattern), so an ORDER BY id
-- LIMIT page reads only the homes it returns: about 0.18 s for California
-- page 2, no disk sort.
--
-- Same rules and results: on 2026-12-18 all 14,104 rows across every state
-- matched 0100 exactly (EXCEPT both ways returned 0 rows).
--   inspections: visits dated on or before today (UTC); homes with none are
--     left out, as before (inner join).
--   total_citations: isCountableCitation. Null or blank codes count; C0010,
--     M9999 and one-letter-plus-0000 header codes do not.
--   serious_citations: class 'Type A' or severity >= 3.
--   Oregon rows with a null or blank code are skipped for both counts.
CREATE OR REPLACE FUNCTION public.state_browse_counts(p_state_code text)
RETURNS TABLE(facility_id uuid, inspections integer, total_citations integer, serious_citations integer)
LANGUAGE sql
STABLE
AS $function$
  SELECT
    f.id,
    x.inspections,
    x.total_citations,
    x.serious_citations
  FROM facilities f
  CROSS JOIN LATERAL (
    SELECT
      COUNT(*)::integer AS inspections,
      COALESCE(SUM(d.total), 0)::integer AS total_citations,
      COALESCE(SUM(d.serious), 0)::integer AS serious_citations
    FROM inspections i
    LEFT JOIN LATERAL (
      SELECT
        COUNT(*) FILTER (
          WHERE dd.code IS NULL
             OR btrim(dd.code) = ''
             OR (upper(btrim(dd.code)) NOT IN ('C0010', 'M9999')
                 AND upper(btrim(dd.code)) !~ '^[A-Z]0000$')
        ) AS total,
        COUNT(*) FILTER (WHERE dd.class = 'Type A' OR COALESCE(dd.severity, 0) >= 3) AS serious
      FROM deficiencies dd
      WHERE dd.inspection_id = i.id
        AND NOT (f.state_code = 'OR' AND (dd.code IS NULL OR btrim(dd.code) = ''))
    ) d ON true
    WHERE i.facility_id = f.id
      AND i.inspection_date <= (now() AT TIME ZONE 'utc')::date
  ) x
  WHERE f.state_code = p_state_code
    AND f.publishable = true
    AND x.inspections > 0
$function$;

GRANT EXECUTE ON FUNCTION public.state_browse_counts(text) TO anon, authenticated, service_role;
