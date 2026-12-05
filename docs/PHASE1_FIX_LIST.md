# Phase 1 fix list (live audit, Dec 4 2026)

Source: a browse of starlynncare.com on Dec 4 2026 (about 250 profile pages, all sitemaps, search, Vercel runtime logs), checked against `main` at `7e327f6`.

**How to use this file in Cursor:** work top to bottom. Each task names the evidence, the cause in code, the fix, and how to prove it. Per `CLAUDE.md`, this touches 3+ files, so do it on a branch (for example `cursor/phase1-guards`) and check the Vercel preview before merging.

**Done means:**

```bash
npm run test:comparison-guards                     # unit test, fails on main today
npm run check:comparison-guards -- --url <preview>   # live check, fails on main today
npx tsc --noEmit && npm run build
```

Both checks were run on Dec 4. The unit test fails at the Oregon-style case. The live check failed 19 of 60 sampled profiles (OR 6/6, IL 6/6, WA 4/6, CO 3/6) and passed CA, MN, UT, PA, AZ and MO. `.github/workflows/comparison-guards.yml` runs the live check after every successful Vercel deployment.

---

## P0. Numbers the data cannot support

### 1. Severity figure shown when the comparison group has no severity

- **Evidence:** 46 of 149 sampled profiles print "Severity X, weighted citations per bed" next to "{agency} does not record a severity on these findings." Every sampled Oregon page, 11 of 12 Washington adult family homes, and Colorado assisted living.
- **Cause:** `facility_snapshot` already returns `severity_measured: false` and nulls the percentile. The UI ignores the flag for the number:
  - `src/components/facility/profile/FacilityPeerRank.tsx`: the Severity `MetricCell` renders in both paths (`LayerFigures`, and the legacy grid near the end of the file). Only the footnote changes.
  - `src/app/[state]/[city]/[facility]/page.tsx` (metadata, about line 250): passes `severityValue` / `severityPeerMedian` whenever `peer_set.n >= 10`, with no check of `severity_measured`. The meta description and the JSON-LD description both lead with it.
- **Fix:** when `severity_measured === false` (or `memory_care_severity_measured === false` for the memory-care layer), do not print the severity value or median. Keep Repeat share and Frequency. Pass `null` severity to `buildFacilityDescription` in the same case.
- **Copy fix in the same place:** the footnote "{agency} does not record a severity on these findings" is wrong for some homes. `severity_measured` is a peer-group test: half or more of the group's findings are uncoded. The home's own findings can be fully coded. Example: Rivaria el Camino (Pueblo, CO) lists its citations as Level B, and its FAQ correctly says none are Level E, while the box says CDPHE records no severity. Reword to something like: "Most homes in this comparison group have no severity on file, so severity is not compared."
- **Proof:** `npm run test:comparison-guards` passes.

### 2. Per-bed figure on homes with no bed count

- **Evidence:** all 15 sampled Illinois profiles show a blank "Licensed beds" stat and still print "Weighted citations per bed" (Addington Place of Sparta MC: 5.00 against 6.00).
- **Cause:** `supabase/migrations/0091_facility_snapshot_null_facility_type.sql` divides by `greatest(coalesce(beds, 1), 1)`, so a null bed count becomes 1 bed. Null beds are also put in the `small` bucket. `FacilityPeerRank.tsx` already notes this ("Illinois does not publish bed counts") but only changes the heading.
- **Fix (UI, no migration needed):** when `facility.beds == null`, treat severity like task 1: no per-bed value on the page or in the meta description or JSON-LD.
- **Later (optional, new migration only):** return a null `sev_raw` when beds are null and keep null-bed homes out of bed-bucket peer groups. Do not edit 0091.
- **Proof:** the unit test's Illinois case passes. The live check passes on Illinois.

### 3. Search snippets lead with the comparison (Blake's call)

- **Evidence:** 148 of 149 meta descriptions open with "Weighted citations per bed: X, against a similar-size peer median of Y."
- **Recommendation:** lead with the record, not the comparison: "{N} citations in the last 3 years, last inspected {Mon YYYY} ({agency})." Keep the comparison on the page. If Blake keeps the comparison in snippets, tasks 1 and 2 still apply.
- **Where:** `buildFacilityDescription` in `src/lib/seo/meta.ts` (the `if (peer)` branch) and the matching JSON-LD description in `src/lib/seo/schema.ts`.

### 4. A burst of traffic turns cold profiles into HTTP 500 for 45+ seconds

