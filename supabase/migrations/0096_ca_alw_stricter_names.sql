-- One shared word was too loose: "SILVER OAKS MEMORY CARE" agreed with
-- "Menlo Oaks Memory Care" and "GOLDEN LIFE MANOR" with "Golden Years Group",
-- different operators at the same address. Names now agree on the same name
-- key, the same letters without spaces, two shared distinctive words, or one
-- shared word when one name's distinctive words are all in the other
-- ("ANGELS CARE GUEST HOME" and "Angels Care Guest Home at Malinda").
-- "MEMORY", "FOR", "GROUP", "DBA", "RET" and "ALC" join the generic words.

create or replace function public.ca_alw_name_tokens(name text)
returns text[]
language sql
immutable
as $$
  select coalesce(array_agg(distinct t), '{}')
  from unnest(string_to_array(coalesce(public.ca_alw_name_key(replace(replace(name, '''', ''), '’', '')), ''), ' ')) t
  where length(t) > 1
    and t !~ '^[0-9]+$'
    and t not in ('HOME', 'HOMES', 'CARE', 'CARES', 'OF', 'AT', 'AND', 'FOR', 'SENIOR', 'SENIORS', 'SNR', 'LIVING',
                  'LIVIN', 'ASSISTED', 'RESIDENTIAL', 'RESD', 'RESIDENCE', 'RESIDENCES', 'BOARD', 'RCFE',
                  'ELDERLY', 'ELDER', 'FACILITY', 'CENTER', 'CNT', 'CNTR', 'GUEST', 'RETIREMENT', 'RET',
                  'COMMUNITY', 'MEMORY', 'GROUP', 'DBA', 'ALC',
                  'II', 'III', 'IV', 'VI', 'VII', 'VIII', 'IX', 'XI', 'XII')
$$;

create or replace function public.ca_alw_names_agree(business_name text, legal_name text, facility_name text)
returns boolean
language sql
immutable
as $$
  with t as (
    select public.ca_alw_name_tokens(facility_name) as ours,
           public.ca_alw_name_tokens(business_name) as biz,
           public.ca_alw_name_tokens(legal_name) as legal
  )
  select coalesce(
    public.ca_alw_name_key(facility_name) in (public.ca_alw_name_key(business_name), public.ca_alw_name_key(legal_name))
    or replace(public.ca_alw_name_key(replace(facility_name, '''', '')), ' ', '')
       in (replace(public.ca_alw_name_key(replace(business_name, '''', '')), ' ', ''),
           replace(public.ca_alw_name_key(replace(legal_name, '''', '')), ' ', ''))
    or exists (
      select 1 from t cross join lateral (values (t.biz), (t.legal)) as v(theirs)
      where cardinality(t.ours) > 0 and cardinality(theirs) > 0
        and (
          (select count(*) from unnest(t.ours) w where w = any(theirs)) >= 2
          or ((t.ours && theirs) and (t.ours <@ theirs or theirs <@ t.ours))
        )
    ),
    false)
  from t
$$;
