-- An address match alone can badge the wrong operator. DHCS lists ALW
-- participation by provider, and a home that changed hands keeps its
-- address: the first load matched "GRACIOUS CARE HOME 2" to the address of
-- the current licensee "Care Phoebe". A row now publishes only when the
-- names agree: the same name key, the same letters without spaces
-- ("APPLERIDGE" and "Apple Ridge"), or a shared distinctive word ("BROADVIEW
-- RESD CARE CNT" and "Broadview Residential Care Center"). An address match
-- whose names disagree is recorded as address_name_mismatch and never shown.

alter table public.ca_alw_facilities drop constraint if exists ca_alw_facilities_match_method_check;
alter table public.ca_alw_facilities add constraint ca_alw_facilities_match_method_check
  check (match_method in ('address', 'address_name', 'address_publishable', 'address_name_mismatch',
                          'name_city', 'ambiguous', 'none'));

-- Distinctive words of a name: apostrophes dropped ("Queen's" = "QUEENS"),
-- then generic care words, numbers, roman numerals and single letters removed.
create or replace function public.ca_alw_name_tokens(name text)
returns text[]
language sql
immutable
as $$
  select coalesce(array_agg(t), '{}')
  from unnest(string_to_array(coalesce(public.ca_alw_name_key(replace(replace(name, '''', ''), '’', '')), ''), ' ')) t
  where length(t) > 1
    and t !~ '^[0-9]+$'
    and t not in ('HOME', 'HOMES', 'CARE', 'CARES', 'OF', 'AT', 'AND', 'SENIOR', 'SENIORS', 'SNR', 'LIVING',
                  'LIVIN', 'ASSISTED', 'RESIDENTIAL', 'RESD', 'RESIDENCE', 'RESIDENCES', 'BOARD', 'RCFE',
                  'ELDERLY', 'ELDER', 'FACILITY', 'CENTER', 'CNT', 'CNTR', 'GUEST', 'RETIREMENT', 'COMMUNITY',
                  'II', 'III', 'IV', 'VI', 'VII', 'VIII', 'IX', 'XI', 'XII')
$$;

create or replace function public.ca_alw_names_agree(business_name text, legal_name text, facility_name text)
returns boolean
language sql
immutable
as $$
  select coalesce(
    public.ca_alw_name_key(facility_name) in (public.ca_alw_name_key(business_name), public.ca_alw_name_key(legal_name))
    or replace(public.ca_alw_name_key(replace(facility_name, '''', '')), ' ', '')
       in (replace(public.ca_alw_name_key(replace(business_name, '''', '')), ' ', ''),
           replace(public.ca_alw_name_key(replace(legal_name, '''', '')), ' ', ''))
    or public.ca_alw_name_tokens(facility_name)
       && (public.ca_alw_name_tokens(business_name) || public.ca_alw_name_tokens(legal_name)),
    false)
$$;

create or replace function public.match_ca_alw()
returns table (match_kind text, row_count bigint)
language plpgsql
as $$
begin
  with alw as (
    select a.row_key, a.business_name, a.legal_name,
           public.ca_alw_street_key(a.address) as street_key,
           left(coalesce(a.zip, ''), 5) as zip5,
           public.ca_alw_name_key(a.business_name) as business_key,
           public.ca_alw_name_key(a.legal_name) as legal_key,
           upper(btrim(coalesce(a.city, ''))) as city_key
    from public.ca_alw_facilities a
  ),
  ca as (
    select f.id,
           f.name,
           f.publishable,
           public.ca_alw_street_key(f.street) as street_key,
           left(coalesce(f.zip, ''), 5) as zip5,
           public.ca_alw_name_key(f.name) as name_key,
           upper(btrim(coalesce(f.city, ''))) as city_key
    from public.facilities f
    where f.state_code = 'CA'
  ),
  by_address as (
    select alw.row_key,
           count(*) as n,
           count(*) filter (where public.ca_alw_names_agree(alw.business_name, alw.legal_name, ca.name)) as n_agree,
           count(*) filter (where ca.publishable and public.ca_alw_names_agree(alw.business_name, alw.legal_name, ca.name)) as n_agree_publishable,
           (array_agg(ca.id) filter (where public.ca_alw_names_agree(alw.business_name, alw.legal_name, ca.name)))[1] as agree_id,
           (array_agg(ca.id) filter (where ca.publishable and public.ca_alw_names_agree(alw.business_name, alw.legal_name, ca.name)))[1] as agree_publishable_id
    from alw
    join ca on ca.street_key = alw.street_key and ca.zip5 = alw.zip5
    where alw.street_key is not null and alw.zip5 <> ''
    group by alw.row_key
  ),
  by_name as (
    select alw.row_key, count(*) as n, (array_agg(ca.id))[1] as only_id
    from alw
    join ca on ca.name_key in (alw.business_key, alw.legal_key) and ca.city_key = alw.city_key
    where ca.name_key is not null
    group by alw.row_key
  ),
  decided as (
    select alw.row_key,
           case
             when ba.n_agree = 1 then ba.agree_id
             when ba.n_agree > 1 and ba.n_agree_publishable = 1 then ba.agree_publishable_id
             when ba.n is null and bn.n = 1 then bn.only_id
           end as facility_id,
           case
             when ba.n_agree = 1 then 'address_name'
             when ba.n_agree > 1 and ba.n_agree_publishable = 1 then 'address_publishable'
             when ba.n_agree > 1 then 'ambiguous'
             when ba.n >= 1 then 'address_name_mismatch'
             when bn.n = 1 then 'name_city'
             when bn.n > 1 then 'ambiguous'
             else 'none'
           end as method
    from alw
    left join by_address ba on ba.row_key = alw.row_key
    left join by_name bn on bn.row_key = alw.row_key
  )
  update public.ca_alw_facilities t
     set facility_id = d.facility_id,
         match_method = d.method
    from decided d
   where d.row_key = t.row_key;

  return query
    select t.match_method, count(*)::bigint
    from public.ca_alw_facilities t
    group by t.match_method
    order by 2 desc;
end;
$$;
