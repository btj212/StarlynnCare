# City hubs count every listed home

Rebased onto `main` after #294 (`0365f8a`) and #295 (`3ad221b`). Those pulls stay in place: a failed read stays degraded, Texas still withholds an unpublished citation window, and grade, percentile, rank, and commission claims that #295 removed stay removed. This branch only relabels city counts.

Every home count in this document is a TEST FIXTURE. Portland 334/17, Oakland 26/10, Denver 40/6, Houston 40/12, Chicago 40/9, Joplin 8/3, St. Paul 20/4, Provo 9/2, Erie 8, Duluth 12/4, Mesa 145, Seattle 30, San Diego 164/23, Fresno 8, Mount Pocono Borough 12, and Upper Providence Township 128 are literals in `scripts/test_city_hub.ts`. None of them is a live city count, a sitemap count, or a database count.

| Example | Listed | Memory care | Where the numbers are |
| --- | --- | --- | --- |
| Houston, TX | 40 | 12 | `scripts/test_city_hub.ts:842` (`cityHubTitle(houston, 40, { memoryCareCount: 12 })`), `:845` and `:850` (meta and lede), `:1044` (SERP sample) |
| Chicago, IL | 40 | 9 | `scripts/test_city_hub.ts:822`, `:1047`, `:1094`, and the Illinois FAQ fixture at `:1228` |
| Denver, CO | 40 | 6 | `scripts/test_city_hub.ts:796` and `:1046`. The 6 is the memory-care argument. The H1 prints 40. |

`city()` at `scripts/test_city_hub.ts:185` only builds a `Region`. It does not read a count. A search of the repo finds no Houston `40` in a generated JSON, sitemap, or count cache. `src/lib/content/cityIntros.ts:135` is prose about Houston. It is not a count.

The same test file supplies the other H1 samples the same way (Oakland 26/10 at `:800`, Portland 334/17 at `:805`, Joplin 8/3, St. Paul 20/4, Provo 9/2). Those are fixture values too.

## Publishable set

No path that feeds a city page's list, counts, title, lede, H1, ItemList, FAQ, or sitemap selects a home with `publishable` other than true. Nothing was changed for this check.

| Surface | Filter |
| --- | --- |
| City and county list | `src/app/[state]/[city]/page.tsx:237-242` `.eq("publishable", true)` and `city_slug` in the region. PA and WA override rows use the same flag at `:270` and `:286`. |
| Listed count, H1, lede, title body | `page.tsx:541-556`. `homesForCityIndex` (`src/lib/facility/hubPreview.ts:28-37`) calls `facilityListedOnHub`, which returns true (`src/lib/quality/gate.ts:717-726`) and does not add rows. `quoteHomesOnPage` only collapses same-name Pennsylvania rows. |
| Metadata title and meta | `loadRegionHubSummary` (`src/lib/regionsHubCount.ts:91-95`, PA `:135`, WA `:151`) uses `.eq("publishable", true)`. `memoryCareCount` is that set after the quote (`:291-300`). The page assigns it at `page.tsx:155-162`. |
| ItemList | `page.tsx:797` maps `listedHomes`. `numberOfItems` is that array's length (`src/lib/seo/schema.ts:560` and `:585`). The second list (`page.tsx:904-910`) is the non-memory-care slice of the same listed homes. |
| FAQ counts | `page.tsx:857-863` passes `listedCount` and `memoryCareCount` from that list. |
| Sitemap city hubs | `src/lib/sitemap/buildSitemapEntries.ts:316-321` `.eq("publishable", true)`. Facility URLs at `:428-431` use the same flag. There is no `generateStaticParams` under `src/app`. |
| Unknown city slug | `src/lib/resolveListingRegion.ts:57-63` requires a publishable row before it builds a region. A resolved region with zero publishable homes 404s at `page.tsx:158`. |
| County rollup | Same facilities query. A county keeps every publishable row whose `city_slug` is in `region.citySlugs` (`page.tsx:293-296`). |
| Neighborhood names | `src/lib/city-hub/areas.ts:197-212` labels ZIPs already on the listed homes. It does not query facilities. |
| Nearby-city counts | `src/lib/facility/stateCityCounts.ts:33-37` `.eq("publishable", true)`, then an hour memory of those rows (`:12-13`, `:139-144`). |
| Hub differentiator block | `region_hub_stats` filters `publishable = true` (`supabase/migrations/0056_region_hub_stats_add_city_slug.sql:43`, `:51`, `:148`). It does not supply the H1. |
| Texas | The page query is the same `.eq("publishable", true)`. `eligibleUnderNewGate` returns the stored flag for Texas (`src/lib/facility/peerCohort.ts:214`). `publishable_from_signals` does the same (`scrapers/recompute_publishable.py:506-507`), and the recompute CASE is `WHEN state_code = 'TX' THEN publishable` (`:788`). A home with `publishable` false is not selected. |

