-- ============================================================
-- StarlynnCare Migration 0090 — Washington report review queue
--
-- Not applied. A reviewer confirms one visit per DSHS letter before
-- any inspection row is written. The follow-up letter is not a second
-- visit: the stored date, kind, and sections are the cited report.
-- inspection_type allows 'complaint' because a follow-up letter often
-- closes a complaint report.
-- ============================================================

CREATE TABLE public.wa_report_reviews (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  license text NOT NULL,
  source_url text NOT NULL,
  posted_month text,
  cohort text,
  queue_reason text,
  source_missing boolean NOT NULL DEFAULT false,

  loader_guess jsonb,

  agent_prefill_note text,
  agent_prefill jsonb,

  status text NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending', 'approved', 'skipped', 'needs_second_look')),

  inspection_date date,
  inspection_type text
    CHECK (
      inspection_type IS NULL
      OR inspection_type IN ('full', 'follow_up', 'complaint', 'consultation')
    ),
  cited_sections text[] NOT NULL DEFAULT '{}',
  citation_count integer,
  is_complaint boolean,
  back_in_compliance_date date,
  summary text,
  reviewer text,
  reviewer_note text,
  decided_at timestamptz,

  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),

  CONSTRAINT wa_report_reviews_license_key UNIQUE (license),
  CONSTRAINT wa_report_reviews_missing_only_skip CHECK (
    source_missing = false OR status <> 'approved'
  ),
  CONSTRAINT wa_report_reviews_complaint_flag CHECK (
    is_complaint IS NULL
    OR is_complaint = (inspection_type = 'complaint')
  )
);

COMMENT ON TABLE public.wa_report_reviews IS
  'Reviewer decisions for Washington DSHS letters. One approved row is the cited report, never a second row for the follow-up letter.';

COMMENT ON COLUMN public.wa_report_reviews.agent_prefill_note IS
  'Unverified machine reading of the PDF. The reviewer checks it against the file.';

COMMENT ON COLUMN public.wa_report_reviews.agent_prefill IS
  'Unverified machine reading: letter date, cited report date, kind, and sections.';

COMMENT ON COLUMN public.wa_report_reviews.inspection_type IS
  'Kind of the one visit this approval stores. complaint is allowed.';

COMMENT ON COLUMN public.wa_report_reviews.summary IS
  'Editable plain-language summary. Required before a row can be approved.';

COMMENT ON COLUMN public.wa_report_reviews.reviewer IS
  'Name of the person who approved the row. Required before approval.';

COMMENT ON COLUMN public.wa_report_reviews.status IS
  'needs_second_look cannot be approved until the status is changed.';

ALTER TABLE public.wa_report_reviews ENABLE ROW LEVEL SECURITY;

-- No policies. The service role bypasses RLS. The publishable key cannot read or write.
