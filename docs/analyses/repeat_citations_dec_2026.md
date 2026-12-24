# California repeat citations, December 2026

Backs `/reports/california-rcfe-repeat-citations-2026`. Run read only on December 23, 2026.

## Measure

A home counts once if the state cited it on two dates, no more than 12 months apart, under the same rule number.
The window is January 1, 2022 to December 23, 2026. The exact 12-month anniversary counts.

- Citations with the same complaint number, or identical finding text, count once, on the earliest date.
- 2,599 citations with no rule number are left out.
- Homes are `state_code = 'CA' AND publishable`.

## Result

| Homes | Total | Cited twice within 12 months |
|---|---|---|
| All | 5,245 | 660 (12.6%) |
| 50 or more beds | 649 | 202 (31.1%) |
| Under 50 beds | 4,596 | 458 (10.0%) |

Median distinct inspection dates in the window: 17 at 50 or more beds, 5 under 50 beds.

On the May 2026 measure (same rule on three or more dates, all years) the figure is 292 of 5,245. It counts homes with one rule number on three or more distinct inspection dates.

## Query

One query returns every figure above and the rule ranking on the page.

```sql
with homes as (
  select id, beds from facilities where state_code = 'CA' and publishable
),
b as (
  select h.id fid, i.inspection_date dt,
         upper(regexp_replace(d.code, '\s', '', 'g')) code,
         coalesce(i.complaint_id, md5(coalesce(d.inspector_narrative, d.id::text))) k,
         md5(coalesce(d.inspector_narrative, d.id::text)) tk
  from deficiencies d
  join inspections i on i.id = d.inspection_id
  join homes h on h.id = i.facility_id
  where i.inspection_date between '2022-01-01' and '2026-12-23'
    and coalesce(trim(d.code), '') <> ''
    -- same exclusions as src/lib/facility/countableCitation.ts
    and upper(trim(d.code)) not in ('C0010', 'M9999')
    and upper(trim(d.code)) !~ '^[A-Z]0000$'
),
c1 as (select distinct on (fid, code, k) * from b order by fid, code, k, dt),
c2 as (select distinct on (fid, code, tk) * from c1 order by fid, code, tk, dt),
dd as (select distinct fid, code, dt from c2),
l as (select *, lag(dt) over (partition by fid, code order by dt) p from dd),
r as (select distinct fid, code from l where p is not null and dt <= p + interval '12 months'),
cited as (select distinct fid from r),
v as (
  select h.id, h.beds, count(distinct i.inspection_date) n
  from homes h
  join inspections i on i.facility_id = h.id
   and i.inspection_date between '2022-01-01' and '2026-12-23'
  group by 1, 2
)
select count(*) homes,
       count(*) filter (where beds >= 50) homes_50_plus,
       count(*) filter (where beds < 50 or beds is null) homes_under_50,
       count(cited.fid) cited_twice,
       count(cited.fid) filter (where beds >= 50) cited_twice_50_plus,
       count(cited.fid) filter (where beds < 50 or beds is null) cited_twice_under_50,
       (select percentile_cont(0.5) within group (order by n) from v where beds >= 50) median_dates_50_plus,
       (select percentile_cont(0.5) within group (order by n) from v where beds < 50 or beds is null) median_dates_under_50,
       (select json_agg(t) from (
          select code, count(*) homes from r group by 1 order by 2 desc limit 5) t) top_rules
from homes
left join cited on cited.fid = homes.id;
```

The comment and header row exclusions remove nothing here. California has no such rows in the window.

## Checks against the state site

60 of the 660 homes were drawn at random, 30 with 50 or more beds and 30 smaller. Both reports were opened on the
state licensing site for each. All 60 had a pair that held. For two homes the first pair failed (one citation
dismissed, one report replaced) and another pair held.

Every counted citation for the four homes named on the page was opened on the state site.

## Limits

- 22 of 58 counties, by address. License number prefixes give 20: they put El Centro (Imperial), Loma Linda
  (San Bernardino) and five of the six Placer homes under a neighboring county.
- No homes in San Jose or Concord.
- Cogir of Belmont also has an amended July 12, 2024 report listing 87465(a)(4). Its allegations are marked
  unfounded, so the page does not count it.
- Our records do not show dismissed citations or open appeals.
- The second citation can cover an event before the first, or one problem that stayed open.