## Commits

1. `72d1a36` Count every listed home in city hub titles, metas, and ledes.
2. `47f92d8` Stop city hub copy from counting a subset or reassuring from zero.
3. `959122a` Name Colorado hubs as licensed homes and narrow the Arizona footnote.
4. `e02fcca` Count listed homes in every city H1. The sample counts in that report are the fixtures above.
5. `f201f92` Name every city list as licensed homes.
6. `b8cff2a` Call the full city list licensed homes.
7. `526f409` Describe the city list as every publishable licensed home, and print the Minnesota ALDC clause only when the count is above zero.
8. `89e2337` The Houston intro shows HHSC Alzheimer Certification as a per-home label, and Pennsylvania titles drop the Memory Care candidate.
9. `673a9e3` City and county intros that gave a credential to every listed home now say the credential is shown on a home's record when that home holds one.
10. `0b24155` The Alameda County intro drops the capacity comparison. Memory care stays a per-home label. No count was added.
11. A city-page count of every listed home is labeled licensed homes. The memory-care number stays the smaller count, in the lede, and only when it is above zero. The SHAs above are the pre-rebase commits. The pull request head is the rebased branch.

## Old and new public strings

Base is `2e56c6e`. New is this commit. `{n}` is the listed count. `{mc}` is the memory-care count. A clause that names a zero count is omitted.

### Titles

| State | Old | New |
| --- | --- | --- |
| AZ | `{City}, AZ: {n} Directed Care Homes — Inspection Records` | `{City}, AZ: {n} Licensed Homes — Inspection Records` |
| CA, when mc > 0 | `{City} Memory Care: CA Inspection Records for {mc} Homes` | `{City}, CA: Inspection Records for {n} Homes ({mc} Memory Care)` when that fits in 60 characters, otherwise `{City}, CA: Inspection Records for {n} Licensed Homes` |
| MN | `{City} Memory Care: MDH Records for {aldc} Dementia Care Homes` | `{City}, MN: Inspection Records for {n} Homes ({mc} Memory Care)`, with `{n}` in every shorter candidate |
| MO, when mc > 0 | `{City} Memory Care: MO Inspection Records for {mc} Homes` | `{City}, MO: Inspection Records for {n} Homes ({mc} Memory Care)` |
| OR, when mc > 0 | `{City} Memory Care: Oregon Inspection Records for {mc} Homes` | `{City}, OR: Inspection Records for {n} Homes ({mc} Memory Care)` |
| CO, IL, UT, and the default, when mc > 0 | `{City}, {ST}: {mc} Memory Care Homes — Inspection Records` | `{City}, {ST}: Inspection Records for {n} Homes ({mc} Memory Care)` |
| Any of those, when mc = 0 | The licensed-homes candidate that already used `{n}` | `{City}, {ST}: Inspection Records for {n} Licensed Homes` |
| WA | Already led with `{n}` | Unchanged candidates. |
| PA | `{City}, PA: {n} Homes and Their Inspection Records`, then `{City} Memory Care: Inspection Records for {n} Homes`, then `{City}, PA: {n} Homes — Inspection Records` | The Memory Care candidate is removed. Candidates, first that fits in 60 characters: `{City}, PA: {n} Homes and Their Inspection Records`; `{City}, PA: Inspection Records for {n} Licensed Homes`; `{City}, PA: {n} Homes — Inspection Records`; `{City}, PA: {n} Homes`. |

