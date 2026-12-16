-- Loops delivery events (bounces, spam reports, unsubscribes), received by
-- /api/loops/webhook. A "sent" delivery only means Loops accepted the email;
-- a hard bounce means it never arrived (2026-12-16: a records email to a
-- mailbox that does not exist showed as sent).

create table if not exists public.email_events (
  webhook_id     text        primary key,
  event_name     text        not null,
  email          text,
  source_type    text,
  source_id      text,
  email_subject  text,
  event_time     timestamptz,
  received_at    timestamptz not null default now(),
  payload        jsonb       not null default '{}'::jsonb
);

create index if not exists email_events_email_idx
  on public.email_events (email, event_time desc);

alter table public.email_events enable row level security;

-- When Loops reported a hard bounce for this address.
alter table public.facility_watchers
  add column if not exists bounced_at timestamptz;

-- A delivery Loops accepted and the receiving server then rejected.
alter table public.customer_deliveries
  drop constraint if exists customer_deliveries_status_check;
alter table public.customer_deliveries
  add constraint customer_deliveries_status_check
  check (status in ('pending', 'sent', 'failed', 'skipped', 'bounced'));
