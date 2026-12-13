-- California Assisted Living Waiver (ALW) participation, from DHCS's published list.
--
-- DHCS publishes ALW participating facilities as open data (ArcGIS layer
-- "ALW Assisted Living Facilities", CHHS Open Data). Its `Number` is a
-- 10-digit provider ID, not the CDSS license number, so a row is matched to
-- a facility by street address and ZIP, then by name. Only a unique match is
-- published. scrapers/ca_alw_ingest.py loads the rows, calls
-- match_ca_alw(), and with --publish sets facilities.ca_alw_listed_as_of.

create table if not exists public.ca_alw_facilities (
  dhcs_number text primary key,
  legal_name text,
  business_name text,
  capacity integer,
  address text,
  address_2 text,
  city text,
  county text,
  zip text,
  phone text,
  latitude double precision,
  longitude double precision,
  facility_id uuid references public.facilities(id) on delete set null,
  match_method text check (match_method in ('address', 'address_name', 'address_publishable', 'name_city', 'ambiguous', 'none')),
  source_url text not null,
  source_edited_at timestamptz,
  fetched_at timestamptz not null default now()
);

alter table public.ca_alw_facilities enable row level security;

create index if not exists ca_alw_facilities_facility_id_idx on public.ca_alw_facilities (facility_id);

alter table public.facilities add column if not exists ca_alw_listed_as_of date;

comment on column public.facilities.ca_alw_listed_as_of is
  'Set when DHCS lists this California home as an Assisted Living Waiver participating facility. The date is the DHCS list''s last edit. Null when the home is not matched to the list.';

-- Street keys: the house number plus the street name, with punctuation,
-- unit designators, directions and suffixes removed. CDSS often drops the
-- suffix ("22427 Montgomery") where DHCS keeps it ("22427 MONTGOMERY AVE"),
-- so both reduce to "22427 MONTGOMERY". Null when there is no house number.
create or replace function public.ca_alw_street_key(street text)
returns text
language plpgsql
immutable
as $$
declare
  s text := upper(coalesce(street, ''));
  words text[];
  kept text[] := '{}';
  w text;
begin
  s := regexp_replace(s, '[^A-Z0-9]+', ' ', 'g');
  s := regexp_replace(s, '\m(STE|SUITE|UNIT|APT|APARTMENT|BLDG|SPC|SPACE)\M ?[A-Z0-9]*', ' ', 'g');
  words := string_to_array(btrim(regexp_replace(s, ' +', ' ', 'g')), ' ');
  if coalesce(array_length(words, 1), 0) < 2 or words[1] !~ '^[0-9]' then
    return null;
  end if;
  foreach w in array words[2:] loop
    if w not in ('N', 'S', 'E', 'W', 'NE', 'NW', 'SE', 'SW', 'NORTH', 'SOUTH', 'EAST', 'WEST',
                 'ST', 'STREET', 'AVE', 'AVENUE', 'DR', 'DRIVE', 'RD', 'ROAD', 'BLVD', 'BOULEVARD',
                 'LN', 'LANE', 'CT', 'COURT', 'PL', 'PLACE', 'CIR', 'CIRCLE', 'TER', 'TERRACE',
                 'PKWY', 'PARKWAY', 'HWY', 'HIGHWAY', 'WAY') then
      kept := kept || w;
    end if;
  end loop;
  -- A trailing single letter is a unit ("531 O'Hara Ave B").
  if array_length(kept, 1) > 1 and length(kept[array_length(kept, 1)]) = 1 then
    kept := kept[1:array_length(kept, 1) - 1];
  end if;
  if coalesce(array_length(kept, 1), 0) = 0 then
    return null;
  end if;
  return words[1] || ' ' || array_to_string(kept, '');
end;
$$;

create or replace function public.ca_alw_name_key(name text)
returns text
language sql
immutable
as $$
  select nullif(btrim(regexp_replace(regexp_replace(
    regexp_replace(upper(coalesce(name, '')), '[^A-Z0-9]+', ' ', 'g'),
    '\m(LLC|INC|CORP|CORPORATION|CO|LTD|LP|THE)\M', ' ', 'g'),
    ' +', ' ', 'g')), '');
$$;

-- Match every loaded row to at most one California facility. Writes only
-- ca_alw_facilities.facility_id and match_method; facilities are untouched
-- until the ingest script publishes.
create or replace function public.match_ca_alw()
returns table (match_kind text, row_count bigint)
language plpgsql
as $$
begin
  with alw as (
    select a.dhcs_number,
           public.ca_alw_street_key(a.address) as street_key,
           left(coalesce(a.zip, ''), 5) as zip5,
           public.ca_alw_name_key(a.business_name) as business_key,
           public.ca_alw_name_key(a.legal_name) as legal_key,
           upper(btrim(coalesce(a.city, ''))) as city_key
    from public.ca_alw_facilities a
  ),
  ca as (
    select f.id,
           f.publishable,
           public.ca_alw_street_key(f.street) as street_key,
           left(coalesce(f.zip, ''), 5) as zip5,
           public.ca_alw_name_key(f.name) as name_key,
           upper(btrim(coalesce(f.city, ''))) as city_key
    from public.facilities f
    where f.state_code = 'CA'
  ),
  by_address as (
    select alw.dhcs_number,
           count(*) as n,
           count(*) filter (where ca.name_key in (alw.business_key, alw.legal_key)) as n_named,
           count(*) filter (where ca.publishable) as n_publishable,
           (array_agg(ca.id))[1] as only_id,
           (array_agg(ca.id) filter (where ca.name_key in (alw.business_key, alw.legal_key)))[1] as named_id,
           (array_agg(ca.id) filter (where ca.publishable))[1] as publishable_id
    from alw
    join ca on ca.street_key = alw.street_key and ca.zip5 = alw.zip5
    where alw.street_key is not null and alw.zip5 <> ''
    group by alw.dhcs_number
  ),
  by_name as (
    select alw.dhcs_number, count(*) as n, (array_agg(ca.id))[1] as only_id
    from alw
    join ca on ca.name_key in (alw.business_key, alw.legal_key) and ca.city_key = alw.city_key
    where ca.name_key is not null
    group by alw.dhcs_number
  ),
  decided as (
    select alw.dhcs_number,
           case
             when ba.n = 1 then ba.only_id
             when ba.n > 1 and ba.n_named = 1 then ba.named_id
             when ba.n > 1 and ba.n_publishable = 1 then ba.publishable_id
             when ba.n is null and bn.n = 1 then bn.only_id
           end as facility_id,
           case
             when ba.n = 1 then 'address'
             when ba.n > 1 and ba.n_named = 1 then 'address_name'
             when ba.n > 1 and ba.n_publishable = 1 then 'address_publishable'
             when ba.n > 1 then 'ambiguous'
             when bn.n = 1 then 'name_city'
             when bn.n > 1 then 'ambiguous'
             else 'none'
           end as method
    from alw
    left join by_address ba on ba.dhcs_number = alw.dhcs_number
    left join by_name bn on bn.dhcs_number = alw.dhcs_number
  )
  update public.ca_alw_facilities t
     set facility_id = d.facility_id,
         match_method = d.method
    from decided d
   where d.dhcs_number = t.dhcs_number;

  return query
    select t.match_method, count(*)::bigint
    from public.ca_alw_facilities t
    group by t.match_method
    order by 2 desc;
end;
$$;