Arizona, Washington, Pennsylvania, and Texas titles do not add a memory-care parenthetical.

### Metas

| State | Old | New |
| --- | --- | --- |
| AZ | `Compare {mc} Directed Care homes in {city}…` and it printed a zero citation count | `Compare {n} licensed homes in {city} by Arizona inspection record.` A citation or serious-citation clause is included only when that count is above zero. |
| WA | `Compare {mc} {city} assisted living and adult family homes that serve people with dementia…` | `Compare {n} licensed homes in {city}, using {regulator} inspection records.` |
| PA | `Compare {n} {city}-area personal care and assisted living homes…` | `Compare {n} licensed homes in {city} by PA DHS inspection record.` |
| TX | `{mc} Alzheimer-certified assisted living facilities in {city}.` | `{n} licensed homes in {city}. HHSC inspection records.` |
| CA | `{typeA} of {mc} {city} memory care homes got a Type A citation…` or `{withCitation} of {mc} {city} memory care homes have a CDSS citation…` | `{n} licensed homes in {city}` plus `, including {mc} with memory care` when mc > 0. The Type A or citation sentence is included only when that count is above zero. |
| MN | `Compare {city} assisted living with dementia care… {clean} of {mc} homes have no finding on file.` | `Compare {n} {city} assisted living homes` plus the including clause when mc > 0. The no-finding sentence is gone. |
| MO | `{withCitation} of {mc} {city} memory care homes have a Missouri DHSS citation…` | `{n} licensed homes in {city}` plus the including clause when mc > 0. The citation sentence is included only when the count is above zero. |
| OR | `Every {city} memory care endorsed home here has an Oregon DHS citation…` or `{withCitation} of {mc} {city} memory care endorsed homes…` | `{n} licensed homes in {city}` plus the including clause when mc > 0. The citation sentence names homes with memory care and is included only when the count is above zero. |
| Default, including CO, IL, UT | `{n} {hubNoun}…` and, at zero citations, `Includes the citation history we hold.` | Same shape, with the including clause when mc > 0. The zero-citation fallback sentence stays. |

When `memoryCareCount` is 0 and the listed count is above 0, every state uses: `Compare {n} licensed homes in {city} by {regulator} inspection record. No referral fees.`

### Lede and H1

| Piece | Old | New |
| --- | --- | --- |
| Lede | The page's older count sentence | `{n} licensed homes, including {mc} with memory care on record. Every citation comes from {regulator} primary data. No referral fees.` The including clause is omitted when mc is 0, and it is omitted for AZ, WA, PA, and TX. |
| H1, CA | `Memory care in {city}: California inspection records, home by home` | `Licensed homes in {city}, CA: state inspection records for {n} homes` |
| H1, MN | `Memory care in {city}: Minnesota dementia care licenses and inspection records` | `Licensed homes in {city}, MN: state inspection records for {n} homes` |
| H1, MO | `Memory care in {city}, MO: Missouri inspection records, home by home` | `Licensed homes in {city}, MO: state inspection records for {n} homes` |
| H1, OR | `Memory care in {city}, OR: endorsed homes and their Oregon DHS records` | `Licensed homes in {city}, OR: state inspection records for {n} homes` |
| H1, other states | `{topic} in {city}, {ST}: state inspection records for {mc} homes` | `Licensed homes in {city}, {ST}: state inspection records for {n} homes` |

