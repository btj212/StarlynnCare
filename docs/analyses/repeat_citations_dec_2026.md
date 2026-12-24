# California repeat citations, December 2026

Backs `/reports/california-rcfe-repeat-citations-2026`. Run read only on December 23, 2026.

## Measure

A home counts once if the state cited it on two dates, no more than 12 months apart, under the same rule number.
The window is January 1, 2022 to December 23, 2026. The exact 12-month anniversary counts.

- Citations with the same complaint number, or identical finding text, count once, on the earliest date.
- 2,608 citations with no rule number are left out.
- Homes are `state_code = 'CA' AND publishable`.

## Result

| Homes | Total | Cited twice within 12 months |
|---|---|---|
| All | 5,245 | 660 (12.6%) |
| 50 or more beds | 649 | 202 (31.1%) |
| Under 50 beds | 4,596 | 458 (10.0%) |

Median distinct inspection dates in the window: 17 at 50 or more beds, 5 at 6 beds or fewer.

On the May 2026 measure (same rule on three or more dates, all years) the figure is 291 of 5,245.

## Query

```sql
with b as (
  select f.id fid, f.beds, i.inspection_date dt,
         upper(regexp_replace(d.code, '\s', '', 'g')) code,
         coalesce(i.complaint_id, md5(coalesce(d.inspector_narrative, d.id::text))) k,
         md5(coalesce(d.inspector_narrative, d.id::text)) tk
  from deficiencies d
  join inspections i on i.id = d.inspection_id
  join facilities f on f.id = i.facility_id
  where f.state_code = 'CA' and f.publishable
    and i.inspection_date between '2022-01-01' and '2026-12-23'
    and coalesce(d.code, '') <> ''
),
c1 as (select distinct on (fid, code, k) * from b order by fid, code, k, dt),
c2 as (select distinct on (fid, code, tk) * from c1 order by fid, code, tk, dt),
dd as (select distinct fid, beds, code, dt from c2),
l as (select *, lag(dt) over (partition by fid, code order by dt) p from dd)
select count(distinct fid) homes,
       count(distinct fid) filter (where beds >= 50) large_homes
from l
where p is not null and dt <= p + interval '12 months';
```

## Checks against the state site

60 of the 660 homes were drawn at random, 30 with 50 or more beds and 30 smaller. Both reports were opened on the
state licensing site for each. All 60 had a pair that held. For two homes the first pair failed (one citation
dismissed, one report replaced) and another pair held.

Every counted citation for the four homes named on the page was opened on the state site.

## Limits

- 20 of 58 counties. Santa Clara has no San Jose homes. Placer has one home.
- Our records do not show dismissed citations or open appeals.
- The second citation can cover an event before the first, or one problem that stayed open.
