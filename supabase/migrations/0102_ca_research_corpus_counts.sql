-- Live California research corpus counts, in one query.
--
-- loadCaResearchCorpus counted deficiencies with four head-count requests per
-- 150-inspection batch (several hundred requests for California). Five
-- research pages share it, and during deploys they ran past Next's 60 s
-- static generation limit and failed production builds (2026-12-16). This
-- returns the same three numbers in about 0.2 s.
--
-- Same rules as the TypeScript it replaces:
--   homes: publishable California facilities.
--   deficiencies: every deficiency row on any of their inspections.
--   dementia_statute: rows whose code contains 87705 or 87706, counted once.
CREATE OR REPLACE FUNCTION public.ca_research_corpus_counts()
RETURNS TABLE(homes integer, deficiencies integer, dementia_statute integer)
LANGUAGE sql
STABLE
AS $function$
  SELECT
    COUNT(DISTINCT f.id)::integer,
    COUNT(d.id)::integer,
    COUNT(d.id) FILTER (WHERE d.code LIKE '%87705%' OR d.code LIKE '%87706%')::integer
  FROM facilities f
  LEFT JOIN inspections i ON i.facility_id = f.id
  LEFT JOIN deficiencies d ON d.inspection_id = i.id
  WHERE f.state_code = 'CA'
    AND f.publishable = true
$function$;

GRANT EXECUTE ON FUNCTION public.ca_research_corpus_counts() TO anon, authenticated;