Fixture H1s, with the numbers from the test file, not from the database:

| City | TEST FIXTURE n / mc | H1 |
| --- | --- | --- |
| Oakland | 26 / 10 | Licensed homes in Oakland, CA: state inspection records for 26 homes |
| Portland | 334 / 17 | Licensed homes in Portland, OR: state inspection records for 334 homes |
| Denver | 40 / 6 | Licensed homes in Denver, CO: state inspection records for 40 homes |
| Joplin | 8 / 3 | Licensed homes in Joplin, MO: state inspection records for 8 homes |
| St. Paul | 20 / 4 | Licensed homes in St. Paul, MN: state inspection records for 20 homes |
| Chicago | 40 / 9 | Licensed homes in Chicago, IL: state inspection records for 40 homes |
| Provo | 9 / 2 | Licensed homes in Provo, UT: state inspection records for 9 homes |
| Houston | 40 / 12 | Licensed homes in Houston, TX: state inspection records for 40 homes |

### Whole-list nouns

`hubNoun`, `h1Topic`, and `collectionName` are licensed homes for every covered state. `facilityNoun` is `licensed home` for every state. `memoryCareNoun` keeps the old specialty noun for a memory-care subset.

| State | Old hubNoun / h1Topic / collection | New |
| --- | --- | --- |
| AZ | Directed Care homes / Directed Care homes / `Directed Care homes in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| WA | homes that serve people with dementia / Homes that serve people with dementia / `Dementia care homes in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| PA | personal care and assisted living homes / Personal care and assisted living / `Personal care and assisted living in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| TX | Alzheimer-certified assisted living facilities / Alzheimer-certified assisted living / `Alzheimer-certified assisted living in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| CO | memory care facilities / Memory care / `Memory care in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| OR | memory care endorsed homes / Memory care / `Memory care in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| MN | assisted living homes (unchanged) / Memory care / `Memory care in {city}` | assisted living homes / Licensed homes / `Licensed homes in {city}` |
| MO | DHSS-licensed assisted living and residential care homes / Memory care / `Memory care in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |
| CA and the IL/UT default | licensed memory care facilities / Memory care / `Memory care in {city}` | licensed homes / Licensed homes / `Licensed homes in {city}` |

City browse titles follow `hubNoun`. Arizona no longer says `Directed Care homes in {city}`. Washington no longer says `Dementia care homes in {city}`. The other states no longer say `Memory care facilities in {city}`.

Peer labels: Arizona, Washington, Texas, Colorado, Oregon, Missouri, California, Illinois, and Utah say `{State} licensed homes`. Pennsylvania stays `Pennsylvania personal care and assisted living`. Minnesota stays `Minnesota assisted living`. The memory-care cohort sentence in `peerCohort.ts` is unchanged.

### Profile noun, only when that home's credential is recorded

| Case | Old | New |
| --- | --- | --- |
| Arizona, Directed Care recorded | Directed Care licensed home | Directed Care licensed home |
| Arizona, no recorded Directed Care | Could still say Directed Care licensed home when the level was missing | licensed home |
| Washington, basis recorded | licensed home that may serve residents with dementia | same |
| Washington, basis not recorded | licensed home that may serve residents with dementia | licensed home |
| Pennsylvania, basis recorded | licensed personal care or assisted living home | licensed memory care home |
| Pennsylvania, basis not recorded | licensed personal care or assisted living home | licensed home |
| Texas and the other states, basis recorded | licensed memory care home | licensed memory care home |
| Texas, basis not recorded | state-licensed assisted living facility | state-licensed assisted living facility |

### Explainers, FAQs, and direct answers changed in commit 7

| Place | Old | New |
| --- | --- | --- |
| Oregon `licenseExplainer` (`careSetting.ts`) | Oregon homes here hold a DHS Memory Care Endorsement under ORS 443.886. Most are licensed as residential care facilities (RCF); some are assisted living (ALF) or nursing facilities (NF). | This page lists every publishable licensed home. A DHS Memory Care Endorsement under ORS 443.886 is shown on a home's record when that home holds one. |
| Illinois and Utah `licenseExplainer` | Homes here are listed from the state license file for dementia care. | This page lists every publishable licensed home. A dementia-care label is shown on a home's record when the state file has one for that home. |
| Illinois city cost FAQ | Memory care in {city} typically runs {formatCostRange("IL","city")} for an IDPH-regulated ALE or Shared Housing Establishment with dementia-specific programming. | Assisted living in {city} typically runs {formatCostRange("IL","city")} for an IDPH-licensed Assisted Living Establishment. Rates vary by room type and care level. A home with a dementia-care label on its record is priced for that label. |
| Illinois county cost FAQ | Memory care across {city} typically runs {formatCostRange("IL","county")} for an IDPH-licensed Assisted Living Establishment with a confirmed dementia or memory care focus. Rates vary by room type and care level. | Assisted living across {city} typically runs {formatCostRange("IL","county")} for an IDPH-licensed Assisted Living Establishment. Rates vary by room type and care level. A home with a dementia-care label on its record is priced for that label. |

The Illinois figures are still `formatCostRange`. City is `$4,500–$8,500/month`. County is `$4,000–$9,000/month` (`src/lib/content/stateCostBands.ts:72-77` and `:113`). No new number was written.

| Place | Old | New |
| --- | --- | --- |
| California license FAQ | The facilities here are CDSS-licensed Residential Care Facilities for the Elderly (RCFEs)… Some facilities here are skilled nursing facilities (SNFs)… | This page lists every publishable licensed home. A newly published California home holds an RCFE, RCFE-CCRC, or Residential Care Elderly license, or it is a nursing home. Memory care is a label on a home's record when CDSS has a dementia-care disclosure for that home. |
| California RCFE-vs-nursing FAQ | Included `Most California memory care indexed here lives in RCFEs.` | That sentence is removed. The RCFE and nursing definitions stay. |
| Oregon citation sentence | `{k} endorsed homes on this page have at least one citation on file` | `{k} homes on this page have at least one citation on file`, and the sentence is omitted when the count is 0 |
| Minnesota direct answer and ALDC FAQ | Always `{aldc} of the {n} {city} homes on this page hold that license.` | That clause is printed only when `aldc` is above 0 |

Illinois license FAQ, from commit 6: `StarlynnCare indexes only facilities with a confirmed memory care or dementia focus` became `StarlynnCare lists every licensed home we hold records for.` When the page passes a memory-care count above zero, it adds `{n} licensed homes are on this page, including {mc} with memory care on record.` At zero it adds `{n} licensed homes are on this page.`

Arizona direct answer: `Arizona lists {n} Directed Care homes` became `Arizona lists {n} licensed homes`. The 12-month sentence is included only when a visit, citation, or serious-citation count is above zero. The Arizona FAQ no longer says `{n} {city} Directed Care homes` with a citation clause at zero.

FAQ `indexedNoun` is `licensed homes` in every state. The deficiency sentence is the count sentence only when the deficiency count is above zero. At zero it says `StarlynnCare lists {n} licensed homes in {city}.`

Arizona price FAQ: `Listed prices for Directed Care homes` became `Listed prices for licensed homes`. The dollar bands are still `formatCostRange`.

Excluded-homes footnote, exact text: `Licensed homes left off this list under the listing rules. An inspection may be missing from the records we hold. Some Arizona homes of 10 beds or fewer stay off this list under the listing rules.`

Oregon Consumer Summary Statement: `It is not an inspection grade.` became `It is the operator's statement, not a state inspection finding.`

