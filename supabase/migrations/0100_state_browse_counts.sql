-- Per-home inspection and citation counts for a state's browse page.
--
-- loadStateFacilitiesBrowse fetched every inspection id and every deficiency
-- row in 150-id batches, one request after another (about 450 requests for
-- California), and hit Vercel's 60 s limit. This returns the same three
-- counts in one query (about 0.35 s for California).
--
-- Same rules as the TypeScript it replaces:
--   inspections: visits dated on or before today (UTC).
--   total_citations: isCountableCitation. Null or blank codes count; C0010,
--     M9999 and one-letter-plus-0000 header codes do not.
--   serious_citations: class 'Type A' or severity >= 3.
--   Oregon rows with a null or blank code are skipped for both counts
--     (isHiddenOrAttachedRow).
CREATE OR REPLACE FUNCTION public.state_browse_counts(p_state_code text)
RETURNS TABLE(facility_id uuid, inspections integer, total_citations integer, serious_citations integer)
LANGUAGE sql
STABLE
AS $function$
  SELECT
    i.facility_id,
    COUNT(DISTINCT i.id)::integer,
    COUNT(d.id) FILTER (
      WHERE d.code IS NULL
         OR btrim(d.code) = ''
         OR (upper(btrim(d.code)) NOT IN ('C0010', 'M9999')
             AND upper(btrim(d.code)) !~ '^[A-Z]0000$')
    )::integer,
    COUNT(d.id) FILTER (WHERE d.class = 'Type A' OR COALESCE(d.severity, 0) >= 3)::integer
  FROM facilities f
  JOIN inspections i
    ON i.facility_id = f.id
   AND i.inspection_date <= (now() AT TIME ZONE 'utc')::date
  LEFT JOIN deficiencies d
    ON d.inspection_id = i.id
   AND NOT (f.state_code = 'OR' AND (d.code IS NULL OR btrim(d.code) = ''))
  WHERE f.state_code = p_state_code
    AND f.publishable = true
  GROUP BY i.facility_id
$function$;

GRANT EXECUTE ON FUNCTION public.state_browse_counts(text) TO anon, authenticated, service_role;
