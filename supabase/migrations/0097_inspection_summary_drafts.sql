-- ============================================================
-- StarlynnCare Migration 0097 — inspection summary holding table
--
-- Not applied. Generated summaries land here first, with the generator
-- version, the input hash, and the QA gate result. Only a promote step
-- (summarize_inspections.py --promote VERSION) copies a passing row to
-- inspections.narrative_summary, and it stamps that version on the live row
-- so one bad batch can be found and set back to NULL.
--
-- generator_version is "<prompt>.<template>@<git sha>/<batch UTC>", unique
-- per run. Undo SQL is in the PR that added this file.
-- ============================================================

CREATE TABLE IF NOT EXISTS public.inspection_summary_drafts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  inspection_id uuid NOT NULL REFERENCES public.inspections(id) ON DELETE CASCADE,
  state_code text NOT NULL,
  generator_version text NOT NULL,
  input_sha256 text NOT NULL,
  path text NOT NULL CHECK (path IN ('rule_only', 'observations', 'held')),
  summary text,
  gate_passed boolean NOT NULL,
  gate_reasons text[] NOT NULL DEFAULT '{}',
  model text,
  cost jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  promoted_at timestamptz,
  replaced_summary text,
  undone_at timestamptz,
  UNIQUE (inspection_id, generator_version)
);

CREATE INDEX IF NOT EXISTS idx_inspection_summary_drafts_version
  ON public.inspection_summary_drafts (generator_version);

COMMENT ON TABLE public.inspection_summary_drafts IS
  'Generated summaries waiting for promotion. Written by scrapers/summarize_inspections.py --to-table.';
COMMENT ON COLUMN public.inspection_summary_drafts.replaced_summary IS
  'The live narrative_summary this draft overwrote on promote (NULL when the live row was empty).';

ALTER TABLE public.inspection_summary_drafts ENABLE ROW LEVEL SECURITY;

-- No policies. The service role bypasses RLS. The publishable key cannot read or write.

ALTER TABLE public.inspections
  ADD COLUMN IF NOT EXISTS narrative_summary_version text;

CREATE INDEX IF NOT EXISTS idx_inspections_narrative_summary_version
  ON public.inspections (narrative_summary_version)
  WHERE narrative_summary_version IS NOT NULL;

COMMENT ON COLUMN public.inspections.narrative_summary_version IS
  'generator_version of the draft promoted into narrative_summary. NULL for summaries written before 0097.';