Letter-grade disclaimer that stays: `StarlynnCare does not publish letter grades.`

## Zero used as reassurance, removed

| Old sentence | What happens now |
| --- | --- |
| Minnesota meta: `{clean} of {mc} homes have no finding on file` | Removed |
| Minnesota answer: `none has a finding dated in the last 12 months` | The 12-month sentence is omitted at zero |
| Minnesota answer: `A clean record can also mean few visits` | Removed. The date sentence stays: `Check each home's last inspection date.` |
| Arizona answer and meta printing `0` visits, citations, or serious citations | Those clauses are omitted at zero |
| Pennsylvania: `{withCitation} of {n} listed homes have at least one citation` when the count is 0 | Omitted at zero |
| California, Missouri, Oregon, and the default answer printing `0` citations | Omitted at zero |
| California Type A FAQ printing `0` homes | The count clause is omitted at zero |
| Glance stat `none on listed homes` | The serious-citation stat is omitted at zero |
| Oregon glance label `no severity grade in our data` | `severity is not in the records we hold`. A zero 12-month count prints an em dash, not `0`. |
| Arizona footnote that small homes have no citations | Replaced by the footnote sentence above |
| `StarlynnCare does not assign a single letter grade` plus the four-signal score sentence | `StarlynnCare does not publish letter grades.` |

