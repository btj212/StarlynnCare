# California repeat citations, December 2026

Backs `/reports/california-rcfe-repeat-citations-2026`. Run read only on December 23, 2026. Corrected on
December 25, 2026 for findings the state issued twice (660 homes before, 656 after).

## Measure

A home counts once if the state cited it on two dates, no more than 12 months apart, under the same rule number.
The window is January 1, 2022 to December 23, 2026. The exact 12-month anniversary counts.

- Citations with the same complaint number, or identical finding text, count once, on the earliest date.
- A finding the state issued again in a corrected or replacement report counts once. See "Reissued findings".
- 2,599 citations with no rule number are left out.
- Homes are `state_code = 'CA' AND publishable`.

## Result

| Homes | Total | Cited twice within 12 months |
|---|---|---|
| All | 5,245 | 656 (12.5%) |
| 50 or more beds | 649 | 201 (31.0%) |
| Under 50 beds | 4,596 | 455 (9.9%) |

Median distinct inspection dates in the window: 17 at 50 or more beds, 5 under 50 beds.

On the May 2026 measure (same rule on three or more dates, all years) the figure is 292 of 5,245. It counts homes with one rule number on three or more distinct inspection dates.

## Query

One query returns every figure above and the rule ranking on the page.

```sql
with homes as (
  select id, beds, license_number from facilities where state_code = 'CA' and publishable
),
-- second issue of a finding already counted; see "Reissued findings"
reissued (license_number, code, dt) as (
  values ('565850141', '87355(E)(3)', date '2025-06-06'),
         ('198603885', '87507(G)(5)(A)', date '2026-06-19'),
         ('015601219', '87355(E)(2)', date '2023-01-19'),
         ('415600158', '87412(D)', date '2025-03-05'),
         ('197608029', '87303(A)', date '2026-05-12')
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
    and not exists (
      select 1 from reissued x
      where x.license_number = h.license_number
        and x.dt = i.inspection_date
        and x.code = upper(regexp_replace(d.code, '\s', '', 'g'))
    )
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

## Reissued findings

The first count was 660. Four homes were in it only because the state issued one finding twice:

| Home | Rule | First issue | Issued again | Why |
|---|---|---|---|---|
| Aegis Living Ventura | 87355(e)(3) | July 23, 2024 | June 6, 2025 | Citation revised after an appeal |
| Dignity First Assisted Living Facility, Glendora | 87507(g)(5)(A) | June 17, 2026 | June 19, 2026 | Both visits replace one May 8 report |
| Lake Merritt Care Home, Oakland | 87355(e)(2) | December 20, 2022 | January 19, 2023 | Reissued because the penalty was not generated correctly |
| Our House, San Mateo | 87412(d) | March 4, 2025 | March 5, 2025 | March 5 visit issued the March 4 citations |

The second report for each was opened on the state site on December 25, 2026.

Vista del Mar Senior Living in Long Beach was cited under 87303(a) on April 9 and May 12, 2026 for one cockroach
seen on April 9. It still counts under 87208(a) and 87411(a), so only the rule ranking moves, from 156 to 155.
This one rests on our stored report.

Reissues were found by searching every second report for reissue wording and by comparing the finding text of every
pair. Some stored reports are cut short or have no text, so another could remain.

A follow-up visit that finds the same problem still open is a second citation and stays in. Burbank Hills Comfort
Living (March 8 and 17, 2022) is one: the second visit found the physicians' orders still missing.

## Checks against the state site

60 of the first 660 homes were drawn at random, 30 with 50 or more beds and 30 smaller. Both reports were opened on the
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
