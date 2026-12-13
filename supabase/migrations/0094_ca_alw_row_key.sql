-- DHCS's ALW `Number` is the operator's provider ID, shared by every home that
-- operator runs (84 numbers cover 261 of the 1,224 rows), so it cannot key a
-- row. Key each row by provider number, address and ZIP instead. The table is
-- empty when this runs (0093 created it; nothing has loaded yet).

alter table public.ca_alw_facilities drop constraint if exists ca_alw_facilities_pkey;
alter table public.ca_alw_facilities add column if not exists row_key text not null;
alter table public.ca_alw_facilities add primary key (row_key);
create index if not exists ca_alw_facilities_dhcs_number_idx on public.ca_alw_facilities (dhcs_number);

create or replace function public.match_ca_alw()
returns table (match_kind text, row_count bigint)
language plpgsql
as $$
begin
  with alw as (
    select a.row_key,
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
    select alw.row_key,
           count(*) as n,
           count(*) filter (where ca.name_key in (alw.business_key, alw.legal_key)) as n_named,
           count(*) filter (where ca.publishable) as n_publishable,
           (array_agg(ca.id))[1] as only_id,
           (array_agg(ca.id) filter (where ca.name_key in (alw.business_key, alw.legal_key)))[1] as named_id,
           (array_agg(ca.id) filter (where ca.publishable))[1] as publishable_id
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