Texas copy still must not say `0 citations`, `no citations`, or `clean record`.

## List composition, from code

The city page loads `publishable = true` for the state and city slugs (`page.tsx:238-242`). It does not filter on license type. `facilityListedOnHub` returns true, so every row that query returns stays on the list.

California is not RCFE-only.

- Allowlist names: `RCFE`, `RCFE-CCRC`, `RESIDENTIAL CARE ELDERLY` (`src/lib/facility/productionAllowList.ts:25`, `scrapers/recompute_publishable.py:224`).
- Elder match: license uppercase equals `RESIDENTIAL CARE ELDERLY` or starts with `RCFE` (`productionAllowList.ts:89-90`, `recompute_publishable.py:331`). The new-home SQL is `ILIKE 'RCFE%'` or `ILIKE 'RESIDENTIAL CARE ELDERLY'` (`recompute_publishable.py:390`).
- A nursing home can be newly published: `facility_type` Nursing Home, or license `NF` or `Nursing Care Facility` (`productionAllowList.ts:72-76`, `_NURSING_SQL` at `recompute_publishable.py:257-260`, used in the new-home rule at `:412`).
- A home that is already publishable stays without a new license-type check (`recompute_publishable.py:519-520`). The city query still requires `publishable = true`.

No code counts what share of California memory care is in RCFEs. That sentence was removed.

Arizona, Washington, Pennsylvania, and Texas do not require the specialty credential for the city list. Directed Care is `az_license_level`. Washington elder licenses are BH, ALF, BH/ALF, or the WA type ALF, BH, or AFH. Pennsylvania elder licenses are assisted living or personal care homes, and nursing is its own bucket. Texas publishable is the stored flag (`peerCohort.ts:214`, `recompute_publishable.py:788`). An already-publishable Texas Type B stays even though `listingBucket` returns `out` for that license. Those four states therefore use licensed homes for the whole list. The specialty noun remains `memoryCareNoun`.

## Tests

After the rebase onto `main`, the non-database suite passed: `tsc --noEmit`, `scripts/test_city_hub.ts` (Oakland 26/10 is a TEST FIXTURE), `test:meta-claims`, `test:facility-serp`, `test:page-copy`, `test:banned-copy` (4 allowlist), `test:snapshot-cache`, `test:hero-visit-suffix`, `test:visit-labels`, `test:countable-citation`, `test:null-percentile`, `test:older-visits`, `test:older-inspection-note`, and `test:wa-review`. `test:quality-gate` and `scripts/test_address_successor.tsx` still fail the way they do on `main` after #294. They were not changed.