- **Evidence:**
  - 8 parallel requests returned 500 on 44 of 193 profiles. 10 of them stayed 500 for several minutes, then recovered.
  - 40 pages fetched one at a time returned no errors.
  - Vercel logs, Dec 4:
    - `snapshot RPC error: database cooldown served_stale=false`: 1,713 events from 188 users since 1:05pm PT.
    - `DYNAMIC_SERVER_USAGE`: 621 events from 47 users since 3:19pm PT.
    - Snapshot statement timeouts: 15,922 since Sep 1.
  - robots.txt welcomes GPTBot, ClaudeBot and PerplexityBot, which crawl in bursts.
- **Cause:**
  - `src/lib/cache/failureCooldown.ts`: one timeout opens a 45-second cooldown for every profile on that server instance.
  - During the cooldown, `fetchFacilitySnapshot` in `src/lib/facility/snapshotCache.ts` checks only the per-instance memory map. It skips the shared Next data cache (`unstable_cache`, 24 hours), which usually already holds the snapshot.
  - A null snapshot then calls `connection()`, and a cold ISR page returns 500 by design.
- **Fix:** keep the family-level cooldown (logged decision). Move the cooldown check *inside* the `unstable_cache` callback, so a data-cache hit still serves during the cooldown and only a cache miss is skipped. This shrinks the 500s to homes with no cached snapshot at all.
- **Conflict to flag (CLAUDE.md Rule 7):** `MEMORY.md` 2026-12-04 "A failed facility snapshot keeps the last good value" rejects "Throwing so a first visit with no snapshot returns 500". The later 2026-12-04 "Dynamic facility and city routes are ISR only" entry accepts a cold 500. Pick the later entry, say so in a new MEMORY.md entry, and log the burst behavior in `ERRORS.md`.
- **Separate project:** the snapshot RPC computes peers live on each request, which is the source of the statement timeouts. A nightly precomputed snapshot table would remove them. `scrapers/refresh_snapshot_cache.py` already runs nightly and could write it.
- **Proof:** with the preview deployed, run the live check twice back to back with `--delay 0`. No 500s.

---

## P1. Copy that still describes the memory-care-only site

### 5. "Memory care" claims on whole-state counts

- **Evidence:** "12,678 licensed memory care facilities" on the homepage, state hubs and llms.txt. The Dec 3 audit puts homes with a memory-care label closer to 5,500.
- **Where:**
  - `src/components/national-home/NationalHomeSections.tsx`, `src/components/mobile/MobileNationalHomeView.tsx`, `src/lib/stateHubConfig.ts`, `src/lib/stateHubConfigs/types.ts` ("Licensed memory care facilities")
  - `src/app/llms.txt/route.ts` (opening line)
- **State descriptors that are now wrong**, in `src/components/national-home/StatesWeCoverGrid.tsx` and `src/app/states/page.tsx`:
  - OR "Memory Care Endorsed ALFs & RCFs": 1,157 of 1,797 are adult foster homes.
  - MN "ALF with Dementia Care license": 841 are plain AL.
  - PA "PCH & ALR Special Care": 589 are nursing homes.
  - CA "RCFE Memory Care": 695 of 3,551 carry the label.
  - Also check UT and MO.
- **`src/app/methodology/page.tsx`:**
  - The "Current coverage" list repeats the descriptors above.
  - It says only homes with at least one inspection are shown (351 live WA homes have none).
  - It says California covers counties statewide (18 counties are live; San Francisco has none).
  - It says CA lists default to 7+ bed homes with a memory-care signal (Orange shows every home).
  - "Last updated May 2026" should move to the date of this change.
  - The CA memory-care method (name keywords or a §87705/87706 citation) contradicts the city FAQ in `src/lib/content/cityFaqs.ts`, which says the label comes from a CDSS dementia-care disclosure. Pick the true one.

### 6. City hub memory-care labels and counts

- **Evidence (Orange, CA):**
  - The title says "67 Homes (4 Memory Care)" while about 40 cards carry a Memory care tag.
  - The "Memory care · 50+ beds" group includes Sunrise of Orange (no tag) and leaves out Citrus Hills (95 beds, tagged).
  - The FAQ "How many Orange facilities have a serious deficiency on file?" answers with Type A **or** Type B (76%). Type B is not serious.
- **Where:**
  - `listSectionTitle` in `src/lib/city-hub/licenseLabel.ts` labels whole size groups "Memory care" (CA) and "Memory care endorsed" (OR). Use a neutral label ("Licensed homes · 50+ beds") and keep the tag per card.
  - The title count is in `src/lib/city-hub/copy.ts` (line 43) and its caller.
  - The FAQ is in `src/lib/content/cityFaqs.ts` (about line 304).