- `./node_modules/.bin/tsc --noEmit` passed.
- `./node_modules/.bin/tsx scripts/test_city_hub.ts` passed, including the Oregon and Illinois/Utah explainers, the Illinois cost sentences and the unchanged `formatCostRange` figures, the California license types, the dropped RCFE-share sentence, the Oregon `homes on this page` tally, and the Minnesota `aldc = 0` fixture plus the `aldc = 4` clause.
- `npm run test:banned-copy` passed. The allowlist is #295's three entries plus the city lede phrase `with memory care on record` in `copy.ts`. The Illinois FAQ still contains that phrase. The scanner does not surface that template, so no cityFaqs allowlist entry is kept. Methodology percentile entries were not re-added. #295 removed that copy.
- Local pattern scan of the city-hub copy files. The only title-pattern hit left in the facilities browse page is the pre-existing line `Rankings built from state inspection data` at `src/app/[state]/facilities/page.tsx:303`. Not edited.
- Commit 8 re-ran `tsc --noEmit`, `scripts/test_city_hub.ts`, `npm run test:banned-copy`, and the same pattern scan. All passed. The new assertions cover the Houston intro and Pennsylvania titles, including Mount Pocono Borough and Upper Providence Township.
- Commit 9 re-ran the same four checks. The new assertions walk every city intro and every county intro paragraph and fail on a whole-list credential claim. Hand fixtures cover both the old wording and the per-home wording.

### Commit 8

| Place | Old | New |
| --- | --- | --- |
| Houston intro (`cityIntros.ts`, rendered at `page.tsx:1126-1128`) | `All facilities indexed here hold an active HHSC Alzheimer Certification; compare HHSC LTCR inspection findings before touring.` | `HHSC Alzheimer Certification is shown on a home's record when the home holds one. Compare HHSC LTCR inspection findings before touring.` The commute and medical-center sentence stays. |
| Pennsylvania title candidates | Second candidate: `{City} Memory Care: Inspection Records for {n} Homes` | Removed. A long name that misses the first two candidates uses `{City}, PA: {n} Homes — Inspection Records`, then `{City}, PA: {n} Homes`. |

### Commit 10

| Place | Old | New |
| --- | --- | --- |
| Alameda County intro (`cityIntros.ts:248`) | `Alameda County stretches from the Port of Oakland across the East Bay hills to the Tri-Cities of Fremont, Newark, and Union City — one of California’s most geographically and economically diverse care markets. Memory care is a label on a home's record when the home holds one. The county has more CDSS-regulated dementia care capacity than most California counties, spread across fourteen cities and communities that vary sharply in staffing costs, building age, and regulatory history.` | `Alameda County stretches from the Port of Oakland across the East Bay hills to the Tri-Cities of Fremont, Newark, and Union City. Memory care is a label on a home's record when the home holds one.` |

### Commit 11

The Oakland 26/10 pair below is a TEST FIXTURE in `scripts/test_city_hub.ts`, not a live count.

| Place | Old | New |
| --- | --- | --- |
| Texas county stat (`page.tsx`, listed count) | `Alzheimer-certified assisted living facilities listed in {county}` | `licensed homes listed in {county}` |
| Pennsylvania county stat (`page.tsx`, listed count) | `Licensed PCH / ALR memory care facilities listed in {county} County` | `licensed homes listed in {county} County` |
| Texas findings sentence (`page.tsx`, listed count) | `Alzheimer-certified facilities indexed in {name}` | `licensed homes indexed in {name}` |

## Noticed, not edited

Commit 9 rewrote the city and county intros that gave a credential to every listed home, including the six named above. The per-home sentences are in `src/lib/content/cityIntros.ts`.

- `careSetting.ts:163` and the California direct answer still say California memory care is provided by RCFEs.
- Shared FAQ questions still say `memory care facilities in {city}` (`cityFaqs.ts:310`, `:323`, `:343-344`).
- The Washington direct answer still prints the Specialized Dementia Care count when it is zero.
- The Illinois license answer still names Shared Housing Establishments as a regulated type. The publish allowlist for Illinois is ALE (`productionAllowList.ts:27`).