### 7. ZIP search only knows 116 Bay Area ZIPs

- **Evidence:** 92868 (Orange, CA) and 85374 (Surprise, AZ) both return "not covered yet." 94501 works. City names work.
- **Cause:** `COVERED_ZIPS` in `src/components/site/ZipSearch.tsx` is a hard-coded table for 4 counties.
- **Fix:** look the ZIP up in `facilities.zip`. Send the search to the city hub (or county hub) that has the most publishable homes in that ZIP. A small route handler or a build-time JSON map both work. The "not covered" link should name the state the ZIP belongs to, not always California.

### 8. Nav count includes hidden Texas

- **Evidence:** the nav says "Browse 12,679 facilities" while the rest of the site says 12,678.
- **Cause:** `getFacilityCount` in `src/components/site/SiteNav.tsx` does not exclude `HIDDEN_STATE_CODES`.
- **Fix:** exclude hidden states when no `stateCode` is passed.

---

## P2. Smaller

- [ ] **Likely duplicate:** Diana's Care Home, Hayward, appears under licenses 079200787 and 019201446. Same address, phone and 35 beds, and both show Licensed. Check against the CA successor logic (`scripts/test_ca_successor_redirects.ts`). The sitemap has 109 same-name, same-city groups. Most are real multi-license operators; a dedupe pass on address plus phone would find the rest.
- [ ] **Raw codes in copy:** "That visit is a chow and licensure..." (`visitPhrase` in `src/lib/seo/schema.ts` lowercases "CHOW"; say "change of ownership"). "ALF GENERAL" and "rcfe general" on the homepage sample card. "RCF" on California city cards. All-caps street addresses (34 of 149 sampled). "SEATTLE" on the homepage city list.
- [ ] **Phone to check:** Rivaria el Camino (Pueblo, CO) lists (502) 357-9380, a Louisville area code.
- [ ] **Cost source:** pages cite "Genworth 2024" for memory care ranges (`src/app/california/cost-by-city/page.tsx`, `src/app/california/cost-guide/page.tsx`, and the profile and city cost blocks). The 2024 Genworth/CareScout survey reports home care, adult day, assisted living and nursing homes, with no memory care category. Relabel the source or drop the figure.
- [ ] **Design:** `MobileDigestBar` ("Watch one state") shows on the desktop homepage as a full-width bar over the content. Cause: `.m-cta-bar { display: flex }` in `src/styles/mobile-shell.css` is unlayered CSS, so it beats Tailwind's `md:hidden` (a layered utility). The component also renders outside `.m-app` in `src/app/page.tsx` (line 140). Fix: add `@media (min-width: 768px) { .m-cta-bar { display: none; } }`, or move the rule into `@layer components`.
- [ ] **Grammar:** "How do I check a Orange memory care facility's record?" (`src/lib/city-hub/copy.ts` line 306). Use "an" before vowels.
- [ ] **Stale smoke test:** `PUBLISHABLE_STATES` in `scripts/validate/smoke_test.py` is still `("CA", "OR", "WA", "MN", "TX")`. It includes hidden Texas and misses 6 live states.
- [ ] **Stored letters (Blake's call):** `scrapers/refresh_snapshot_cache.py` still writes `facilities.grade_letter` nightly, and `FacilitySnippetArgs` in `src/lib/seo/meta.ts` still carries `grade`. No live page shows a letter today. Phase 1 planned to delete them.
- [ ] **Sitemap vs index (Blake's call):** the 351 WA and 12 AZ homes with no inspection are live, indexable and counted, but left out of the sitemap. Either add them or mark them `noindex`.
- [ ] **Personal names in titles (Blake's call):** Oregon and Washington adult family homes are often licensed under the operator's own name. About 20 of the sampled pages pair that name with a citation count in the search title. It is public record, but more exposed than a business name.

---

## Files added with this list

- `scripts/test_comparison_guards.ts`: unit test for tasks 1 and 2. Fails on `main` today, and passes once the fix keeps the figure only where severity and beds exist.
- `scripts/validate/comparison_guard_check.py`: live check against any deployed URL. It samples profiles from the sitemaps, one request at a time.
- `.github/workflows/comparison-guards.yml`: runs the live check after every successful Vercel deployment. Add a `VERCEL_AUTOMATION_BYPASS_SECRET` repo secret only if previews are protected.
- `package.json`: adds `test:comparison-guards` and `check:comparison-guards`.
