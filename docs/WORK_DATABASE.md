# Work Database — StarlynnCare

Running log of shipped work, research, QA, deployments, and infrastructure. Updated weekly by the work-database automation (Sundays 13:00 UTC). Each entry: **date**, **description**, **category**, **status**.

**Status values:** `Shipped` · `In progress` · `Blocked` · `Research complete` · `QA passed` · `Deployed`

**Last updated:** 2026-12-27

---

## Week of 2026-12-21 → 2026-12-27

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-12-27 | Sunday work-database automation — triggered 13:04 UTC; consolidates unmerged docs **#306**, **#322**, **`cursor/work-database-dec-14-dec-20`** | Research | In progress |
| 2026-12-26 | **PR #407 merged** — state hub dates derived from visits already loaded (removes extra inspection scan after **#404**) | Development | Deployed |
| 2026-12-26 | **PR #404 merged** — state pages: honest counts (nursing vs AL), newest visit + records-added dates, licensed-home scope copy (not memory-care-only) | Development | Deployed |
| 2026-12-26 | **PR #405 merged** — `Customer promise audit`: browser `User-Agent` on Loops admin alert (Cloudflare **1010** fix); unit tests | QA | Shipped |
| 2026-12-25 | **PR #384 merged** — `/data` + methodology: `unstable_cache` day bucket on `state_memory_care_stats` (fixes anon 3s timeouts under load) | Development | Deployed |
| 2026-12-25 | **PR #389 merged** — Minnesota: cap visit date at MDH posting date; match existing rows by report PDF (106 legacy rows need Blake-approved backfill) | Infrastructure | Shipped |
| 2026-12-25 | **PR #403 merged** — California repeat-citations report: **656** homes (not 660); reissued findings count once | Research | Shipped |
| 2026-12-24 | **PR #401 merged** — **twelve** local California area inspection reports (`/reports/local/*`); state citation totals Dec 24 | Research | Deployed |
| 2026-12-24 | **PR #398 merged** — rerun CA repeat-citations study on **5,245** homes; redesign page; drop broken validation scorecard | Research | Deployed |
| 2026-12-24 | **PR #400 merged** — California CDSS links open facility page (not drifting list-position URLs) | Development | Deployed |
| 2026-12-23 | **PR #396 merged** — public Supabase client: 10s `fetch` timeout (city hub 60s kills) | Development | Deployed |
| 2026-12-23 | **PR #394 merged** — GSC template fixes: 308 duplicate `/facilities` to hubs, licensing inspection titles, library direct-answer boxes | Development | Deployed |
| 2026-12-20–21 | **PR #392 merged** — stale summary invalidation when citation text first arrives (multi-state loaders) | Infrastructure | Shipped |
| 2026-12-20 | **PR #390 merged** — California cited summaries use deficiency text + QA holds (reassurance / unanchored / causal) | QA | Shipped |
| 2026-12-20 | Scheduled weekly state source scan GHA **50633704630** (`schedule` Dec 20 13:51 UTC, workflow **failure**) — MN **+69** ingested same run; breaks Dec 13 green `schedule` streak | Infrastructure | Blocked |
| 2026-12-21–27 | **Thirteen** `main` merges (**#384**, **#389–#394**, **#396**, **#398**, **#400–#405**, **#407**) — down from forty-eight prior week; higher research + YMYL share | Development | Deployed |
| 2026-12-21–27 | **California editorial stack** — repeat-citations rerun (**#398**, **#403**) + local area reports (**#401**) + CDSS link fix (**#400**) | Research | Deployed |
| 2026-12-21–27 | **Loop 16 / Loop 19 extension** — state-page truth (**#404**, **#407**); CA + stale-summary summarizer pipeline (**#390**, **#392**) | QA | Shipped |
| 2026-12-21–27 | **Loop 20 extension** — cross-instance stats cache (**#384**); Supabase fetch timeout (**#396**); state date query folded into headline loader (**#407**) | Infrastructure | Deployed |
| 2026-12-21–27 | **`validate.yml` on `main`** — **success** on every merge push (e.g. **52041034441** on **#407**) | QA | QA passed |
| 2026-12-21–27 | **`Comparison Guards`** — **success** on production deploys after merge stack | QA | QA passed |
| 2026-12-21–27 | **Nightly snapshot cache** — **success** Dec 21–26 (**50849195115** … **51957922620**); Dec 20 failure **50629048623** not repeated | Infrastructure | QA passed |
| 2026-12-21–27 | **`Customer promise audit` schedule** — nightly **failure** Dec 21–25 (**50913750307** … **51843145891**) — admin alert **403/1010** until **#405**; post-merge outcome TBD | QA | In progress |
| 2026-12-21–27 | **Probe baseline PRs open** — **#355**, **#391**, **#395**, **#397**, **#402** + legacy **#308–#329** (MN insertDate batches pending operator ingest) | Infrastructure | In progress |
| 2026-12-21–27 | **PR #406 open** — inspection record brief + contract/records offer on inspection pages | Development | In progress |
| 2026-12-21–27 | **PR #301 open** — decision follow-up email (`LOOPS_DECISION_FOLLOWUP_ID`) | Deployment | Blocked |
| 2026-12-21–27 | **Facility Watch Premium** — operator QA still pending | QA | In progress |
| 2026-12-21–27 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed | Deployment | Blocked |

### Week patterns (2026-12-21 → 2026-12-27)

**Dominant work types:** Development (~35%), Research (~30%), QA (~15%), Infrastructure (~15%), Deployment (~5%).

**Themes:**
1. **Editorial / research publish loop (extends Loop 17)** — SQL + spot-check → static report data → ship page → YMYL recount (**#398** → **#401** → **#403**). Manual: spot-check homes on state site, reviewer sign-off (`reviewPending` on repeat-citations page). Automatable: query regression tests (partially shipped).
2. **Loop 16 — licensed-home framing on state surfaces** — **#404** replaces memory-care-only copy with nursing/AL splits and real visit dates; **#407** keeps pages fast by reusing visit pagination.
3. **Loop 19 — summarizer fidelity** — **#390** cited-deficiency prompts + QA holds; **#392** invalidates stale “no citation text” summaries when loaders backfill narratives.
4. **Loop 20 — request-path hardening** — **#384** shared data cache for stats RPC; **#396** abort hung Supabase reads; complements prior week's SQL migrations.
5. **Loop 5 / Loop 17 SEO** — **#394** GSC-driven canonicals, titles, and library snippets; aligns with Dec hub slug work (**#386**).
6. **Loop 8 regression** — Dec 20 `schedule` scan **50633704630** **failure** after Dec 13 green; MN bulk ingest still landed (+69). Nightly probes (**#391**, **#395**, **#397**, **#402**) track MN insertDate backlog.
7. **Loop 4 promise audit** — five more nights red on Loops alert delivery; **#405** ships User-Agent fix Dec 26 (supersedes conflicted **#393**).

**Emerging loops / sub-patterns:**
- **California local report factory** — one data file per area, sitemap-listed, state totals hand-verified (**#401**). Reusable for the next metro batch.
- **Report recount discipline** — when methodology changes, rerun SQL + update frozen copy without DB migration (**#403**).

**Resolved from prior week:**
- **#384** `/data` timeouts — merged (**#384**).
- Dec 14–20 open items **#390**/**#392** summary pipeline gaps — merged.

**New blockers / escalations:**
- **MN date backfill** — 106 stored rows still wrong until approved SQL + snapshot refresh (**#389**).
- **`test:banned-copy`** — pre-existing failures on three area reports; blocks clean copy CI until fixed.
- **Sunday scan** — Dec 20 **failure** after one green week; confirm root cause vs one-off MN volume.

**Open / blocked (carried forward):**
- Batch-close / merge latest probe (**#402** supersedes **#395**/**#397**/**#391** when operator ingests MN).
- Merge docs PRs superseded by this run; **#301** decision-followup secret; Facility Watch Premium QA; Loops magnets; migration `0047`; hidden AEO **#199–#200**.

### Month context (2026-11-27 → 2026-12-27)

Dec 14–20 proved **high-volume pipeline weeks** at Phase-1 quality bars (forty-eight merges; Loops **19** + SQL **20**). Dec 21–27 **shifted to published research and YMYL copy**: fewer merges (thirteen) but statewide date/count corrections (**#404**) and a **multi-page CA inspection report suite** (**#398**, **#401**, **#403**). Performance work moved from migrations to **caching and timeouts** (**#384**, **#396**, **#407**). Loop 8 **`schedule` scan went green once then red again**; **`Customer promise audit` alert path fixed in code (**#405**) but nightly green not yet verified**. Net learning: **research pages can ship in chained PRs like product features**; **state-page truth requires visit-derived dates, not warehouse refresh metadata**; **probe debt compounds on MN posting delays** while product ships. Progress vs Dec 20: main merges **−35**; snapshot cache **stable** six nights; validate + Comparison Guards **still green**.

---

## Week of 2026-12-14 → 2026-12-20

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-12-20 | Sunday work-database automation — triggered 13:01 UTC (Dec 20 `schedule` scan **50633704630** later completed **failure**; prior `schedule` **49177639147** Dec 13/14 **success** ~4h) | Research | Shipped |
| 2026-12-20 | **PR #390 merged** — CA cited summaries use deficiency text + QA holds | QA | Shipped |
| 2026-12-20–21 | **PR #392 merged** — stale summary invalidation on new citation text | Infrastructure | Shipped |
| 2026-12-20 | Scheduled weekly state source scan GHA **50633704630** — workflow **failure**; MN +69 ingest in same matrix | Infrastructure | Blocked |
| 2026-12-19 | **PR #386 merged** — fold split `saint-*` / `st-*` city hub slugs onto canonical `st-*` URLs (SEO dedupe) | Development | Deployed |
| 2026-12-19 | **PR #385 merged** — document zero-inspection sitemap policy; ship **three** Pennsylvania cost/editorial guides | Development | Deployed |
| 2026-12-19 | **PR #383 merged** — nightly probe baselines (2026-12-18): MN pending ingest, OR current (**first probe merge** since Dec 7) | Infrastructure | Shipped |
| 2026-12-19 | **PR #381 merged** — state `/facilities` browse: per-home index walk, no disk sort (migration **0107**); fixes build-time timeouts | Development | Deployed |
| 2026-12-19 | **PR #366 merged** — California city hub lead question names **any** listed home, not memory-care-only framing | Development | Deployed |
| 2026-12-19 | **PR #348 merged** — California complaint loader: read findings when HTML has no NARRATIVE table | Infrastructure | Shipped |
| 2026-12-18 | **PR #382 merged** — summary draft: frequency counts every visit; ≤6-bed homes get dedicated peer band | Research | Shipped |
| 2026-12-17 | **PR #379 merged** — summaries draft CLI `--only-table` (target one audit table) | Infrastructure | Shipped |
| 2026-12-17 | **PR #378 merged** — CA loader: keyed report replaces legacy copy (backup retained) | Infrastructure | Shipped |
| 2026-12-17 | **PR #377 merged** — state memory-care stats in one SQL query | Development | Deployed |
| 2026-12-16 | **PR #376 merged** — research corpus page counts in one SQL query (fixes build timeouts) | Development | Deployed |
| 2026-12-16 | **PR #375 merged** — Loops webhook: record bounces, mark watchers/deliveries, alert admin | Infrastructure | Shipped |
| 2026-12-16 | **PR #374 merged** — **MEMORY.md** / notes: citation labels, CA legacy dedupe, blanked-summary policy | Research | Shipped |
| 2026-12-16 | **PR #373 merged** — label Starlynn-authored prose (citations, email preface, meta descriptions) | Development | Deployed |
| 2026-12-16 | **PR #372 / #371 / #368 / #367 merged** — Illinois + generic **summary pipeline**: most-serious-first, cited-rule naming, `--cited-since`, manual workflow, wording fixes | Development | Shipped |
| 2026-12-16 | **PR #370 / #369 / #358 merged** — hub/browse SQL performance (migrations **0098–0099**, **0100** path via **#370**); city citation rate materialized view | Infrastructure | Deployed |
| 2026-12-16 | **PR #365 merged** — Washington: read full inspection report backlog | Infrastructure | In progress |
| 2026-12-16 | **PR #364 merged** — California profile chip: accepts dementia for CDSS client type **983** | Development | Deployed |
| 2026-12-16 | **PR #363–#360 merged** — Illinois FOIA: recount every visit, parser dry-run formats, technical infraction dedupe, `**REMOVED` drops citation | Infrastructure | Shipped |
| 2026-12-16 | **PR #359 merged** — Oregon: load citation text for visits with count but no narrative text | Infrastructure | Shipped |
| 2026-12-16 | **PR #357 / #356 merged** — nav: state guides scoped to state; California cost pages use CareScout **2025** medians (no invented ranges) | Development | Deployed |
| 2026-12-15 | **PR #354 merged** — Pennsylvania cost guide: published **2025** medians only | Development | Deployed |
| 2026-12-15 | **PR #353 / #352 / #351 merged** — **one rule for memory care**; Oregon roster endorsement sync + list pages | Development | Deployed |
| 2026-12-15 | **PR #347 / #346 / #345 merged** — alerts honest counts + loud Loops failures; weekly ingest fail-fast on loader error; AZ inspect stop overwriting visits | Infrastructure | Shipped |
| 2026-12-15 | **PR #344 merged** — summaries: code writes facts, QA gate, draft-before-live | QA | Shipped |
| 2026-12-15 | **PR #343 merged** — loaders: drop 10k CA narrative cap; WA counts one row per printed heading | Infrastructure | Shipped |
| 2026-12-15 | **PR #342 merged** — skip Washington summaries on weekly scan (until backlog read) | Infrastructure | Shipped |
| 2026-12-15 | **PR #339 merged** — Oregon: hide attached rows, unsupported citation claims, and peer numbers on thin visits | Development | Deployed |
| 2026-12-14 | **PR #338 merged** — Oregon portal violations/actions without guessing inspection linkage | Infrastructure | Shipped |
| 2026-12-14 | **PR #337 / #336 merged** — CA + MO loader dedupe guards; WA follow-up letters keep full inspection date | Infrastructure | Shipped |
| 2026-12-14 | **PR #335 / #332 merged** — drop unsourced ALW waitlist + monthly-bill claims (YMYL) | Development | Deployed |
| 2026-12-14 | **PR #334 / #333 / #331 / #330 merged** — CA LIC 9099-D parsing; Type A/B agreement on profiles; Medi-Cal SEO titles; Colorado serious-citation severity | Development | Deployed |
| 2026-12-14 | Scheduled weekly state source scan GHA **49177639147** (`schedule` Dec 13 23:16 UTC → Dec 14 03:26 UTC, workflow **success** ~4h) — **breaks six-Sunday `schedule` red streak** | Infrastructure | QA passed |
| 2026-12-14–20 | **Record merge week** — **forty-eight** `main` merges (**#330–#348**, **#354–#386**; no **#340**/**#341**/**#355**/**#380**/**#384**) — exceeds Nov 23–29 thirty-two | Development | Deployed |
| 2026-12-14–20 | **Inspection depth sprint** — OR portal + narrative text (**#338**, **#339**, **#359**); IL FOIA recount + parser (**#360–#363**); WA backlog read (**#365**); CA complaint + loader (**#348**, **#378**, **#334**) | Infrastructure | Shipped |
| 2026-12-14–20 | **Loop 19 summary pipeline** — draft/QA/workflow stack (**#344**, **#367–#372**, **#379**, **#382**) + weekly scan skip WA summaries (**#342**) | Development | In progress |
| 2026-12-14–20 | **Loop 20 hub SQL perf** — migrations **0098**, **0099**, **0107** + single-query browse/stats (**#358**, **#369**, **#370**, **#376**, **#377**, **#381**) | Infrastructure | Deployed |
| 2026-12-14–20 | **`validate.yml` on `main`** — **success** on every merge push (e.g. **50523661537** on **#386**) | QA | QA passed |
| 2026-12-14–20 | **`Comparison Guards`** — **success** on production deploys after merge stack | QA | QA passed |
| 2026-12-14–20 | **Nightly snapshot cache** — **success** nightly Dec 15–19 (**49623437894** … **50490320218**); Dec 13 failure **49174054506** not repeated | Infrastructure | QA passed |
| 2026-12-14–20 | **`Customer promise audit` schedule** — nightly **failure** Dec 15–18 (**49533483066** … **50371931219**) | QA | Blocked |
| 2026-12-14–20 | **Probe baseline PRs open** — **#308–#329**, **#340**, **#355**, **#380**, **#387** (nightly sync; **#383** only merge) | Infrastructure | In progress |
| 2026-12-14–20 | **PR #384 open** — `/data` state stats timeout fix (merged **2026-12-25**) | Development | Shipped |
| 2026-12-14–20 | Weekly work database — **#322** open (Dec 7–13); **#306** open (Nov 30–Dec 6); this run on `cursor/work-database-dec-14-dec-20` | Research | In progress |
| 2026-12-14–20 | **PR #301 open** — decision follow-up email (still blocked on `LOOPS_DECISION_FOLLOWUP_ID`) | Deployment | Blocked |
| 2026-12-14–20 | **Facility Watch Premium** — operator QA still pending | QA | In progress |
| 2026-12-14–20 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed | Deployment | Blocked |

### Week patterns (2026-12-14 → 2026-12-20)

**Dominant work types:** Development (~45%), Infrastructure (~40%), QA (~8%), Research (~5%), Deployment (~2%).

**Themes:**
1. **Loop 19 — Inspection summary pipeline (new)** — loaders emit honest counts (**#343**, **#344**) → state-specific parsers (IL **#360–#363**, OR **#359**) → draft + QA gate + manual `workflow_dispatch` (**#367–#372**, **#379**) → peer-band research (**#382**). Manual: operator runs cited-since batches, IL recount review. Automatable: weekly scan gating per state (**#342** WA skip pattern).
2. **Loop 20 — Hub/browse SQL at scale (new)** — timeout-driven: materialized citation rate (**#358**), linear `region_hub_stats` (**#369**), single-query browse (**#370**, **#381**), corpus + memory-care aggregates (**#376**, **#377**). Manual: apply migrations in prod. Automatable: migration smoke in CI (partial).
3. **Loop 16 continuation** — unsourced ALW economics removed (**#335**, **#332**); authored-vs-source labels (**#373**); CareScout **2025** cost pages (**#354**, **#356**); Oregon thin-data hide (**#339**).
4. **Memory care policy unification** — **#353** one site-wide rule; OR endorsement ingest + list pages (**#351–#352**).
5. **Weekly ingest hardening** — fail-fast on loader errors (**#346**); AZ no overwrite (**#345**); alert counting honesty + Loops bounce path (**#347**, **#375**).
6. **Loop 8 `schedule` breakthrough** — **49177639147** **success** (~4h); Dec 13 `workflow_dispatch` attempts same night still **failure**/**cancelled** — two paths remain.
7. **Loop 7 partial recovery** — **#383** merges probe baselines; long open chain **#308–#329** not batch-closed.

**Emerging loops / sub-patterns:**
- **Loop 19** and **Loop 20** (above).
- **SEO hub canonicalization** — **#386** saint/st slug fold; **#385** zero-inspection sitemap + PA guides; complements Loop 17.

**Resolved from prior week:**
- **Sunday `schedule` scan** — **49177639147** green (Dec 7–13 doc assumed sixth red; outcome landed Dec 13/14).
- **Post-Dec-13 ALW/Medi-Cal hub ships** — **#323–#325** merged early Dec 14 (carried from prior nightly work).

**New blockers / escalations:**
- **#384** `/data` timeouts — open fix for state-level stats aggregation.
- IL/WA/Oregon depth still **in progress** — parsers shipped; production backfill volume remains operator-driven.

**Open / blocked (carried forward):**
- Batch-close probe stack; adopt standing probe PR (**#239**).
- Merge docs (**#306**, **#322**, **#282**, **#235**, **#225**, **#218**, **#207** superseded by this PR).
- **`Customer promise audit`** nightly red; Loops magnets + **#301** decision-followup secret.
- Migration `0047_hub_content.sql`; hidden AEO **#199–#200**; Facility Watch Premium QA; Layer 0 **`ee312af`**.

### Month context (2026-11-20 → 2026-12-20)

Dec 7–13 was **traffic-led** (Loop 17 crawl + records offer, Loop 18 ALW badge, **seven** merges). Dec 14–20 **pivoted to inspection fidelity and performance**: **forty-eight** merges across OR/IL/WA/CA loaders, summary drafts, and SQL migrations — while **`validate.yml` and Comparison Guards stayed green**. Loop 8 **`schedule` scan flipped green once** (**49177639147**), but **`Customer promise audit` remains red** and probe PR debt is **worse in count** despite **#383**. Net learning: **the team can run a second record-merge week at Phase-1 quality bars** if work is pipeline-shaped (Loop 19 + 20); **Sunday schedule success does not yet imply dispatch/alert health**; **bounce webhook (#375) adds deliverability signal but does not fix promise-audit drift**. Progress vs Dec 13: merges **+41**; snapshot cache **stable**; Loop 8 **schedule** **blocked → one green**; promise audit **unchanged**.

---

## Week of 2026-12-07 → 2026-12-13

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-12-13 | Sunday work-database automation — triggered 13:03 UTC; at run time **no** Dec 13 `schedule` scan recorded yet (prior `schedule` **47674304757** Dec 6 **failure**). **Retrospective:** `schedule` **49177639147** started Dec 13 23:16 UTC → **success** Dec 14 ~03:26 UTC (~4h) — first green Sunday `schedule` since Nov 22 | Research | Research complete |
| 2026-12-12 | **PR #321 merged** — self-host **Inter Tight** via `next/font/local` after Vercel build failures on `next/font/google` | Deployment | Deployed |
| 2026-12-12 | **PR #320 merged** — California **Medi-Cal Assisted Living Waiver** badge from DHCS open data (`ca_alw_ingest.py`, migrations **0093–0096**, monthly **CA ALW ingest** workflow); **522** publishable homes badged | Development | Deployed |
| 2026-12-12 | **PR #319 merged** — records offer on `/inspections` pages; `VisitHeading` links to state PDF when `source_url` exists (Search Console + Clarity–driven) | Development | Deployed |
| 2026-12-12 | On **`main`** — **MEMORY.md**: reports-page offer decision + ALW data option logged | Research | Shipped |
| 2026-12-12 | **PR #318 merged** — disallow `?_rsc=` in `robots.txt`; gate profile hero links to `/inspections` on indexability; fix records-email banned-copy line; **MEMORY.md** not-indexed sample | Development | Deployed |
| 2026-12-11 | **PR #315 merged** — Oregon ingest idempotency: Event ID on `complaint_id`, skip existing rows, `ON CONFLICT DO NOTHING` (prevents repeat Dec 6 duplicate load) | Infrastructure | Shipped |
| 2026-12-10 | On **`main`** — **`.claude/hooks/block-search-smuggling.py`** + AGENTS research-integrity guard for agent web search | Infrastructure | Shipped |
| 2026-12-09 | **PR #313 merged** — drop leftover commission claims from state-hub metas + records email; keep **Independent {reg} data** per reviewer; rebuild records Loops zip | Development | Deployed |
| 2026-12-09 | **PR #310 merged** — site-wide + email automation disclaimer (compiled/summarized, may contain errors) | Development | Deployed |
| 2026-12-07–13 | **Traffic-led sprint** — **seven** `main` merges (**#310**, **#313**, **#315**, **#318–#321**); continues Loop 16 YMYL + adds SEO crawl + conversion depth | Development | Deployed |
| 2026-12-07–13 | **`validate.yml` on `main`** — **success** on every merge push (e.g. **49079419526** on **#321**) | QA | QA passed |
| 2026-12-07–13 | **`Comparison Guards`** — **success** on production deploys after **#318–#321** stack | QA | QA passed |
| 2026-12-07–13 | **Nightly snapshot cache** — **success** nightly Dec 8–12 (**48141627148** … **49037350474**); Dec 5 failure **47540610691** appears **resolved** post-**#304** | Infrastructure | QA passed |
| 2026-12-07–13 | **`Customer promise audit` schedule** — nightly **failure** Dec 9–12 (**48479936710** … **48946734907**) | QA | Blocked |
| 2026-12-07–13 | **Probe baseline PRs open** — **#309**, **#314**, **#316**, **#317** (nightly sync; **no** probe merges; legacy **#276**/**#221** still open) | Infrastructure | In progress |
| 2026-12-07–13 | Weekly work database — **#322** superseded by Dec 14–20 run on `cursor/work-database-dec-14-dec-20` | Research | Shipped |
| 2026-12-07–13 | **PR #301 open** — decision follow-up email (merge conflicts / dirty vs `main`; blocked on `LOOPS_DECISION_FOLLOWUP_ID`) | Deployment | Blocked |
| 2026-12-07–13 | **Facility Watch Premium** — operator QA still pending | QA | In progress |
| 2026-12-07–13 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars + decision-followup template still needed | Deployment | Blocked |

### Week patterns (2026-12-07 → 2026-12-13)

**Dominant work types:** Development (~65%), Infrastructure (~15%), QA (~10%), Deployment (~5%), Research (~5%).

**Themes:**
1. **Loop 17 — Search crawl budget + conversion (new)** — GSC crawl stats (**#318**) → disallow Next.js `_rsc` prefetches + align indexable `/inspections` links → post-merge robots verification → **#319** places proven records offer on reports landing pages (463/781 clicks, 28d). Manual: Clarity readout, Search Console URL inspection. Automatable: `test:robots`, `test:reports-link`, `test:reports-offer`.
2. **Loop 16 continuation** — global disclaimer (**#310**), commission/meta cleanup (**#313**), records email banned-copy alignment inside **#318**; **Comparison Guards** stay green on deploy.
3. **California enrichment** — **#320** DHCS ALW waiver list → strict address+name match → profile hero badge + FAQ JSON-LD; monthly ingest workflow (manual: operator validates ambiguous rows stay off-site).
4. **Oregon ingest hygiene** — **#315** after Dec 6 duplicate bulk insert; weekly matrix can re-run without 10k dupes (DB cleanup still manual follow-up).
5. **Loop 8 `schedule`** — Dec 6 **47674304757** **failure** (**sixth** Sunday at automation time); **49177639147** **success** landed later Dec 13/14 (`schedule`, ~4h).
6. **Loop 7 baselines without merges** — nightly **#309**/**#314**/**#316**/**#317** update `LAST_INGEST_BASELINES` but stale **#276** stack never batch-closed.
7. **Infra stability** — **#321** unblocks Vercel production builds; nightly snapshot cache **green** five nights (resolves prior-week P0).

**Emerging loops / sub-patterns:**
- **Loop 17** (above) — repeatable **analytics → SEO/UX ship → guard tests → deploy → measure**.
- **CA ALW supplementary badge** — open data pull → match function → `--publish` guard (≥800 rows) → monthly cron (**#320**). Manual: review `ambiguous`/`name disagree` rows. Automatable: existing **CA ALW ingest** + `test:ca-alw`.
- **Records email fidelity** — **#307** (prior week) quote state file in email; **#310**/**#313** disclaimer + claim scrub on same surfaces.

**Resolved from prior week:**
- **Nightly snapshot cache** **47540610691** — succeeding nightly since Dec 8.
- **Production deploy** — font pipeline fixed (**#321**) after **#320** first-merge build break.

**New blockers / escalations:**
- **#301** mergeable state **dirty** after **#310**/**#313** land — rebase before merge.
- Oregon Dec 6 duplicate rows still in DB until operator DELETE after **#315** is live in weekly ingest.
- Open UX follow-ups **#288** (empty inspection state), draft **#288** / **FacilityHero** overlap noted in **#318**.

**Open / blocked (carried forward):**
- Batch-close probe stack; adopt standing probe PR (**#239**).
- Merge docs (**#207**/**#218**/**#225**/**#235**/**#282**/**#306** superseded by this PR); merge **#239**/**#301** when ready.
- Fix **schedule** weekly scan (**47674304757** + prior); **`Customer promise audit`**; Loops magnets + decision-followup secret.
- Migration `0047_hub_content.sql`; hidden AEO **#199–#200**; Facility Watch Premium QA; TMT **#208**; Layer 0 **`ee312af`**.

### Month context (2026-11-13 → 2026-12-13)

Nov 23–29 was the **inspection-fidelity** peak (**32** merges, first green matrix scan **45909464140**). Nov 30–Dec 6 **Phase 1 Loop 16** stripped unverifiable claims and shipped ISR/cache (**21** merges). Dec 7–13 **shifted to search traffic**: crawl budget (**#318**), reports conversion (**#319**), Medi-Cal waiver badge (**#320**), plus Oregon idempotency and global disclaimer — **seven** merges, each tied to measured family journeys. Net learning: **post-Phase-1 work is evidence-led (GSC/Clarity) rather than probe-led**; **snapshot cache cron recovered**; **Sunday `schedule` scan and promise audit remain the long-running reds**. Progress vs Dec 6: merge count **−14** but higher SEO/YMYL surface area per PR; snapshot cache **blocked → green**; Loop 8 **+1** schedule failure logged.

---

## Week of 2026-11-30 → 2026-12-06

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-12-06 | Sunday work-database automation — triggered 13:04 UTC; Nov 29 `schedule` **Weekly state source scan** GHA **46284685462** completed **failure** (~4h, 16:33–20:33 UTC) — **fifth** consecutive Sunday red after Nov 22 **45039897772** | Research | Research complete |
| 2026-12-05 | **PR #305 merged** — cache city hubs one week; block non-US visitors (seven-country firewall); stop public pages running Clerk / crawler-name bypass | Infrastructure | Deployed |
| 2026-12-05 | **PR #304 merged** — serve stale snapshot when fresh compute fails; rebuild only changed facility pages (incremental ISR path) | Development | Deployed |
| 2026-12-05 | **PR #303 merged** — Phase 1 round 2: precomputed snapshots + live-audit copy fixes (reviewer rulings on ordering, equity, Colorado) | Development | Deployed |
| 2026-12-05 | **PR #302 merged** — hide per-bed and layer comparisons when data unmeasured; **Comparison Guards** workflow on production deploy | QA | Deployed |
| 2026-12-05 | Nightly **snapshot cache** GHA **47540610691** (`schedule`) — **failure** (first automated cache job after **#304**) | Infrastructure | Blocked |
| 2026-12-04 | **PR #300 merged** — reversible 404 on Texas facility/hub pages until inspection record is thick enough | Development | Deployed |
| 2026-12-04 | **PR #299 merged** — remove referral/independence and other unconfirmed public claims (reviewer-approved set) | Development | Deployed |
| 2026-12-04 | **PR #298 / #297 / #296 merged** — state hub headlines count every publishable home; city hubs use full listed count; six-hour cache on healthy facility/inspection/city pages | Development | Deployed |
| 2026-12-04 | **PR #295 merged** — remove public grade, percentile, and rank claims (facts-first positioning) | Development | Deployed |
| 2026-12-04 | **PR #294 merged** — cache last good `facility_snapshot`; omit hub count when snapshot compute fails | Development | Deployed |
| 2026-12-04 | **PR #293 merged** — treat missing facility type as not nursing home (peer groups) | Development | Shipped |
| 2026-12-04 | **PR #292 merged** — fix publishable recompute crash on `LIKE` percents; add `--all-states` | Infrastructure | Shipped |
| 2026-12-03 | **PR #291 merged** — review queue for 55 Washington deficiency letters | Research | In progress |
| 2026-12-03 | **PR #290 merged** — OCR short Washington inspection PDFs; count clean letters with evidence | Infrastructure | Shipped |
| 2026-12-03 | **PR #289 merged** — list every licensed home; memory care as separate comparison layer | Development | Deployed |
| 2026-12-03 | **PR #287 merged** — document listing goal: every licensed home with inspection value (**MEMORY.md** / publish narrative) | Research | Shipped |
| 2026-12-03 | **PR #286 merged** — explain on-page when a home has no peer comparison | Development | Shipped |
| 2026-12-03 | **PR #285 / #284 merged** — fix “Show NaN older visits”; stop counting survey header rows as citations | QA | Shipped |
| 2026-12-01 | **PR #283 merged** — show both regulator visit types when source names more than one | Development | Shipped |
| 2026-11-30–12-06 | **Phase 1 facts-first sprint** — **twenty-one** `main` merges (**#283–#305**, no **#288**/**#301**) — second-highest weekly merge count after Nov 23–29 | Development | Deployed |
| 2026-11-30–12-06 | **`validate.yml` on `main`** — **success** on every merge push (e.g. **47546108407** on **#305**) | QA | QA passed |
| 2026-11-30–12-06 | **`Comparison Guards` on Vercel deploy** — mixed **failure**/**success** during Dec 5 PR stack; **success** after **#305** production deploy (**47555695304**) | QA | QA passed |
| 2026-11-30–12-06 | **`Customer promise audit` schedule** — nightly **failure** Dec 1–4 (**47450579011** … **47491973175**) | QA | Blocked |
| 2026-11-30–12-06 | **No probe PR merges** — stale stack **#276**, **#255**, **#243**, … still open; ingest freshness not advanced via Loop 7 merge path | Infrastructure | Blocked |
| 2026-11-30–12-06 | Weekly work database — **#282** open (Nov 23–29); consolidates **#207**/**#218**/**#225**/**#235**; this run on `cursor/work-database-nov-30-dec-6` | Research | In progress |
| 2026-11-30–12-06 | **PR #301 open** — decision follow-up email after records/tour request (Loops template + Sunday step; blocked on `LOOPS_DECISION_FOLLOWUP_ID`) | Deployment | In progress |
| 2026-11-30–12-06 | **Facility Watch Premium** — operator QA still pending; **#301** extends promise ledger | QA | In progress |
| 2026-11-30–12-06 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed (+ new decision-followup template per **#301**) | Deployment | Blocked |

### Week patterns (2026-11-30 → 2026-12-06)

**Dominant work types:** Development (~70%), QA (~12%), Infrastructure (~10%), Research (~5%), Deployment (~3%).

**Themes:**
1. **Loop 16 — Facts-first Phase 1 + performance (new)** — strip unverifiable claims (**#295**, **#299**) → guard comparison layers (**#302**, **#286**) → licensed-home listing breadth (**#289**, **#296–#298**, **#287**) → snapshot precompute + stale-OK read path (**#294**, **#303**, **#304**) → edge caching + geo gate (**#297**, **#305**). Manual: reviewer copy sign-off, WA letter queue (**#291**). Automatable: **Comparison Guards** on every production deploy (shipped); nightly snapshot cache job (red **47540610691**).
2. **Texas reversible hide** — **#300** 404 until TULIP-backed record depth catches up (**#269** ingest from prior week); aligns YMYL with thin-state policy without deleting data.
3. **Washington ingest depth** — **#290** OCR + **#291** human review queue for 55 letters; extends Nov WA sprint (**#256–#258**).
4. **Loop 7 idle on merges** — zero probe merges while product sprint ships; regulator freshness decoupled again (contrast Nov 23–29 baseline-on-`main` path).
5. **Loop 8 `schedule` still red** — Nov 29 **46284685462** **failure** (**fifth** Sunday); last green scan remains **45909464140** (Nov 26 `workflow_dispatch` after **#254**).
6. **`validate.yml` green; promise audit +7 nights** — merge CI healthy; Supabase promises vs Loops drift unchanged; **#301** wires follow-up sender into audit ledger when merged.

**Emerging loops / sub-patterns:**
- **Loop 16** (documented above) — repeatable **audit → claim removal → snapshot ISR → deploy guards** for YMYL directory pages.
- **Decision follow-up** (**#301**) — records/tour capture → Sunday scan step → Loops “Decision follow-up” template (MO/CO/TX walls preserved). Manual: create template + secret. Automatable: already gated to skip send when secret missing.
- **Reinforced:** heavy product weeks can run **without** closing probe PR debt or Sunday **schedule** scans.

**Resolved from prior week:**
- Nov 29 **schedule** scan — completed **failure** (~4h; was TBD at Nov 29 automation).
- Inspection-fidelity items **#277–#281** extended into on-page facts-first enforcement this week.

**New blockers / escalations:**
- **Nightly snapshot cache** **47540610691** — fix cron path after **#304** incremental rebuild.
- **Comparison Guards** — tune false failures on preview deploys (several Dec 5 reds before green).
- Open ingest/citation follow-ups **#259–#261**, **#273**, **#278–#279**, **#288** (no inspection records empty state).

**Open / blocked (carried forward):**
- Batch-close probe stack; adopt standing probe PR (**#239**).
- Merge docs (**#207**/**#218**/**#225**/**#235**/**#282** superseded by this PR); merge **#239**/**#301** when ready.
- Fix **schedule** weekly scan (**46284685462** + prior); **`Customer promise audit`**; Loops magnets + decision-followup template.
- Migration `0047_hub_content.sql`; hidden AEO **#199–#200**; Facility Watch Premium QA; TMT **#208**; Layer 0 **`ee312af`**.

### Month context (2026-11-06 → 2026-12-06)

Early Nov ended the **`validate.yml` drought** and shipped state/AEO depth (**#198–#206**). Mid-Nov mixed **ingest freeze** with discovery graph work (**#214–#234**). Nov 23–29 delivered **record inspection-fidelity + operator-confirm** merges (**#236–#281**) and the first **green** matrix scan in five weeks (**#254** / **45909464140**). Nov 30–Dec 6 **pivoted to Phase 1**: families see **only source-backed facts**, full licensed-home counts, faster cached pages, and **TX hidden** until records justify publication — **without** resolving Sunday **schedule** failures or probe PR debt. Net learning: **YMYL hardening and ISR can ship at high cadence in parallel with red Loop 8 `schedule` and stale probes**; **Comparison Guards** adds a new deploy-time safety net beyond **Loop 4**. Progress vs Nov 29: **`main` merges −11** (thirty-two → twenty-one) but **higher** average blast radius per PR; promise audit **+4** failures; Sunday scan **+1** failure.

---

## Week of 2026-11-23 → 2026-11-29

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-11-29 | Sunday work-database automation — triggered 13:01 UTC; **no** Nov 29 `schedule` **Weekly state source scan** in GHA yet (prior **schedule** **45039897772** Nov 22 **failure** ~7h57m; **workflow_dispatch** **45909464140** Nov 26 **success** ~1h22m after **#254**) | Research | In progress |
| 2026-11-28 | **PR #281 merged** — name citation window on facility profiles; stop ranking that phrase | Development | Shipped |
| 2026-11-28 | **PR #280 merged** — directory ingests: license-first match; do not overwrite publish decisions | Infrastructure | Shipped |
| 2026-11-28 | **PR #277 merged** — show inspection dates and citation counts only when source supports them | Development | Shipped |
| 2026-11-27 | **PR #275–#274 merged** — CO event keys + document URLs; WA WAC dedupe; IL/CO visit id acceptance | Infrastructure | Shipped |
| 2026-11-27 | **PR #272–#271 merged** — prior-operator inspections under prior name; AZ Directed Care only at license level | Development | Shipped |
| 2026-11-27 | **PR #270 merged** — backfill inspection date, source URL, citation count (WA, IL, UT, CO, PA) | Infrastructure | Deployed |
| 2026-11-27 | **PR #269 merged** — Texas inspections from public TULIP portal by license number | Infrastructure | Deployed |
| 2026-11-27 | **PR #268 merged** — report-only quality gate for headlines and indexability | QA | Shipped |
| 2026-11-27 | **PR #267 / #266 / #265 merged** — restore citation-hook + inspection-record titles; list all live homes on city hubs | Development | Deployed |
| 2026-11-27 | **PR #264–#262 merged** — WA dementia acceptance credential; second-tier dementia homes; stop treating AFH dementia specialty as memory care | Development | Deployed |
| 2026-11-27 | Nightly probe — **PR #276 open** (2026-11-27 cron); **#255** / **#243** MN pending stack still open | Infrastructure | In progress |
| 2026-11-26 | **PR #258 merged** — fix summary refetch writes; align last-inspection dates | Infrastructure | Shipped |
| 2026-11-26 | **PR #257 merged** — manual workflow to refetch inspection summaries by facility ID | Infrastructure | Shipped |
| 2026-11-26 | **PR #256 merged** — WA display audit: licensed city, inspection dates, memory-care wording, successor licenses | QA | Research complete |
| 2026-11-26 | **PR #254 merged** — fix Sunday PA/UT scan failures; cut Washington runtime → GHA **45909464140** (`workflow_dispatch`, **success** ~1h22m) | Infrastructure | QA passed |
| 2026-11-26 | **PR #253–#250 merged** — CA CDSS watch later-posted reports; live license status; closed-home guard; new-owner redirects; CDSS 983 memory-care basis; Search Console CTR + Venmo removal | Development | Deployed |
| 2026-11-26 | **PR #252 / #251 / #249 merged** — sitemap gaps, IJ labels, memory-care basis, license status; city hub upgrades (SD, St. Paul, KC, Portland) | Development | Deployed |
| 2026-11-26 | Nightly probe — **PR #255 open** (2026-11-26 cron) | Infrastructure | In progress |
| 2026-11-25 | **PR #248 merged** — home confirm form for operator outreach | Development | Shipped |
| 2026-11-25 | **PR #246 / #245 merged** — city hub template; AZ two-level memory-care badge; live counts, derived last-inspection dates, citation windows | Development | Deployed |
| 2026-11-25 | **PR #244 / #242 / #240 merged** — operator confirm stack: phone override survives refresh; home-confirmed card; confirm form on **#242** | Development | Shipped |
| 2026-11-25 | Nightly probe — **PR #243 open** (MN delta); **#241** no-data (2026-11-24) open | Infrastructure | In progress |
| 2026-11-23 | On **`main`** — commit **6e123df**: record 2026-11-23 cron probe; refresh ingest baselines after Nov 22 Sunday GHA **45039897772** | Infrastructure | Shipped |
| 2026-11-22 | **PR #237 / #236 merged** — full-report links on profiles + city cited-visits block; split facility sitemap by state; floor profile/hub `lastmod` at template release | Development | Deployed |
| 2026-11-22 | Scheduled weekly scan GHA **45039897772** (`schedule`, workflow **failure** ~7h57m) — fourth consecutive Sunday **failure**; baselines synced on `main` **6e123df** | Infrastructure | Blocked |
| 2026-11-23–29 | **Largest merge week on record** — **thirty-two** `main` merges (**#236–#281** span; **#239** repo cleanup still open) | Development | Deployed |
| 2026-11-23–29 | **`validate.yml` on `main`** — **success** on every merge push (e.g. **46109471541** on **#281**) | QA | QA passed |
| 2026-11-23–29 | **`Customer promise audit` schedule** — nightly **failure** Nov 23–27 (**45309095330** … **46081371733**) | QA | Blocked |
| 2026-11-23–29 | Ingest probes **#231–#226** still open; new nightly chain **#241–#243**, **#255**, **#276** — MN pending ingest; **#231** baseline superseded by **6e123df** on `main` | Infrastructure | Blocked |
| 2026-11-23–29 | Weekly work database — **#235** open (Nov 16–22); consolidates **#207** / **#218** / **#225**; this run on `cursor/work-database-nov-23-29` | Research | In progress |
| 2026-11-23–29 | **Facility Watch Premium** — operator QA still pending; **#239** documents smoke-test false positives | QA | In progress |
| 2026-11-23–29 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed | Deployment | Blocked |

### Week patterns (2026-11-23 → 2026-11-29)

**Dominant work types:** Development (~55%), Infrastructure (~30%), QA (~10%), Research (~3%), Deployment (~2%).

**Themes:**
1. **Inspection fidelity sprint** — ingest fixes across TX (**#269**), five-state backfill (**#270**), license-safe directory merge (**#280**) → YMYL display gates (**#277**) → profile/hub titles and citation windows (**#265–#267**, **#281**). Manual: spot-check fixtures per state. Automatable: golden-file regression on `facility_snapshot` fields.
2. **Operator-confirmed facts (new sub-pattern)** — phone override (**#240**) → home-confirmed Supabase card (**#242**/**#244**) → outreach confirm form (**#248**). Manual: operator replies. Automatable: merge-time preservation tests (**#280**).
3. **Loop 7/8 partial recovery** — **#254** unblocks PA/UT/WA; **45909464140** first green weekly scan since Oct **40270895803**; Nov 22 **schedule** **45039897772** still **failure**; baselines land on `main` without probe PR merge (**6e123df**).
4. **California reliability** — **#250**/**#253** live CDSS status, closed-home guard, late-posted watch reports; complements Nov Loop 8 CA quiet-scan work.
5. **Washington YMYL** — dementia credential tier (**#262–#264**), display audit **#256** → refetch workflow **#257**/**#258**.
6. **`validate.yml` stays green** — thirty-two merges, all **Data Validation** success; **`Customer promise audit` +7 nights** red.

**Emerging loops / sub-patterns:**
- **Summary refetch** — `workflow_dispatch` by facility ID (**#257**) → DB write fixes (**#258**) → optional cron. Manual: pick facility IDs after audit. Automatable: queue from WA display audit findings.
- **Reinforced:** Sunday **schedule** can **fail** while operator **dispatch** after merge (**#254**) succeeds — two paths on Loop 8.

**Resolved from prior week:**
- Nov 22 Sunday scan **45039897772** — completed **failure** (~7h57m; was “not yet in GHA” at Nov 22 automation).
- Discovery graph **#227–#234** — extended into hub/sitemap/inspection depth this week (**#236–#237**, **#245–#246**).

**New blockers / escalations:**
- Nov 29 **schedule** scan outcome TBD at automation time.
- **Thirteen+** stale probe PRs (**#217–#231**, **#241–#243**, **#255**, **#276**) — **#239** recommends batch-close; nightly bot still opens new PRs.
- Open follow-ups **#259–#261**, **#273**, **#278–#279** (citation counts, city hubs batch 3, PA PDF, summarizer prompts).

**Open / blocked (carried forward):**
- Batch-close superseded probes; merge or abandon **#231** after **6e123df**.
- Merge docs (**#207**/**#218**/**#225**/**#235** superseded by this PR); merge **#239** when ready.
- Migration `0047_hub_content.sql`; Loops magnets; hidden AEO **#199–#200**; Facility Watch Premium QA; fix **Customer promise audit**; TMT **#208**; Layer 0 **`ee312af`**.

### Month context (2026-10-30 → 2026-11-29)

Late Oct **#187** turned `validate.yml` green and unlocked an AEO/state ship wave (**#198–#206**). Nov 2–15 mixed facility YMYL depth with ingest freeze and red Sunday scans. Nov 16–22 restarted discovery/AEO (**#214–#234**). Nov 23–29 **proved** the team can run a **record merge cadence** on inspection correctness, operator confirmation, and CA/WA reliability **without** closing the promise-audit or **schedule**-scan failures. Net learning: **baselines can advance on `main` commits** when probe PRs stall; **workflow_dispatch** scan success (**#254**) is now the reliable Loop 8 path while **schedule** remains red. Progress vs Nov 22: **`main` merges +22** (ten → thirty-two in-window); first green matrix scan in five weeks; probe PR debt worsened; promise audit **+7** failures.

---

## Week of 2026-11-16 → 2026-11-22

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-11-22 | Sunday work-database automation — triggered 13:04 UTC; **no** Nov 22 `Weekly state source scan` run in GHA yet (prior **schedule** scan **43727623295** Nov 15 **failure** ~6h50m) | Research | In progress |
| 2026-11-20 | **PR #234 merged** — facility module on every guide; Microsoft Clarity conversion events; analytics on production host only | Development | Deployed |
| 2026-11-20 | **PR #233 merged** — one rank phrase; live counts in tour questions; label hub averages (YMYL stat consistency) | Development | Shipped |
| 2026-11-20 | **PR #232 merged** — city browse pages canonical to city hub; other-city links; Medi-Cal county link fixes | Development | Shipped |
| 2026-11-19 | **`Customer promise audit` schedule** — **failure** **44826303955** | QA | Blocked |
| 2026-11-17 | **PR #230 merged** — listed prices as bands (Caring.com, SeniorAdvisor); “Costs” in titles | Development | Shipped |
| 2026-11-17 | **PR #229 merged** — lookup box on how-to-check pages; titles match searched words | Development | Deployed |
| 2026-11-17 | **PR #228 merged** — full citation text on per-home `/inspections`; profiles show summaries only | Development | Deployed |
| 2026-11-17 | **PR #227 merged** — link every home from its city page; related homes = geographically nearest | Development | Deployed |
| 2026-11-16 | **PR #216 merged** — read Arizona plan pages instead of `View` stub | Development | Shipped |
| 2026-11-16 | **PR #215 merged** — Colorado plans with break before each heading | Development | Shipped |
| 2026-11-16 | **PR #214 merged** — stop grading homes when state records no severity | Development | Shipped |
| 2026-11-16 | Nightly probe — sync baselines after Sunday GHA **43727623295** — **PR #231 open** (`validate.yml` **success** **43976682853**); **no** new OR/MN source delta | Infrastructure | In progress |
| 2026-11-15 | Scheduled weekly scan GHA **43727623295** (`schedule`, workflow **failure** ~6h50m) — third consecutive Sunday **failure**; **#231** documents OR/MN/AZ/WA/PA/UT rows still ingested | Infrastructure | Blocked |
| 2026-11-16–22 | **Discovery + AEO sprint** — **ten** `main` merges (**#214–#216**, **#227–#234**) after **nine-day** freeze (Nov 7→16); Vercel production deploy on each push | Development | Deployed |
| 2026-11-16–22 | **`validate.yml` on `main`** — **success** on every product merge (**43818830201** … **44659606050**) | QA | QA passed |
| 2026-11-16–22 | **`Customer promise audit` schedule** — nightly **failure** Nov 16–20 (**43981107322** … **44826303955**) | QA | Blocked |
| 2026-11-16–22 | Ingest probes **#224–#226** still open; **#231** supersedes for post-Sunday baselines — operator merge optional until OR posts after **2026-11-10** or MN insertDate moves | Infrastructure | In progress |
| 2026-11-16–22 | Weekly work database — **PR #225** open (Nov 9–15); superseded by this run on `cursor/work-database-nov-16-22` | Research | In progress |
| 2026-11-16–22 | **Facility Watch Premium** — operator QA (controlled purchase + concierge fulfillment) still pending | QA | In progress |
| 2026-11-16–22 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed | Deployment | Blocked |

### Week patterns (2026-11-16 → 2026-11-22)

**Dominant work types:** Development (~85%), QA (~8%), Infrastructure (~5%), Research (~2%).

**Themes:**
1. **Nine-day merge drought ended** — **#214–#216** landed Nov 16; **#227–#234** Nov 17–20 — largest product burst since Oct 26 AEO batch (**#198–#206**).
2. **Discovery graph loop (new sub-pattern)** — city linkage (**#227**) → inspection depth page (**#228**) → how-to-check capture (**#229**) → cost-band titles (**#230**) → canonical city browse (**#232**) → stat consistency (**#233**) → guide facility module + Clarity (**#234**). Manual: Ahrefs/Clarity review. Automatable: post-deploy sitemap diff + conversion event contract tests.
3. **Loop 4 green on `main`** — every merge triggers **`Data Validation` success**; **`Customer promise audit` still red** (five more nights) — Supabase `promises` vs Loops drift unchanged.
4. **Loop 7 baseline-without-ingest-merge** — Sunday **43727623295** marks workflow **failure** but **#231** confirms matrix wrote OR/MN/AZ/WA/PA/UT; **#224–#226** stale pending deltas superseded by baseline-only **#231**.
5. **YMYL grading fix** — **#214** + **#216** + **#215** close AZ/CO plan/severity gaps opened by **#212** transparency sprint.
6. **Ingest attention deprioritized** — no OR/MN regulator movement; product shipping did not wait on probe merges (contrast Nov 9–15 freeze).

**Emerging loops / sub-patterns:**
- **Guide → facility conversion** — universal facility module on guides + Clarity events gated to production host (**#234**). Manual: verify events in Clarity dashboard. Automatable: Playwright smoke on guide pages with module + event payload fixtures.
- **Reinforced:** Sunday **schedule** path can **fail** workflow while per-state ingest steps still land rows — baseline PR (**#231**) is correct response, not stacking **#224–#226**.

**Resolved from prior week:**
- **Nine-day `main` freeze** — broken Nov 16 (**#214–#216**).
- Nov 15 Sunday scan **43727623295** — completed **failure** (~6h50m; was TBD Nov 15 automation).
- Product **#214–#216** — shipped (were open entire Nov 9–15 week).

**New blockers / escalations:**
- Nov 22 Sunday scan outcome TBD at automation time.
- **#224–#226** — stale ingest probe stack; merge **#231** + batch-close older nights to reduce queue noise.

**Open / blocked (carried forward):**
- Merge **#231**; close superseded **#224–#226**, **#217–#223**.
- Merge docs (**#207**/**#218**/**#225** superseded by this PR).
- Migration `0047_hub_content.sql`; Loops magnets; hidden AEO **#199–#200**; Facility Watch Premium QA; fix **Customer promise audit**; TMT **#208**; Layer 0 **`ee312af`**.

### Month context (2026-10-23 → 2026-11-22)

Oct 26 **#187** ended 22 weeks of red `validate.yml`. Late Oct–early Nov shipped state depth (**CO/IL/MO**), AEO guides (**#198–#206**), facility transparency + AI API (**#212–#213**), then a **nine-day** ops-only freeze. Nov 16–22 **proved** product velocity can resume without resolving Sunday scan workflow flags or stale probe stacks — **ten** merges while **#224–#226** age in the queue. Net learning: **ingest freshness decoupled from feature shipping** when regulators stall, but **baseline PRs** (**#231**) still track Sunday matrix reality. Progress vs Nov 15: **`main` merges +10**; open ingest PRs unchanged (**#224–#226** + **#231**); promise audit **+5** failures; dominant work **infrastructure → development**.

---

## Week of 2026-11-09 → 2026-11-15

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-11-15 | Sunday work-database automation — triggered 13:04 UTC; **schedule** scan **43727623295** started ~15:02 UTC same day (**failure** ~6h50m; resolved in Nov 16–22 run) | Research | Research complete |
| 2026-11-14 | Nightly probe — OR source max **2026-11-10** (32 rows) + MN insertDate **2026-11-11** — **PR #224 open** (`validate.yml` **success** **43651842758**) | Infrastructure | In progress |
| 2026-11-13 | Nightly probe — OR +7 / MN insertDate batch — **PR #223 open** (validation green **43524461363**) | Infrastructure | In progress |
| 2026-11-12 | Nightly probe — MN insertDate batch — **PR #222 open** | Infrastructure | In progress |
| 2026-11-11 | Nightly probe — MN insertDate batch — **PR #221 open** | Infrastructure | In progress |
| 2026-11-10 | Nightly probe — MN insertDate batch — **PR #220 open** | Infrastructure | In progress |
| 2026-11-09 | **`Customer promise audit` schedule** — **failure** **42722562256** | QA | Blocked |
| 2026-11-08 | Scheduled weekly scan GHA **42490606983** (`schedule`, workflow **failure** ~7h58m) — second consecutive Sunday **failure** after **41316847867** | Infrastructure | Blocked |
| 2026-11-08 | Nightly probe — OR current after Sunday GHA; MN insertDate batch — **PR #219 open** | Infrastructure | In progress |
| 2026-11-09–15 | **`main` merge drought** — **zero** merges since **#213** / **fa30b86** (Nov 7); **8** nights OR/MN deltas stack **#219–#224** without ingest | Infrastructure | Blocked |
| 2026-11-09–15 | **`validate.yml` on probe PRs** — **success** on **#219–#224** (probe branches green; ingest still blocked on operator merge + matrix) | QA | QA passed |
| 2026-11-09–15 | **`Customer promise audit` schedule** — nightly **failure** Nov 9–13 (**42722562256** … **43508604395**) | QA | Blocked |
| 2026-11-09–15 | Product PRs **#214–#216** (severity/CO/AZ plan UI), **#208** (TMT M0), docs **#207**/**#218**, ingest **#217** still open — **17** open PRs | Development | In progress |
| 2026-11-09–15 | Weekly work database — **PR #207** + **#218** open; superseded by this run | Research | In progress |
| 2026-11-09–15 | **Facility Watch Premium** — operator QA still pending; **#217** OR/MN ingest unmerged | QA | In progress |
| 2026-11-09–15 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed | Deployment | Blocked |

### Week patterns (2026-11-09 → 2026-11-15)

**Dominant work types:** Infrastructure (~75%), QA (~15%), Research (~5%), Development (~5%).

**Themes:**
1. **Loop 7 ingest without merge (eighth day)** — nightly probes document OR/MN backlog (**#219–#224**) but **no** `main` merge since **#217** opened Nov 7; regulator rows age in open PRs while production DB unchanged.
2. **Sunday scan streak red** — **42490606983** (Nov 8) follows Nov 1 **41316847867**; contrasts Oct 26 green **`workflow_dispatch` 40270895803**.
3. **`validate.yml` vs operations** — probe PR CI stays green; **scheduled** matrix + **Customer promise audit** stay red — reinforces Nov 2–8 learning that merge CI ≠ loop CI.
4. **Compounding OR/MN signal** — **#224** surfaces OR through **2026-11-10** (32 facilities) + MN insertDate **2026-11-11**; highest leverage action is merge **#224** (or latest) + post-ingest baseline + Sunday re-scan.
5. **Product stack idle on `main`** — **#212–#213** shipped Nov 7; **#214–#216** await merge while ingest PRs dominate attention.
6. **Doc debt** — two open work-database PRs (**#207**, **#218**); this run consolidates Oct 26 → Nov 15.

**Emerging loops / sub-patterns:**
- **Probe stack without merge** — six consecutive open nights (**#219–#224**) with green validation but no operator merge. Manual: pick newest probe, merge, dispatch matrix, baseline. Automatable: auto-merge when delta + validation green; auto-close superseded **#219–#223** on **#224** merge.
- **Reinforced:** post-Sunday-failure probe narrative (**#219**) documents expected GHA baseline without fixing matrix — needs merge-triggered ingest, not docs-only nights.

**Resolved from prior week:**
- Nov 8 automation completed — **#218** branch documented Nov 2–8 (**still unmerged**).
- **#217** — superseded by **#219–#224** stack for OR/MN (older signal stale).

**New blockers / escalations:**
- **Eight-day** `main` freeze risks family-facing stale OR/MN inspection data — longer than Oct 12–13 gap before **#165** recovery.
- Nov 15 Sunday scan **43727623295** — completed **failure** (resolved Nov 22 run).

**Open / blocked (carried forward):**
- Merge latest probe **#224** (close **#219–#223**, **#217**); then operator matrix ingest + baseline.
- Merge docs (**#207**/**#218** superseded) + product **#214–#216** when ingest unblocked (**#214–#216 shipped Nov 16** — see Nov 16–22 week).
- Migration `0047_hub_content.sql`; Loops magnets; hidden AEO **#199–#200**; Facility Watch Premium QA; fix **Customer promise audit**; Layer 0 **`ee312af`**.

### Month context (2026-10-16 → 2026-11-15)

Oct 26 **#187** ended **22 weeks** of red `validate.yml`. Oct 26–Nov 1 shipped **CO**, **IL/MO**, and **AEO** batch (**#198–#206**). Nov 2–8 shipped facility transparency (**#212–#213**) + California watch hardening on `main`. Nov 9–15 **proved** green probe PR CI can coexist with **zero production merges** and **two** failed **schedule** Sunday scans — OR/MN freshness now depends on operator merge discipline, not automation probes alone. Progress vs Nov 8: open ingest PRs **+5** (**#219–#224**); promise audit **+5** failures; **`main` ships** **none**.

---

## Week of 2026-11-02 → 2026-11-08

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-11-08 | Sunday work-database automation — triggered 13:03 UTC (cron `0 13 * * 0`); prior **schedule** weekly scan **41316847867** (Nov 1) completed **failure** (~8h24m) | Research | In progress |
| 2026-11-07 | **PR #213 merged** — `/api/facilities/` name/license lookup for named AI crawlers; `llms.txt` + selective `robots.txt` allowlist; `noindex` API responses | Development | Deployed |
| 2026-11-07 | **PR #212 merged** — facility plan-of-correction surfaces (PA/OR/UT); PA correction chip + fines; IL fines | Development | Deployed |
| 2026-11-07 | **`main` commits (no PR)** — Facility Watch free when user completes a records request (**5364e8a**); California scan resilience + operator email on failed morning scan (**816c8cb**, **1315d5f**, **fa30b86**) | Infrastructure | Shipped |
| 2026-11-07 | Open product PRs — **#214** skip grading when state has no severity; **#215** CO plan heading breaks; **#216** AZ plan page text vs `View` stub | Development | In progress |
| 2026-11-07 | Nightly probe — OR + MN new source data — **PR #217 open** (ingest pending) | Infrastructure | In progress |
| 2026-11-04–03 | Nightly baseline sync — **PR #209**, **#210**, **#211 open** (Nov 2–4 cron nights; no `main` probe merges) | Infrastructure | In progress |
| 2026-11-02–08 | **`validate.yml` stays green** on **#212**/**#213** merges and Nov 7 CA/Facility Watch pushes | QA | QA passed |
| 2026-11-02–08 | **`Customer promise audit` schedule** — nightly runs **failure** Nov 2–6 (continues Oct 26–30 pattern) | QA | Blocked |
| 2026-11-01 | Scheduled weekly scan GHA **41316847867** (`schedule`, workflow **failure**) — first Sunday scan after **#187**; carried into this reporting week | Infrastructure | Blocked |
| 2026-11-02–08 | Open PR count **1 → 10** — probe/baseline stack **#209–#211**, **#217**; product **#214–#216**; docs **#207**; TMT **#208** | Infrastructure | In progress |
| 2026-11-02–08 | Weekly work database — **PR #207** + **#218** open; superseded by Nov 15 docs run | Research | In progress |
| 2026-11-02–08 | **Facility Watch Premium** — operator QA (controlled purchase + concierge fulfillment) still pending; **free Watch via records path** shipped on `main` | QA | In progress |
| 2026-11-02–08 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed for library magnet email delivery | Deployment | Blocked |

### Week patterns (2026-11-02 → 2026-11-08)

**Dominant work types:** Development (~45%), Infrastructure (~35%), QA (~12%), Research (~5%), Deployment (~3%).

**Themes:**
1. **Facility transparency sprint** — **#212** surfaces state POC/plan/fine fields; **#213** exposes measured serious-findings + plan excerpts to AI crawlers; follow-on **#214–#216** tighten grading and AZ/CO display.
2. **Loop 8 California hardening** — three `main` commits decouple watch delivery from peer-state failure, tolerate CDSS index flicker, and email operator after every scan outcome (extends Oct 26 **#185–#188**).
3. **Loop 7 baseline-without-merge** — **#209–#211** record quiet probe nights; **#217** signals OR/MN ingest pending (contrast Oct 19–25 merge streak).
4. **Nov 1 Sunday scan still red** — **41316847867** fails after Oct 26 green `workflow_dispatch` **40270895803**; scheduled path not yet matching post-**#187** semantics.
5. **Loop 13 / Loop 11 bridge** — records-request unlocks free Facility Watch (**5364e8a**) without reversing Premium path; concierge QA still owner-blocked.
6. **`Customer promise audit` frozen red** — six more nightly failures while `validate.yml` passes; Supabase `promises` vs Loops drift unchanged.

**Emerging loops / sub-patterns:**
- **AI discovery API** — crawler allowlist → `/api/facilities/` lookup → `llms.txt` contract (**#213**). Manual: verify crawler compliance + YMYL null-vs-zero semantics. Automatable: contract tests for `serious_findings` null when unmeasured.
- **State narrative depth** — ingest stores POC text → profile UI (**#212**) → state-specific polish PRs (**#215–#216**). Manual: spot-check PA/OR/UT/IL/AZ fixtures. Automatable: golden-file snapshots per state config.
- **Reinforced:** quiet-probe nights should auto-close or skip PR (**#209–#211** stack) unless baseline delta requires merge.

**Resolved from prior week:**
- Oct 27–Nov 1 missing **schedule** scan — **Nov 1 run recorded** as **41316847867** (**failure**, not absent).
- Sole open PR **#190** — superseded by **#209+** stack (**open count** rose with baseline + product work).

**New blockers / escalations:**
- **#217** — first OR/MN ingest signal since **#184**; needs merge + post-ingest baseline after green matrix.
- Product stack **#214–#216** should land with **#212** QA matrix before AZ/CO go-live polish.

**Open / blocked (carried forward):**
- Merge or close **#207** when this docs PR lands; reconcile **#209–#211** superseded nights.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- 6 Loops magnet templates + Vercel env vars.
- Hidden AEO articles (**#199–#200** subset) + citation panel until public.
- AZ deficiency + MO SOD backfills — in progress.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-10-09 → 2026-11-08)

Oct 12–18 restored partial probe merges (**#165–#168**). Oct 19–25 paired product with ingest (**#176–#181**). Oct 26–Nov 1 **shipped** validation-gate fix (**#187**), first green weekly scan test, **CO** + **IL/MO** + **AEO** batch (**#198–#206**). Nov 2–8 **pivoted** to facility YMYL depth + Loop 8 CA reliability while **schedule** Sunday scan stayed **failure** and promise audit stayed red. Net learning: **CI green ≠ operational loop green** — publishable-record gates fixed merges, but **scheduled** scan + **Loops promise** reconcilers still need owner wiring; **ingest signal returned** on **#217** after probe-merge pause.

---

## Week of 2026-10-26 → 2026-11-01

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-11-01 | Sunday work-database automation — no scheduled `Weekly state source scan` run recorded for **08:00 UTC** cron window (prior success **40270895803** Oct 26 `workflow_dispatch`; last `schedule` event **40194733653** Oct 25 **failure**) | Research | In progress |
| 2026-11-01 | **PR #206 merged** — facility pages as name-search canonical; slimmer city hubs; publish inspection how-to guides (**#201** content) | Development | Deployed |
| 2026-10-31 | Follow-up on **main** — keep facility phone off mobile address line (commit **df33f72**) | Development | Shipped |
| 2026-10-31 | **IL + MO release on `main`** — plain-English inspection summaries published (merge **2748189** / **c0fdde9**; parity work in `docs/drafts/illinois-missouri-parity-audit.md`) | Development | Deployed |
| 2026-10-31 | **PR #205 merged** — Colorado AL + nursing home ingest; national directory opened after preview check | Development | Deployed |
| 2026-10-31 | **PR #204 merged** — serious-citation report omits states without a measured serious-citation count | Development | Shipped |
| 2026-10-31 | **PR #203 merged** — deepen eight live AEO articles (FAQPage, direct answers, live inspection counts) | Development | Deployed |
| 2026-10-31 | **PR #198–#202 merged** — AEO editorial batch: approval gate (`published=false` until reviewed), serious-citation report + explainer, designation + how-to-check guides (some still hidden pending approval) | Development | Shipped |
| 2026-10-30 | **PR #197 merged** — live state counts (homes, inspections, serious citations) on `/data` | Development | Deployed |
| 2026-10-30 | **PR #196 merged** — show state-file basis for memory-care designation on facility profiles | Development | Deployed |
| 2026-10-29 | **PR #195 merged** — sitemap index `lastmod` from page signals; drop empty Arizona hubs from index | Development | Shipped |
| 2026-10-28 | **PR #191–#194 merged** — Washington pipeline: AFH records hold, compliance flags + AZ empty-hub noindex, apostrophe-safe doc links, report → visit display | Development | Shipped |
| 2026-10-26 | **PR #189 merged** — memory-care review queue advances to next unreviewed home after save | Development | Shipped |
| 2026-10-26 | **PR #188 merged** — California watch notes held until Sunday scan completes | Infrastructure | Shipped |
| 2026-10-26 | **PR #187 merged** — data-quality gates: fail checks only when **published** record is wrong; **`validate.yml` green on `main` from first merge forward** | QA | QA passed |
| 2026-10-26 | Post-**#187** `workflow_dispatch` weekly scan GHA **40270895803** (~3m24s, workflow **success**) — first green Loop 8 path since Jul ledger upgrade | Infrastructure | QA passed |
| 2026-10-26 | **PR #186 merged** — resume California checks from Mac; surface quiet visits in reporting | Infrastructure | Shipped |
| 2026-10-26 | **PR #185 merged** — treat quiet regulator week as successful state scan (honest-state-scans) | Infrastructure | Shipped |
| 2026-10-26 | **PR #184 merged** — cron probe MN insertDate +4 (10/25 batch); merge-triggered scan **40262771711** **cancelled** (superseded by quality-gate work) | Infrastructure | Shipped |
| 2026-10-26 | **PR #183 merged** — stop stamping unchanged sitemap URLs with generation-day `lastmod` | Development | Shipped |
| 2026-10-26 | **PR #182 merged** — weekly work database (Oct 19–25); closes doc debt from open **#169** | Research | Shipped |
| 2026-10-26 | Nightly probe — MN MDH unchanged, no ingest — **PR #190 open** (sole open PR) | Infrastructure | Shipped |
| 2026-10-26–11-01 | **Probe merge cadence paused** — one probe merge (**#184**) then five nights with **#190** only (no new MN/OR delta merged) | Infrastructure | Shipped |
| 2026-10-26–11-01 | **`Customer promise audit` schedule** — daily runs **failure** Oct 26–30 (**40394509593** … **41118624571**); distinct from green `validate.yml` | QA | Blocked |
| 2026-10-26–11-01 | **Stale PR debt cleared** — open PRs **30 → 1** (**#190**); superseded probe stack **#154–#172** closed or merged without batch automation doc | Infrastructure | Shipped |
| 2026-10-26–11-01 | Weekly work database — this run on `cursor/work-database-review-320d` | Research | In progress |
| 2026-10-26–11-01 | **Facility Watch Premium** — operator QA (controlled purchase + concierge fulfillment) still pending | QA | In progress |
| 2026-10-26–11-01 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed for library magnet email delivery | Deployment | Blocked |
| 2026-10-26–11-01 | **AEO citation panel** — blocked until approved articles go public (noted in **#202** merge context) | Research | Blocked |

### Week patterns (2026-10-26 → 2026-11-01)

**Dominant work types:** Development (~65%), Infrastructure (~15%), QA (~10%), Research (~5%), Deployment (~5%).

**Themes:**
1. **Loop 4 unblocked** — **#187** ended **22 weeks** of red `validate.yml` on `main` (was **31/37**); merges **#188–#206** mostly green; lone post-fix failure on **#191** merge run **40609956560** (transient).
2. **Loop 8 first green scan** — **40270895803** after quality-gate + honest-scan semantics (**#185–#187**); Oct 25 schedule **40194733653** still **failure**; **no** new `schedule` scan Oct 27–Nov 1 at automation time.
3. **Product sprint (AEO + GEO + states)** — **15** feature merges (**#183–#206** excluding **#184** probe): WA compliance, indexing recovery, `/data` stats, eight-article depth, CO launch, IL/MO summaries, facility SEO canonicals.
4. **Loop 7 probe throttle** — ingest probes continue (**#190** no-data) but merges stop after **#184** (contrast Oct 19–25 nine probe merges).
5. **Editorial publish sub-loop** — **#198** approval gate → draft guides/reports (**#199–#202**) → deepen live set (**#203**) → ship public guides via **#206**; manual approval still gates hidden articles.
6. **Subscriber promise audit red** — scheduled audit workflow fails nightly while `validate.yml` passes; reconcile promises vs Loops delivery remains operator-driven (**#178–#179**).

**Emerging loops / sub-patterns:**
- **AEO article ship** — author draft → `published=false` → review UI → approve → sitemap + citation panel eligible → FAQ/schema pass (**#203**). Manual: editorial approval + citation panel rerun. Automatable: approve → auto-run citation panel + sitemap ping checklist.
- **Multi-state narrative release** — IL/MO summarization + publish recompute on `main` without a numbered PR (parity doc → operator merge). Manual: FOIA/SOD QA, `ERRORS.md` guardrails for IL rule numbers.
- **Reinforced:** post-**#187** weekly scan can succeed without fixing every legacy L5 debt if published-record gates pass.

**Resolved from prior week:**
- Oct 25 schedule **40194733653** — completed **failure** (was queued at Oct 25 automation).
- **#169** / open Oct 19–25 doc PR — superseded by merged **#182**.
- One-state scan experiments — superseded by **#185–#187** + green dispatch test **40270895803**.

**New blockers / escalations:**
- Nov 1 **08:00 UTC** Sunday scan absent from GHA at **13:00 UTC** — confirm cron + **#188** gating still fire on `schedule`.
- **Customer promise audit** — five consecutive nightly failures; likely drift vs Supabase `promises` / Loops sends.
- Hidden AEO articles (**#199–#200** subset) + citation panel until public.

**Open / blocked (carried forward):**
- **#190** — close when superseded or merge if MN signal returns.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- 6 Loops magnet templates + Vercel env vars.
- AZ deficiency backfill (`--mode deficiencies`) — in progress.
- MO SOD remaining backfill — rule-text-only rows.
- Facility Watch Premium — operator QA.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-10-02 → 2026-11-01)

Oct 5–11 **proved** probe-without-merge debt (**#149–#160**). Oct 12–18 **partial recovery** (**#165–#168**). Oct 19–25 **proved** product + probe coexistence (**#176–#181**). Oct 26–Nov 1 **proved** quality-gate refactor unlocks CI + first successful watch scan while shipping **CO**, **IL/MO** narratives, and **AEO** depth. Net learning: **published-record validation** was the real Loop 4 blocker, not missing fixes for every scraper freshness edge; **merge-triggered full matrix** still optional when probes quiet (**#190**). Progress vs Oct 25: open PRs **−97%** (30→1); validation **red→green**; Loop 8 **failure→success** on test dispatch; dominant work **infrastructure→editorial/GEO**.

---

## Week of 2026-10-19 → 2026-10-25

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-10-25 | Scheduled weekly scan GHA **40194733653** (~12:48 UTC `schedule`, workflow **failure**); Oct 18 schedule **39126360904** also **failure** | Infrastructure | Blocked |
| 2026-10-24 | **PR #181 merged** — cron probe MN insertDate +4 (10/24 batch); merge-triggered weekly scan GHA **40141232559** (workflow **failure**; L5/notify pattern) | Infrastructure | Shipped |
| 2026-10-24 | Post-ingest baseline sync on probe branch — commit **b136c98** (post-GHA baselines + MN pending signal) | Infrastructure | Shipped |
| 2026-10-24 | **PR #180 merged** — public records offer + decision guide on library/facility surfaces; Orange County watch path; journey-stage migration **0066**; admin promises UI — **no** new mailing-list launch | Development | Deployed |
| 2026-10-24 | **PR #179 merged** — resend guide emails Loops failed to deliver; `Send owed guide emails` workflow_dispatch runs **success** (04:39–04:40 UTC) after sender fix commit **fe29b09** | Deployment | Shipped |
| 2026-10-24 | **PR #178 merged** — record each subscriber “promise” (magnet/offer commitment) in Supabase separately from Loops audience | Development | Shipped |
| 2026-10-24 | Weekly scan experimentation — multiple `workflow_dispatch` scan failures + push **“one-state scan without alerting on skipped states”** (still red; operator debugging) | Infrastructure | In progress |
| 2026-10-23 | **PR #177 merged** — cron probe MN insertDate 10/23; merge-triggered scan GHA **40037764267** (**failure**) | Infrastructure | Shipped |
| 2026-10-23 | **PR #176 merged** — paginate sitemap facility queries; fix hub `lastmod` truncation (**#176**) | Development | Shipped |
| 2026-10-22 | **PR #175 merged** — cron probe OR +1 / MN insertDate +6; GHA **39869381725** (**failure**) | Infrastructure | Shipped |
| 2026-10-22 | **PR #174 merged** — post-ingest baselines after GHA **39691195690** (OR/MN) — commit **55c4c6f** | Infrastructure | Shipped |
| 2026-10-21 | **PR #173 merged** — cron probe OR +5, MN insertDate +2; merge-triggered scan GHA **39691195690** (~13h, workflow **failure**) | Infrastructure | Shipped |
| 2026-10-20 | Nightly probe — no new inspection data — **PR #172 open** (not merged) | Infrastructure | Shipped |
| 2026-10-19 | Nightly probe — no new inspection data — **PR #171 open** (not merged) | Infrastructure | Shipped |
| 2026-10-19–25 | **Sustained probe merge cadence** — **nine** merges (**#173–#181**) after Oct 18 **#170**; Oct 19–20 **two-night** gap with open no-data probes only | Infrastructure | Shipped |
| 2026-10-19–25 | **Product cadence returns** — **#176–#180** (SEO sitemap, subscriber promises, email recovery, records offer) — first multi-PR feature week since **#144** (Sep 27) | Development | Shipped |
| 2026-10-19–25 | **Post-ingest baseline sub-loop active** — **#174** + direct baseline commits (**b5bf562**, **b136c98**) tied to GHA **39691195690** / Oct 24 probe | Infrastructure | Shipped |
| 2026-10-19–25 | Stale probe stack **#154–#164**, **#169–#172** still open — **30** open PRs (down from **50** Oct 18; not batch-closed) | Infrastructure | Blocked |
| 2026-10-19–25 | `validate.yml` on push/PR — **still failing** (**21st week red**): **31/37** unchanged; all product + probe merges fail Data Validation in ~20s | QA | Blocked |
| 2026-10-19–25 | Weekly work database — **PR #169** superseded; shipped as **PR #182** (Oct 26) | Research | Shipped |
| 2026-10-19–25 | **Facility Watch Premium** — operator QA (controlled purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-10-19–25 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed for library magnet email delivery (records offer ships without list launch) | Deployment | Blocked |

### Week patterns (2026-10-19 → 2026-10-25)

**Dominant work types:** Infrastructure (~55%), Development (~30%), Deployment (~8%), QA (~5%), Research (~2%).

**Themes:**
1. **Loop 7 cadence strongest since Sep** — daily probe merges Oct 21–24 (**#173–#181**); Oct 19–20 no-data nights stay open (**#171–#172**) instead of merging noise.
2. **Product + growth work unblocked** — subscriber promises decoupled from Loops (**#178**); owed guide emails cleared via dedicated workflow (**#179**); records/decision-guide offer live without mailing list (**#180**).
3. **Loop 8 unchanged** — every merge-triggered scan (**39691195690**, **39869381725**, **40037764267**, **40141232559**) completes **failure** (L5); alert dispatch skipped; Oct 24 one-state scan experiments still failing.
4. **SEO infrastructure ship** — **#176** fixes sitemap facility pagination / hub `lastmod` (supports Loop 5 automation backlog).
5. **Validation CI frozen (Loop 4)** — **21st** week at **31/37**; red CI no longer blocks merge discipline (product merges land anyway).
6. **Stale PR debt improving slowly** — open count **50 → 30** without explicit batch-close; superseded **#154–#164** chain still noisy.

**Emerging loops / sub-patterns:**
- **Subscriber promise fulfillment** — Supabase commitment row (**#178**) → `Send owed guide emails` workflow_dispatch → Loops sender/domain fix (**#179**) → on-site records offer (**#180**). Manual: workflow dispatch + Loops template/sender approval. Automatable: nightly reconcile Loops delivery vs `promises` table.
- **Reinforced:** post-ingest baseline PR or direct `main` commit after known GHA ID (**#174**, **b136c98**).

**Resolved from prior week:**
- Oct 18 Sunday scan **39126360904** — completed **failure** (was in progress at Oct 18 automation).
- **12-day merge drought** — superseded by Oct 14–24 streak (carried from prior week; sustained this week).

**New blockers / escalations (resolved Oct 26):**
- Oct 25 scan **40194733653** — **failure** (see Oct 26–Nov 1 week).
- One-state weekly scan mode — resolved via **#185–#187** + green scan **40270895803**.

**Open / blocked (carried forward):**
- Batch-close superseded probes **#154–#164**, **#169** (when this docs PR merges), and no-data **#171–#172** if superseded by later nights.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before library magnet emails deliver (distinct from records offer).
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-09-25 → 2026-10-25)

Sep 22–26 **proved** nightly merges + baseline chain (**#134–#143**). Sep 29–Oct 13 **proved** probe-without-merge accumulation. Oct 14–17 **proved** recovery (**#165–#168** + baselines). Oct 19–25 **proved** merge discipline can coexist with product shipping: **#176–#180** while probes **#173–#181** keep OR/MN fresh. Net learning: **Loops is not the system of record** for subscriber commitments — DB promises + manual resend workflow closes delivery gaps; **L5 + 31/37 still do not gate merges** but still block Loop 8 alerts. Progress vs Oct 18: open PRs **−40%**; first growth surfaces since Sep; validation week count **+1**; alert dispatch still zero on failed scans.

---

## Week of 2026-10-12 → 2026-10-18

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-10-18 | Sunday work-database automation — scheduled weekly scan GHA **39126360904** in progress at 13:01 UTC (MN L5 post-ingest failed ~9m; other matrix jobs still running) | Research | In progress |
| 2026-10-17 | **PR #168 merged** — cron probe MN insertDate +9 (posting-delay batch); OR unchanged; merge-triggered weekly scan GHA **39077680657** (~13h12m, workflow **failure**; CA ~6h; L5/notify pattern) | Infrastructure | Shipped |
| 2026-10-17 | Post-ingest baselines on `main` after GHA **39077680657** (MN +6) — commit **6842e99**; Data Validation **39079328923** ~20s **failure** | Infrastructure | Shipped |
| 2026-10-17 | Post-ingest baselines on `main` after GHA **38979452110** (OR/MN) — commit **5aed74e** | Infrastructure | Shipped |
| 2026-10-16 | **PR #167 merged** — cron probe OR +1 (max 10/14), MN insertDate +4; GHA **38979452110** (~13h49m, workflow **failure**) | Infrastructure | Shipped |
| 2026-10-15 | **PR #166 merged** — cron probe MN insertDate +5; sync GHA baselines from prior Sunday scan | Infrastructure | Shipped |
| 2026-10-14 | **PR #165 merged** — OR/MN new inspection signal; sync Sunday baselines (**38147163196**) | Infrastructure | Shipped |
| 2026-10-14 | Scheduled weekly state source scan GHA **38147163196** (Oct 11 ~7h21m, workflow **failure**) — logged at #165 merge context | Infrastructure | Blocked |
| 2026-10-12–13 | Nightly probes — no new source data — **PR #163**, **#164 open** (no `main` merges; Validation fail pattern) | Infrastructure | Blocked |
| 2026-10-12–18 | **Merge cadence partially restored** — **four** probe merges (**#165–#168**) after **12-day** drought; still **no** merge Oct 12–13 | Infrastructure | Shipped |
| 2026-10-12–18 | **Post-ingest baseline sub-loop resumed** — direct `main` baseline commits after **#167**/**#168** GHAs (first on `main` since Sep 26 **#143**) | Infrastructure | Shipped |
| 2026-10-12–18 | Stale probe stack **#154–#164** (+ legacy **#76–#153**) remains open — **50** open PRs; superseded nights not batch-closed | Infrastructure | Blocked |
| 2026-10-12–18 | No new product PRs — **#144** (Venmo support, Sep 27) still last feature ship | Development | — |
| 2026-10-12–18 | `validate.yml` on push/PR — **still failing** (**20th week red**): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-10-12–18 | Weekly work database — **PR #161 open** (Oct 5–11 on `cursor/work-database-loops-f0ce`); this run on `cursor/work-database-loops-d5fd` | Research | In progress |
| 2026-10-12–18 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-10-12–18 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-10-12 → 2026-10-18)

**Dominant work types:** Infrastructure (~90%), QA (~5%), Research (~3%), Development (~2%).

**Themes:**
1. **Loop 7 cadence recovery (partial)** — **#165–#168** merged Oct 14–17, ending the Sep 29–Oct 13 merge drought; Oct 12–13 gap shows discipline still uneven vs Sep 22–26 daily streak.
2. **Post-ingest baseline sub-loop active again** — **5aed74e** + **6842e99** on `main` after merge-triggered GHAs **38979452110** / **39077680657**; validates Sep learning that baselines follow merges, not probe cron alone.
3. **Loop 8 unchanged** — every merge-triggered scan and Oct 11 Sunday scan **38147163196** complete **failure**; L5 post-ingest + `Notify admin` failures; alert dispatch skipped; MN failed early on Oct 18 scan **39126360904**.
4. **Validation CI frozen (Loop 4)** — **20th** week at **31/37**; all probe/baseline pushes fail Data Validation in ~20s.
5. **Stale PR debt at scale** — **50** open PRs; **#154–#164** nightly chain mostly superseded by **#165–#168** but never closed; batch-close remains the highest-leverage ops task.
6. **Third+ week ops-only** — no UX ships since **#144**; MN posting-delay batches dominate probe signal.

**Emerging loops:** None new. **Reinforced:** **auto-close superseded probe PRs** when a newer night merges; **auto-merge or nightly merge bot** to prevent **#154–#160**-style stacks; baseline commits can land on `main` without a PR when automation owns the branch.

**Resolved from prior week:**
- **12-day merge drought** broken (**#165–#168**).
- **Post-ingest baseline sub-loop idle since Sep 26** — resumed Oct 17.
- Oct 11 Sunday GHA **38147163196** — completed **failure** (~7h21m).

**New blockers / escalations:**
- **50 open PRs** — review queue noise risks missing real ingest deltas.
- Oct 18 Sunday scan **39126360904** — outcome TBD at automation time (MN L5 already red).

**Open / blocked (carried forward):**
- Batch-close superseded probes **#154–#164** (and legacy **#76–#153**, **#161** after this docs PR merges).
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-09-18 → 2026-10-18)

Sep 22–26 **proved** nightly merges + baseline chain (**#134–#143**). Sep 29–Oct 13 **proved** probe-without-merge accumulation (**#149–#160** open, one merge **#148**). Oct 14–17 **proved recovery is possible**: **#165–#168** + baseline commits **5aed74e**/**6842e99** restore production ingest rhythm without fixing L5 or **31/37**. Net learning: **merge discipline is the throttle** on Loop 7; automation can write baselines to `main` but cannot drain 50 stale PRs without batch-close policy. L5 + validation ceiling unchanged. Progress vs Oct 11: drought ended; baselines unblocked; stale PR count at historic high; no product movement.

---

## Week of 2026-10-05 → 2026-10-11

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-10-11 | Sunday work-database automation — weekly GHA not yet recorded at 13:02 UTC (prior scheduled scan **37205875738** Oct 4, ~9h59m, **failure**) | Research | In progress |
| 2026-10-10 | Nightly probe OR + MN inspection backlog — **PR #160 open** (Data Validation **38093827644** ~17s, **31/37**) | Infrastructure | Blocked |
| 2026-10-09 | Nightly probe OR +8 pending, MN insertDate batch — **PR #159 open** (Validation **38002654697** fail) | Infrastructure | Blocked |
| 2026-10-08 | Nightly probe OR +7, MN insertDate +9 — **PR #158 open** (Validation **37857262968** fail) | Infrastructure | Blocked |
| 2026-10-07 | Nightly probe OR +5, MN posting-delay complaints — **PR #157 open** (Validation **37700304733** fail) | Infrastructure | Blocked |
| 2026-10-06 | Nightly probe MN posting-delay complaint — **PR #156 open** (Validation **37544501315** fail) | Infrastructure | Blocked |
| 2026-10-05 | Nightly probe — no new source data (baseline sync) — **PR #155 open** (Validation **37386557479** fail) | Infrastructure | Blocked |
| 2026-10-04 | Nightly probe OR +5, MN posting-delay — **PR #154 open** (Validation **37242818084** fail); same calendar day as scheduled weekly scan **37205875738** (~9h59m, workflow **failure**) | Infrastructure | Blocked |
| 2026-10-05–11 | **Zero merges to `main`** — last ship **#148** (Sep 29); **12-day** merge drought; active probe stack **#154–#160** atop carryover **#147–#153** | Infrastructure | Blocked |
| 2026-10-05–11 | **Post-ingest baseline sub-loop idle** — no baseline PRs since **#143** (Sep 26); no merge-triggered ingest GHAs | Infrastructure | Blocked |
| 2026-10-05–11 | No product, deployment, or closed-issue activity on `main` | Development | — |
| 2026-10-05–11 | `validate.yml` on push/PR — **still failing** (**19th week red**): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-10-05–11 | Weekly work database — **PR #153 open** (Sep 28–Oct 4); superseded by this run on `cursor/work-database-loops-f0ce` | Research | In progress |
| 2026-10-05–11 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-10-05–11 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-10-05 → 2026-10-11)

**Dominant work types:** Infrastructure (~94%), QA (~4%), Research (~2%).

**Themes:**
1. **Loop 7 merge drought deepens** — seven consecutive nights of probe PRs (**#154–#160**) with **no** `main` merges since **#148** (Sep 29); OR/MN backlog compounds on open branches (Oct 10 PR title explicitly calls out “inspection backlog”).
2. **Post-ingest baseline sub-loop still idle** — no GHA-triggered baseline chain for **15+ days**; production OR/MN freshness decoupled from nightly cron (probe-only).
3. **Loop 8 unchanged** — last merge-triggered scan **36643299129** (Sep 29); Oct 4 scheduled scan **37205875738** completed **failure** (~10h); L5 pattern; alert dispatch skipped.
4. **Validation CI frozen (Loop 4)** — **19th** week at **31/37**; all probe PRs fail Data Validation in &lt;20s.
5. **Third ops-only week** — no feature ships since **#144** (Sep 27).
6. **Stale PR debt at new high** — **#147–#160** active nightly chain plus legacy **#76–#118**; superseding probes never closed when newer night opens.

**Emerging loops:** None new. **Reinforced:** **bulk merge of latest probe (#160)** or nightly merge habit is the only path to drain OR/MN backlog before data SLA risk; **auto-close superseded probe PRs** becomes critical as stack grows.

**Resolved from prior week:**
- Oct 4 Sunday GHA **37205875738** — completed **failure** (was TBD at prior automation run).

**New blockers / escalations:**
- **Seven-night unmerged stack (#154–#160)** on top of **#149–#153** — longest merge gap since Aug; Oct 10 probe labels explicit backlog.
- **12 days** without any `main` merge (product or ingest).

**Open / blocked (carried forward):**
- Merge **newest probe #160** (or bulk-merge **#149–#160** chain) and close superseded **#147–#159**; batch-close stale **#76–#118**, **#123–#128**, **#133**.
- Resume post-ingest baseline PRs after next merge-triggered weekly scan.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-09-11 → 2026-10-11)

Sep 22–26 **proved** sustained nightly merges + baseline sub-loop (**#134–#143**). Sep 29–Oct 11 **proved the inverse**: automation keeps opening probes but **merge discipline** is the bottleneck — **one** merge (#148) then **14+** open nights (**#149–#160**). Scheduled weekly scan **37205875738** (Oct 4) ran without a preceding merge week. Net learning: probe cron **without** merge automation **accumulates** branch debt faster than Sep merge-gap; L5 + **31/37** still block Loop 8 and clean CI. Progress vs Oct 4: gap **widened** (4 → 7 nights in-week, 12 days no merge); no product movement; validation week count +1.

---

## Week of 2026-09-28 → 2026-10-04

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-10-04 | Scheduled weekly state source scan GHA **37205875738** (~9h59m, workflow **failure**); Sunday work-database automation logged prior-week scan **36322101751** (Sep 27) at run time | Infrastructure | Blocked |
| 2026-10-03 | Nightly probe OR +5, MN posting-delay batch — **PR #152 open** (Data Validation **37160646533** ~20s, **31/37** pattern) | Infrastructure | Blocked |
| 2026-10-02 | Nightly probe OR +5, MN — **PR #151 open** (Validation **37076486538** fail) | Infrastructure | Blocked |
| 2026-10-01 | Nightly probe OR +7, MN — **PR #150 open** (Validation **36938935663** fail) | Infrastructure | Blocked |
| 2026-09-30 | Nightly probe OR +2, MN posting-delay batch — **PR #149 open** (Validation **36789133926** fail) | Infrastructure | Blocked |
| 2026-09-29 | **PR #148 merged** — cron probe OR +1 (9/28), MN insertDate +5; merge-triggered weekly scan GHA **36643299129** (~7h20m, workflow failure; L5 post-ingest unchanged) | Infrastructure | Shipped |
| 2026-09-28 | Cron probe — no new inspection source data — **PR #147 open** (draft; Validation **36496204261** fail) | Infrastructure | Shipped |
| 2026-09-28–10-04 | **Merge-gap returns** — only **one** probe merge (#148) after Sep 22–26 daily streak; **#149–#152** stack four nights of OR/MN deltas without `main` ingest | Infrastructure | Blocked |
| 2026-09-28–10-04 | **Post-ingest baseline sub-loop idle** — no new baseline PRs (last **#143** Sep 26); open probes hold freshness commits off `main` | Infrastructure | Blocked |
| 2026-09-28–10-04 | No new product PRs — support ask (#144) remains last feature ship (Sep 27) | Development | — |
| 2026-09-28–10-04 | `validate.yml` on push/PR — **still failing** (**18th week red**): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-09-28–10-04 | Nightly probe drafts **#147–#152** plus legacy **#76–#118, #123–#128, #133** still open | Infrastructure | Blocked |
| 2026-09-28–10-04 | Weekly work database — **PR #145 open** (Sep 21–27); superseded by this run on `cursor/work-database-loops-009a` | Research | In progress |
| 2026-09-28–10-04 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-09-28–10-04 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-09-28 → 2026-10-04)

**Dominant work types:** Infrastructure (~92%), QA (~5%), Research (~3%).

**Themes:**
1. **Loop 7 cadence regression** — after five nightly merges + baseline chain (Sep 22–26), only **#148** (Sep 29) reached `main`; **#149–#152** (Sep 30–Oct 3) each report OR/MN deltas but sit unmerged, recreating the Sep 12–16 gap pattern.
2. **Post-ingest baseline sub-loop stalled** — without merge-triggered GHAs after #148, no companion baseline PRs; production freshness again tracks **owner merge discipline**, not probe cron alone.
3. **Loop 8 unchanged** — GHA **36643299129** (post-#148) completes with workflow `failure`; L5 blocks success; alert dispatch skipped; Loops `submittedAt` debt carried.
4. **Validation CI frozen (Loop 4)** — **18th** consecutive week red at **31/37**; every open probe PR fails validation in &lt;20s.
5. **No product development** — second ops-only week after #144; OR/MN posting-delay batches visible only on open branches.
6. **Stale PR debt worsens** — active queue **#147–#152** atop historical **#76–#118**; batch-close still not done.

**Emerging loops:** None new. **Reinforced:** probe automation without merge automation does not move production — four-night **#149–#152** backlog is a measurable SLA risk before the next bulk Sunday ingest.

**Resolved from prior week:**
- Sep 22–26 daily merge streak **did not sustain** past Sep 29.
- Post-ingest baseline commits on `main` **paused** after #143 (not a regression in tooling — merges stopped).

**New blockers / escalations:**
- **Four-night unmerged probe stack (#149–#152)** — largest since Sep 12–16 gap; likely needs single bulk merge or restored nightly merge habit.
**Open / blocked (carried forward):**
- Merge **#149–#152** (and close/supersede **#147** as appropriate); batch-close stale ingest probe PRs #76–#82, #93, #98–#118 and superseded #123–#128, #133.
- Resume post-ingest baseline PRs after next merge-triggered weekly scan.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks (`ee312af`) not merged.

### Month context (2026-09-04 → 2026-10-04)

Probe merges: **#134–#142** daily streak (Sep 22–26) + baselines **#135–#143** → **#146–#148** (Sep 27–29) → **merge gap** with **#149–#152** open (Sep 30–Oct 3). **#144** (Venmo support) remains the only UX ship since Clearing (#77). Net learning: **baseline sub-loop only runs when merges run**; sustained cadence is fragile; accumulating open probes are a leading indicator before production staleness. L5 + **31/37** validation remain the ceiling on Loop 8 and clean CI. Progress vs Sep 27: one additional merge (#148); post-baseline automation idle; merge discipline regressed; product/support unchanged.

---

## Week of 2026-09-21 → 2026-09-27

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-09-27 | **PR #144 merged** — Venmo support ask after full-record email signup (`SupportAsk.tsx`, QR + amount links, Clarity `support_click`; `@Blake-Jones-11`) | Development | Shipped |
| 2026-09-27 | Data Validation GHA **36295580779** on #144 merge — failed in ~20s (**31/37** pattern unchanged) | QA | Blocked |
| 2026-09-26 | **PR #143 merged** — post-ingest baselines after GHA **36279338857** (OR/MN) | Infrastructure | Shipped |
| 2026-09-26 | **PR #142 merged** — cron probe OR +1, MN insertDate +9; GHA **36279338857** (~7h47m, workflow failed; L5 post-ingest) | Infrastructure | Shipped |
| 2026-09-25 | **PR #141 merged** — post-ingest baselines after GHA **36200310340** (MN) | Infrastructure | Shipped |
| 2026-09-25 | **PR #140 merged** — cron probe MN insertDate +11; GHA **36200310340** (~6h50m, failed) | Infrastructure | Shipped |
| 2026-09-24 | **PR #139 merged** — post-ingest baselines after GHA **36071048626** (OR/MN/IL) | Infrastructure | Shipped |
| 2026-09-24 | **PR #138 merged** — cron probe OR +5, MN insertDate +3; GHA **36071048626** (~6h10m, failed) | Infrastructure | Shipped |
| 2026-09-23 | **PR #137 merged** — post-ingest baselines after GHA **35932265892** (MN) | Infrastructure | Shipped |
| 2026-09-23 | **PR #136 merged** — cron probe MN insertDate +3; GHA **35932265892** (~9h18m, failed) | Infrastructure | Shipped |
| 2026-09-22 | **PR #135 merged** — post-ingest baselines after GHA **35796501505** (OR/MN) — **first baseline commits on `main` since Aug 8** | Infrastructure | Shipped |
| 2026-09-22 | **PR #134 merged** — cron probe OR +1, MN insertDate batch; GHA **35796501505** (~7h3m, failed) | Infrastructure | Shipped |
| 2026-09-21 | Cron probe — no new inspection data — **PR #133 open** (draft) | Infrastructure | Shipped |
| 2026-09-20 | **PR #132 merged** — cron probe MN insertDate +14 (9/19–9/20); triggers weekly ingest (week boundary) | Infrastructure | Shipped |
| 2026-09-21–27 | **Daily probe merge cadence restored** — #134→#142 merged Sep 22–26 (no multi-day gap); pairs with **five post-ingest baseline PRs** (#135–#143) | Infrastructure | Shipped |
| 2026-09-21–27 | **First product ship since Clearing (PR #77)** — family monetization/support surface on full-record capture (#144) | Development | Shipped |
| 2026-09-21–27 | Merge-triggered weekly scans **35796501505**, **35932265892**, **36071048626**, **36200310340**, **36279338857**, **36280390220** — all **completed failure**; per-state ingest runs but L5 blocks workflow success | Infrastructure | Blocked |
| 2026-09-21–27 | `validate.yml` on push — **still failing** (17th week red): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-09-21–27 | Nightly probe drafts **#123–#128, #133** and legacy **#76–#118** remain open despite #132–#142 merges | Infrastructure | Blocked |
| 2026-09-21–27 | Weekly work database — **PR #131 open** (Sep 14–20); superseded by this run on `cursor/work-database-loops-78a1` | Research | In progress |
| 2026-09-21–27 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-09-21–27 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-09-21 → 2026-09-27)

**Dominant work types:** Infrastructure (~85%), Development (~8%), QA (~5%), Research (~2%).

**Themes:**
1. **Loop 7 cadence recovery + baseline sub-loop** — after Sep 17–19 burst (#129–#130), **#132** (Sep 20) and **five nightly merges** (#134–#142) keep OR/MN moving; **#135–#143** automate post-GHA `probe_inspection_freshness.py` commits (manual merge still required).
2. **Post-ingest baseline follow-up (new sub-pattern)** — probe merge → weekly scan GHA → separate baseline PR citing run ID → merge; closes Aug 16 learning on probe/baseline drift.
3. **Loop 8 unchanged** — every merge-triggered scan fails at workflow level; alert dispatch still skipped; `notify_scan_failure.py` / Loops `submittedAt` debt carried.
4. **Validation CI frozen (Loop 4)** — 17th week at **31/37**; #144 product merge also red in &lt;20s.
5. **Product work resumes** — #144 ends eight ops-only weeks; support ask is session-dismissible, not paywall.
6. **Stale PR debt persists** — merges resumed but **#76–#118** and superseded **#123–#128, #133** not batch-closed.

**Emerging loops:** **Post-ingest baseline sync** (probe → ingest GHA → baseline PR → merge) — steps 1–3 automated, step 4 manual merge; opportunity to auto-merge when GHA conclusion is `failure` but ingest matrix green.

**Resolved from prior week:**
- Sep 20 GHA **35511299137** completed (**failure**) — no longer in progress.
- **Post-ingest baseline commits on `main`** — resumed via #135–#143 (was blocked since Aug 8).

**New blockers / escalations:**
- None new beyond carried L5 / validate / stale-PR debt.

**Open / blocked (carried forward):**
- Batch-close stale ingest probe PRs #76–#82, #93, #98–#118 and superseded #123–#128, #133.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

### Month context (2026-08-27 → 2026-09-27)

Probe merges: **#129–#130** (Sep 17/19) → **#132** (Sep 20) → **daily #134–#142** (Sep 22–26) + baseline chain **#135–#143**. **#144** adds first UX ship since Jul 30. Net learning: **sustained nightly merges are possible** when owner merge discipline holds; **post-GHA baseline PRs** reduce probe-script drift without waiting for the next delta probe. L5 + **31/37** validation remain the ceiling on Loop 8 and clean CI. Progress vs Sep 20: baseline commits unblocked; merge cadence healthier; product/support surface shipped; alert and validation blockers unchanged.

---

## Week of 2026-09-14 → 2026-09-20

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-09-20 | Sunday GHA weekly scan run **35511299137** queued at automation time (schedule 12:40 UTC) | Infrastructure | In progress |
| 2026-09-19 | **PR #130 merged** — cron probe OR +3 (max 2026-09-18), MN insertDate +6 (trigger weekly ingest); GHA **35475557882** (~7h14m, workflow failed; L5 post-ingest pattern unchanged) | Infrastructure | Shipped |
| 2026-09-18 | Probe baseline commit on `main` — OR max 2026-09-17, MN insertDate 2026-09-18 (staged ahead of #130 merge chain) | Infrastructure | Shipped |
| 2026-09-17 | **PR #129 merged** — cron probe OR +6, MN insertDate **+52** bulk batch (trigger weekly ingest); GHA **35405269569** (~5h18m, failed) | Infrastructure | Shipped |
| 2026-09-16 | Cron probe OR +3, MN insertDate +13 — **PR #128 open** (draft; superseded by #129–#130 merges) | Infrastructure | Shipped |
| 2026-09-15 | Cron probe — no new inspection data — **PR #127 open** (draft) | Infrastructure | Shipped |
| 2026-09-14 | Cron probe — no new inspection data — **PR #126 open** (draft) | Infrastructure | Shipped |
| 2026-09-14–20 | **Two probe PRs merged** (#129 Sep 17, #130 Sep 19) after **6-day merge gap** (#122 Sep 11 → #129); MN **+52** on #129 is largest single-week insertDate catch-up since Sep 11 +20 | Infrastructure | Shipped |
| 2026-09-14–20 | Sep 13 Sunday GHA **34758293379** completed (**failure**, ~8h) — resolves prior-week in-progress; L5 post-ingest fails; alert dispatch skipped | Infrastructure | Blocked |
| 2026-09-14–20 | Merge-triggered GHAs **35405269569**, **35475557882** (post-#129, #130) — Data Validation on push **35405269471**, **35475557828** fail in &lt;20s (31/37 pattern) | QA | Blocked |
| 2026-09-14–20 | `validate.yml` on push — **still failing** (16th week red): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-09-14–20 | Nightly probe PRs **#125–#128** remain open drafts; superseded chain **#123–#128** plus historical **#76–#118** still unclosed | Infrastructure | Blocked |
| 2026-09-14–20 | Weekly work database — **PR #124 open** (Sep 7–13); superseded by this run on branch `cursor/work-database-loops-6e45` | Research | In progress |
| 2026-09-14–20 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-09-14–20 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-09-14 → 2026-09-20)

**Dominant work types:** Infrastructure (~88%), QA (~10%), Research (~2%).

**Themes:**
1. **Loop 7 boom-bust cadence returns** — four nightly merges (#119–#122) ended Sep 11; **no merge Sep 12–16** despite probes (#126–#127 no-op, #128 staging OR +3 / MN +13). **#129** (Sep 17) lands OR +6 and MN **+52**; **#130** (Sep 19) incremental OR +3 / MN +6. Pattern: gap → compressed bulk merge → smaller follow-up.
2. **Sunday GHA + merge-triggered ingest (Loop 7/8)** — Sep 13 scan **34758293379** finished failure; #129/#130 each re-dispatched weekly scan workflows (failures). Sep 20 scan **35511299137** is next scheduled bulk run. Production freshness still tracks **merge cadence**, not probe cron alone.
3. **L5 + alert dispatch unchanged (Loop 8)** — matrix-wide L5 post-ingest failure on all merge-triggered runs; `notify_scan_failure.py` Loops `submittedAt` gap persists; subscribers see no official-record change alerts.
4. **Validation CI frozen (Loop 4)** — 16th consecutive week red at **31/37**; no remediation PRs.
5. **No new product development** — eighth consecutive ops-focused week (last feature: PR #77 Clearing, Jul 30).
6. **Stale PR debt grows** — #129–#130 merged but **#123–#128** and legacy **#76–#118** remain open; work-database docs PRs **#117, #124** still draft.

**Emerging loops:** None new. Loop 7 **bulk MN insertDate event** sub-pattern reinforced (#129 +52 after gap).

**Resolved from prior week:**
- Sep 13 GHA **34758293379** no longer in progress — completed failure (~8h).
- Sep 7–13 recovery streak did not sustain through Sep 14–16 (merge gap).

**New blockers / escalations:**
- Six-day probe merge gap (Sep 12–16) with deltas partially absorbed in #129 bulk merge; #128 still open as stale draft.
- Sep 20 Sunday GHA outcome TBD at automation time.

**Open / blocked (carried forward):**
- Batch-close stale ingest probe PRs #76–#82, #93, #98–#118 and superseded #123–#128.
- Commit post-ingest baselines on main (last baseline commit still Aug 8).
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

### Month context (2026-08-20 → 2026-09-20)

Probe merges to `main`: **#106** (Aug 26) → **#113** (Sep 1) → gap → **#119–#122** (Sep 7–11 daily streak) → **6-day gap** → **#129–#130** (Sep 17, 19). Net learning: **merge streaks are fragile** — recovery bursts do not self-sustain without owner merge discipline; MN regulator posting-delay still appears as **large insertDate batches** after gaps (+20 Sep 11, +52 Sep 17). Sunday GHA and merge-triggered matrix ingest both run, but **L5 failures block Loop 8 alerts regardless**. Only feature ship in the window remains **PR #77** (Jul 30 Clearing redesign). Progress vs Sep 13: two additional merges shipped OR/MN forward; validation and alert blockers unchanged.

---

## Week of 2026-09-07 → 2026-09-13

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-09-13 | Sunday GHA weekly scan run **34758293379** queued/in progress at automation time (schedule 12:52 UTC) | Infrastructure | In progress |
| 2026-09-12 | Cron probe — no new source data beyond post-#122 GHA **34656724807** — **PR #123 open** (draft; baseline sync only; does not trigger ingest) | Infrastructure | Shipped |
| 2026-09-11 | **PR #122 merged** — cron probe OR +1, MN insertDate +20 (trigger weekly ingest); GHA **34656724807** (~8h, workflow failed; L5 post-ingest pattern unchanged) | Infrastructure | Shipped |
| 2026-09-10 | **PR #121 merged** — cron probe OR +2 (max 2026-09-09), MN insertDate unchanged (trigger weekly scan) | Infrastructure | Shipped |
| 2026-09-09 | **PR #120 merged** — cron probe OR +2, MN insertDate +5 (trigger weekly scan) | Infrastructure | Shipped |
| 2026-09-07 | **PR #119 merged** — cron probe OR +1, MN insertDate +8 (trigger weekly scan); GHA **34168824191** (~7.5h, failed) | Infrastructure | Shipped |
| 2026-09-07–09-13 | **Four probe PRs merged** (#119–#122) — **recovers from Sep 2–6 merge gap**; supersedes open chain #114–#118 and stale #116; Clearing redesign (PR #77, Jul 30) remains last feature ship | Infrastructure | Shipped |
| 2026-09-07–09-13 | Sep 6 Sunday GHA **34031195270** completed (failure) — matrix ingest ran ~6h; **L5 post-ingest fails**; alert dispatch skipped (carried from prior week) | Infrastructure | Blocked |
| 2026-09-07–09-13 | `validate.yml` on push — **still failing** (15th week red): **31/37** unchanged; scraper freshness MN/OR/TX/UT; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-09-07–09-13 | Pre-ingest production page spot-check — **153/153** on merged probe PRs #119–#122; PR #123 **151/151** (one transient SSL retry on `/california/oakland`) | QA | QA passed |
| 2026-09-07–09-13 | Weekly work database — **PR #117 still open** (Aug 31–Sep 6); superseded by this run | Research | In progress |
| 2026-09-07–09-13 | Stale open ingest probe PRs **#76–#82, #93, #98–#118** still unclosed (superseded by #119–#122 merges) | Infrastructure | Blocked |
| 2026-09-07–09-13 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-09-07–09-13 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-09-07 → 2026-09-13)

**Dominant work types:** Infrastructure (~94%), QA (~5%), Research (~1%).

**Themes:**
1. **Loop 7 merge-gap recovery (streak mode)** — after Sep 2–6 drought, **four consecutive nightly merges** (#119 Sep 7 → #122 Sep 11). MN insertDate **+20** on Sep 11 shows bulk posting-delay catch-up after gap; OR advanced incrementally (+1→+2→+2→+1). Open #116/#114–#118 chain obsolete but still open as draft PRs.
2. **Sunday GHA + merge-triggered ingest (Loop 7/8)** — Sep 6 scan 34031195270 finished (failure); each #119–#122 merge re-dispatched weekly scan workflows (all failed at workflow level); Sep 13 scan 34758293379 is next scheduled catch-up. Pattern: **nightly merge is back as primary delta path**; Sunday scan still bulk engine.
3. **L5 + alert dispatch unchanged (Loop 8)** — GHA 34168824191, 34415388839, 34540485733, 34656724807 all complete with failure conclusion; per-state ingest still succeeds but L5 post-ingest fails matrix-wide; `notify_scan_failure.py` Loops `submittedAt` gap persists.
4. **Validation CI frozen (Loop 4)** — 15th consecutive week red at **31/37**; no remediation PRs.
5. **No new product development** — seventh consecutive ops-focused week.
6. **Stale PR debt** — merges resumed but **batch-close still not done**; superseded drafts (#76–#118) accumulate despite #119–#122 shipping.

**Emerging loops:** None new. Loop 7 adds **recovery streak** sub-pattern: gap → burst of daily merges → large MN batch event → baseline-sync no-op PR (#123).

**Resolved from prior week:**
- Sep 2–6 merge gap closed by #119–#122 (OR/MN deltas ingested via merge-triggered GHA, not #116).
- Sep 6 GHA 34031195270 no longer in progress — completed failure.

**New blockers / escalations:**
- PR #123 draft — confirm merge for baseline sync or auto-close after #122 baselines on main.
- Sep 13 Sunday GHA outcome TBD at automation time.

**Open / blocked (carried forward):**
- Batch-close stale ingest probe PRs #76–#82, #93, #98–#118 (superseded by #119–#122).
- Commit post-ingest baselines on main (last baseline commit still Aug 8).
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

### Month context (2026-08-13 → 2026-09-13)

Probe merges to `main`: **#95** (Aug 13) → gap → **#106** (Aug 26) → **#113** (Sep 1) → **5-day gap** → **#119–#122** (Sep 7–11 daily). Net learning: production freshness tracks **merge cadence**, not probe cron alone; Sunday GHA compensates but L5 failures prevent Loop 8 alerts regardless. Only feature ship in window remains **PR #77** (Jul 30 Clearing redesign).

---

## Week of 2026-08-31 → 2026-09-06

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-09-06 | Sunday GHA weekly scan run **34031195270** completed (~6h, failure) — **L5 post-ingest fails** matrix-wide; alert dispatch skipped | Infrastructure | Blocked |
| 2026-09-05 | Cron probe OR +8 (max 2026-09-03), MN insertDate +8 — **PR #116 open** (supersedes #114–#115) | Infrastructure | Blocked |
| 2026-09-04 | Cron probe OR +4 (max 2026-09-03), MN insertDate +2 — **PR #115 open** (superseded by #116) | Infrastructure | Blocked |
| 2026-09-02 | Cron probe OR +1 (max 2026-09-01), MN insertDate +9 — **PR #114 open** (superseded by #115–#116) | Infrastructure | Blocked |
| 2026-09-01 | **PR #113 merged** — cron probe OR +9 (max 2026-08-31), MN insertDate +3; triggered GHA run **33569498104** | Infrastructure | Shipped |
| 2026-09-01 | GHA run 33569498104 (post-#113 merge) — matrix ingest runs all 10 states; **L5 post-ingest fails** every state; alert dispatch skipped | Infrastructure | Blocked |
| 2026-08-31 | Cron probe — no new inspection data since Sunday GHA 33313974682 (Aug 30) — **PR #112 open** | Infrastructure | Shipped |
| 2026-08-31–09-06 | **One PR merged to main** (#113) — then **5-day merge gap** resumes (Sep 2–6); OR/MN deltas compound in open chain **#114→#115→#116** (OR +1→+4→+8; MN insertDate +9→+2→+8); Clearing redesign (PR #77, Jul 30) remains last feature ship | Infrastructure | Blocked |
| 2026-08-31–09-06 | `validate.yml` on push — **still failing** (14th week red): **31/37** unchanged; scraper freshness MN/OR/TX/UT >90 days; publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-08-31–09-06 | Pre-ingest production page spot-check — **153/153 pass** on probe PRs #112–#116 | QA | QA passed |
| 2026-08-31–09-06 | Sunday GHA 33313974682 (Aug 30) ingested all states before week started; Aug 31 probe correctly reports no new data; Sep 1 #113 merge advanced OR to 2026-08-31 in probe baselines but production ingest blocked on L5 | Infrastructure | In progress |
| 2026-08-31–09-06 | Weekly work database updates — **PR #110 still open** (Aug 24–30); superseded by this run | Research | In progress |
| 2026-08-31–09-06 | Stale open ingest probe PRs **#76–#82, #93, #98–#111** plus superseded docs PRs **#92, #96, #102** still unclosed | Infrastructure | Blocked |
| 2026-08-31–09-06 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-08-31–09-06 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-08-31 → 2026-09-06)

**Dominant work types:** Infrastructure (~92%), QA (~6%), Research (~2%).

**Themes:**
1. **Loop 7 merge-gap regression returns** — single merge (#113, Sep 1) after Aug 26 recovery, then 5 consecutive days without merge (Sep 2–6). OR regulator delta compounds: +1 (Sep 2) → +4 (Sep 4) → +8 (Sep 5) in superseding open PRs #114→#115→#116. MN insertDate posting-delay events accumulate (+9, +2, +8).
2. **Sunday GHA + nightly probe rhythm stable (Loop 7/8)** — Aug 30 scan (33313974682) current through Aug 31; Sep 1 #113 merge triggered GHA 33569498104; Sep 6 scan (34031195270) running at automation time. Pattern unchanged: Sunday scan is catch-up engine; nightly probes stage deltas that require merge-to-main.
3. **L5 + alert dispatch still matrix-wide blocked (Loop 8)** — GHA 33569498104 (Sep 1) and early Sep 6 jobs (MN, OR, IL) fail L5 post-ingest despite successful per-state ingest; alert dispatch correctly skipped; `notify_scan_failure.py` Loops `submittedAt` gap persists.
4. **Validation CI frozen (Loop 4)** — 14th consecutive week red at **31/37**; no remediation PRs; scraper-freshness invariant still misaligned with matrix ingest cadence (MN/OR just probed/ingested but `updated_at` checks fail).
5. **No new product development** — sixth consecutive ops-focused week.
6. **Stale PR debt accelerating** — 20+ open superseded probe PRs (#76–#82, #93, #98–#111) plus four unmerged work-database PRs (#92, #96, #102, #110).

**Emerging loops:** None new. Loop 7 documents a **boom-bust merge cadence**: gap → single merge → immediate re-gap → superseding PR chain.

**Resolved from prior week:**
- PR #107 superseded — #113 merged Sep 1 with larger OR +9 / MN +3 delta.
- Aug 30 Sunday GHA (33313974682) confirmed current through Aug 31 probe.

**New blockers / escalations:**
- 5-day probe merge gap (Sep 2–6) with OR +8 and MN insertDate +8 pending in #116.
- Sep 6 Sunday GHA L5 failures on MN/OR/IL before full matrix completes — pattern widening into September runs.

**Open / blocked (carried forward):**
- Merge probe PR #116 (OR +8 max 2026-09-03, MN insertDate +8); then commit post-ingest baselines (last baseline commit still Aug 8).
- Batch-close stale ingest probe PRs #76–#82, #93, #98–#111.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-08-24 → 2026-08-30

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-08-29 | Cron probe — no new inspection data in any covered state — **PR #109 open** | Infrastructure | Shipped |
| 2026-08-28 | Cron probe — no new inspection data — **PR #108 open** | Infrastructure | Shipped |
| 2026-08-27 | Cron probe OR +1 (max 2026-08-26), MN insertDate +3 — **PR #107 open** (pending ingest) | Infrastructure | Blocked |
| 2026-08-26 | **PR #106 merged** — cron probe OR +5 (max 2026-08-25), MN insertDate +8; triggered GHA run 33021970807 | Infrastructure | Shipped |
| 2026-08-26 | GHA run 33021970807 (post-#106 merge) — matrix ingest: OR +11 (max 2026-08-25), MN +5 (max 2026-08-19), AZ +24, CA +81, WA +54, UT +12, PA +2; **L5 post-ingest fails** every state; alert dispatch skipped | Infrastructure | Blocked |
| 2026-08-25 | Cron probe OR +2 pending ingest (source max 2026-08-24) — **PR #105 open** (superseded by #106–#107) | Infrastructure | Shipped |
| 2026-08-24 | Cron probe — no new data; Sunday GHA run 32627736751 (Aug 23) already current — **PR #104 open** | Infrastructure | Shipped |
| 2026-08-24–30 | **One PR merged to main** (#106) — breaks 10-day merge gap from prior week; Clearing redesign (PR #77, Jul 30) remains last feature ship | Infrastructure | Shipped |
| 2026-08-24–30 | `validate.yml` on push — **regressed** (13th week red): **31/37** (was 35/37); new failures — MN/OR/TX/UT scraper freshness >90 days; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-08-24–30 | Pre-ingest production page spot-check — **153/153 pass** on probe PRs #104–#109 | QA | QA passed |
| 2026-08-24–30 | OR data **caught up** via #106 merge + GHA 33021970807 (max 2026-08-25); MN resolved max advanced to 2026-08-19; incremental deltas in open **PR #107** (OR +1, MN insertDate +3) | Infrastructure | In progress |
| 2026-08-24–30 | Weekly work database update (Aug 17–23) — **PR #102 still open** (superseded by this run) | Research | In progress |
| 2026-08-24–30 | Stale open ingest probe PRs **#76–#82, #93, #98–#105** plus superseded docs PRs **#92, #96** still unclosed | Infrastructure | Blocked |
| 2026-08-24–30 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-08-24–30 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-08-24 → 2026-08-30)

**Dominant work types:** Infrastructure (~90%), QA (~7%), Research (~3%).

**Themes:**
1. **Ingest merge gap partially closed (Loop 7)** — PR #106 merged Aug 26 after 10-day drought; GHA 33021970807 ingested OR +11 (to 2026-08-25) and MN +5 (to 2026-08-19), clearing the #101 backlog. Aug 27 probe found incremental OR +1 / MN +3 in open PR #107.
2. **Sunday GHA is the real catch-up engine (Loop 7/8)** — Aug 23 run 32627736751 ingested OR +28, AZ +46, CA +81 before nightly probes caught up; Aug 24 probe correctly reports "no new data." Pattern: Sunday scan advances production; nightly probes stage incremental deltas.
3. **L5 + operator alerting unchanged (Loop 8)** — every matrix ingest job (Aug 23 + Aug 26 runs) fails L5 post-ingest despite successful per-state ingest; alert dispatch correctly skipped; `notify_scan_failure.py` Loops `submittedAt` gap persists.
4. **Validation CI regressed (Loop 4)** — `validate.yml` dropped from 35/37 to **31/37** after #106 merge; four new scraper-freshness failures (MN/OR/TX/UT >90 days) surfaced — likely invariant drift vs actual ingest cadence, not missing data (OR/MN just ingested).
5. **No new product development** — fifth consecutive ops-focused week.
6. **Stale PR debt still growing** — 15+ open superseded probe PRs (#76–#82, #93, #98–#105) plus unmerged work-database PRs #92, #96, #102.

**Emerging loops:** None new. Loop 7 sub-loop now shows recovery pattern: merge gap → Sunday GHA catch-up → single probe merge → incremental staging resumes.

**Resolved from prior week:**
- 10-day probe merge gap closed by PR #106 (Aug 26).
- OR backlog from #101 cleared — production max now 2026-08-25.
- MN resolved max advanced from 2026-08-13 to 2026-08-19 via GHA 33021970807.

**New blockers / escalations:**
- `validate.yml` regressed 35/37 → 31/37 — scraper freshness invariant may need per-state threshold tuning after matrix ingest cadence changes.
- No post-ingest baseline commits on main since Aug 8 despite two GHA catch-up runs (Aug 23, Aug 26).

**Open / blocked (carried forward):**
- Merge probe PR #107 (OR +1, MN insertDate +3); then commit post-ingest baselines.
- Batch-close stale ingest probe PRs #76–#82, #93, #98–#105.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank; tune scraper freshness thresholds for MN/OR/TX/UT.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-08-17 → 2026-08-23

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-08-23 | Sunday GHA weekly scan run 32627736751 — matrix ingest: OR +28 (max 2026-08-21), MN +7, AZ +46, CA +81, PA +21, UT +4; **L5 post-ingest fails** every state; alert dispatch skipped | Infrastructure | Blocked |
| 2026-08-22 | Cron probe OR +13 inspections pending ingest (source max 2026-08-21 vs ingested 2026-08-14) — **PR #101 open** (supersedes #98–#100) | Infrastructure | Blocked |
| 2026-08-20 | Cron probe OR +3 AFH inspections pending ingest — **PR #99 open** (superseded by #101) | Infrastructure | Blocked |
| 2026-08-19 | Cron probe OR +3 AFH inspections pending ingest — **PR #98 open** (superseded by #101) | Infrastructure | Blocked |
| 2026-08-17 | Cron probe — no new inspection data; Sunday GHA run 31935924974 (Aug 16) already caught up all states — **PR #97 open** | Infrastructure | Shipped |
| 2026-08-16 | Sunday GHA weekly scan run 31935924974 — per-state ingest steps complete (OR +11 to 2026-08-14, MN +16 to 2026-08-13) but **L5 post-ingest fails** on every state; `notify_scan_failure.py` also fails (Loops `submittedAt` missing) | Infrastructure | Blocked |
| 2026-08-17–23 | **No PRs merged to main** — last merge #95 (Aug 13); fourth consecutive ops-focused week; Clearing redesign (PR #77, Jul 30) remains last feature ship | Infrastructure | Blocked |
| 2026-08-17–23 | `validate.yml` on probe PRs — **still failing** (12th week): **35/37**; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-08-17–23 | Pre-ingest production page spot-check — **153/153 pass** on probe PRs #97–#101 | QA | QA passed |
| 2026-08-17–23 | OR inspection backlog **compounding in open PRs** — 3 rows (Aug 19) → 9 (Aug 21) → 13 (Aug 22); MN insertDate advancing but resolved dates ≤ 2026-08-13 already ingested (posting delays only) | Infrastructure | Blocked |
| 2026-08-17–23 | Weekly work database update (Aug 10–16) — **PR #96 still open** (superseded by this run) | Research | In progress |
| 2026-08-17–23 | Stale open ingest probe PRs **#76–#82, #93** plus superseded **#98–#100** still unclosed | Infrastructure | Blocked |
| 2026-08-17–23 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-08-17–23 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-08-17 → 2026-08-23)

**Dominant work types:** Infrastructure (~94%), QA (~4%), Research (~2%).

**Themes:**
1. **Ingest merge regression returns (Loop 7)** — second gap within a month: no probe PR merged Aug 14–22 (10 days after #95). OR regulator delta compounds daily in superseding open PRs (#98→#99→#100→#101: 3→9→13 rows). MN insertDate advances but resolved dates already ingested — posting-delay noise only.
2. **Sunday GHA catch-up vs nightly probes (Loop 7/8)** — Aug 16 scan run 31935924974 ingested OR +11 and MN +16 despite marking every state job failed at L5 post-ingest. Aug 17 probe correctly treats Sunday catch-up as baseline ("no new data").
3. **L5 + operator alerting still broken (Loop 8)** — L5 post-ingest fails on every state after successful ingest; `notify_scan_failure.py` Loops 400 (`submittedAt` missing) prevents clean operator signal. Pattern unchanged since Jul 26.
4. **Automation env constraint surfaced** — nightly probe PRs note `DATABASE_URL` unavailable in automation env and workflow_dispatch returns 403; **merge to main is the only ingest trigger**, explaining why open PRs accumulate without auto-merge.
5. **No new product development** — fourth consecutive ops-focused week.
6. **Validation CI frozen** — 12th consecutive week red at 35/37.
7. **Stale PR debt worsening** — 13+ open superseded probe PRs (#76–#82, #93, #98–#100) plus unmerged work-database PRs #92, #96.

**Emerging loops:** None new. Loop 7 regression pattern documented: probe → PR → **(blocked merge)** → backlog compounds → superseding PR chain.

**Resolved from prior week:**
- Sunday GHA did advance OR to 2026-08-14 and MN to 2026-08-13 (partial data freshness via scheduled scan, not nightly merges).

**New blockers / escalations:**
- 10-day probe merge gap (Aug 14–22) — production OR data stale vs regulator (13 rows pending in #101).
- Probe automation cannot trigger ingest without merge — structural dependency on owner/auto-merge.

**Open / blocked (carried forward):**
- Merge OR probe PR #101 (or chain) to trigger matrix ingest; then commit post-ingest baselines.
- Stale open ingest probe PRs #76–#82, #93, #98–#100 need batch close.
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-08-10 → 2026-08-16

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-08-16 | Scheduled Weekly state source scan — Aug 16 Sunday cron running (run 31935924974); per-state ingest jobs succeed (MN, OR, UT, CA confirmed) but **L5 post-ingest failing** on every state checked; alert dispatch skipped; admin notify still failing | Infrastructure | In progress |
| 2026-08-13 | **PR #95 merged** — cron probe OR max 2026-08-12 (+2: Fanaye Tesguri AFH, Avamere Rehabilitation of Lebanon NF); MN insertDate max 2026-08-13 (+5 survey PDFs) | Infrastructure | Shipped |
| 2026-08-12 | **PR #94 merged** — cron probe OR max 2026-08-11 (+7: 4 NF/AFH Aug 7–11); MN insertDate max 2026-08-12 (+12: 4 complaint + 8 survey PDFs) | Infrastructure | Shipped |
| 2026-08-11 | Cron probe OR +6 (max 2026-08-10), MN insertDate +4 — **PR #93 open** (superseded by #94; not merged) | Infrastructure | Shipped |
| 2026-08-10–16 | `validate.yml` on push — **still failing** (11th week): **35/37**; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-08-10–16 | Ingest probe merge cadence **continues** — 2 nightly merges (#94–#95, Aug 12–13); no merges Aug 14–16; OR source advanced to 2026-08-12; MN insertDate to 2026-08-13; **no post-ingest baseline commits** on main after Aug 8 | Infrastructure | Shipped |
| 2026-08-10–16 | Pre-ingest production page spot-check — **153/153 pass** on merged probe PRs (#94–#95) | QA | QA passed |
| 2026-08-10–16 | Weekly work database update (Aug 3–9) — **PR #92 still open** (superseded by this run) | Research | In progress |
| 2026-08-10–16 | Stale open ingest probe PRs **#76–#82, #93** still unclosed — superseded by #87–#95 | Infrastructure | Blocked |
| 2026-08-10–16 | Weekly state source scan — L5 failures block alert dispatch on every trigger; TX fail-soft + Loops `submittedAt` on admin-alert template still unresolved | Infrastructure | Blocked |
| 2026-08-10–16 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-08-10–16 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-08-10 → 2026-08-16)

**Dominant work types:** Infrastructure (~92%), QA (~6%), Research (~2%).

**Themes:**
1. **Ingest ops steady but slowing (Loop 7)** — two nightly probe merges (#94–#95) advanced OR to 2026-08-12 and MN insertDate to 2026-08-13; GHA matrix ingest on merge (runs 31649927067, 31753812815) ingested UT +2, AZ +24, PA +3 on Aug 12–13. No merges Aug 14–16; no post-ingest baseline commits since Aug 8 — probe script may be ahead of committed baselines.
2. **L5 post-ingest now systemic (Loop 8)** — Aug 16 Sunday scan shows L5 failing on MN, OR, UT, CA (not just MN/IL as Aug 9); ingest itself succeeds but alert dispatch correctly skipped. Admin notify step also fails (Loops `submittedAt` gap persists). Pattern widening from state-specific to matrix-wide.
3. **No new product development** — third consecutive ops-focused week; Clearing redesign (PR #77, Jul 30) remains last feature ship.
4. **Validation CI frozen** — 11th consecutive week red at 35/37; no remediation PRs.
5. **Stale PR debt accumulating** — 8 open superseded probe PRs (#76–#82, #93) plus unmerged work-database PR #92; risks duplicate merge attempts and operator confusion.

**Emerging loops:** None new. Loop 7 sub-loop stable: probe → PR → merge → matrix ingest → (missing) baseline commit.

**Resolved from prior week:**
- Ingest merge cadence maintained through Aug 13 (no regression like Jul 27–Aug 2 gap).

**New blockers / escalations:**
- L5 post-ingest failures now affect multiple states (MN, OR, UT, CA on Aug 16 scan) — not isolated to MN/IL.
- Probe baselines on main may be stale — last baseline commit Aug 8 while probes merged through Aug 13.

**Open / blocked (carried forward):**
- Stale open ingest probe PRs #76–#82, #93 need batch close (superseded by #87–#95).
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch across all states.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-08-03 → 2026-08-09

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-08-09 | Scheduled Weekly state source scan — Aug 9 Sunday cron running; ingest jobs complete but **L5 post-ingest failing** on MN/IL; alert dispatch skipped; admin notify still failing | Infrastructure | In progress |
| 2026-08-08 | **PR #91 merged** — cron probe MN insertDate +5 (trigger weekly scan) | Infrastructure | Shipped |
| 2026-08-08 | Post-ingest baselines MN insertDate=2026-08-08 (+2 ingested) | Infrastructure | Shipped |
| 2026-08-07 | **PR #90 merged** — post-ingest baselines MN insertDate=2026-08-07 (+3) | Infrastructure | Shipped |
| 2026-08-07 | **PR #89 merged** — cron probe OR unchanged, MN insertDate +7 | Infrastructure | Shipped |
| 2026-08-06 | **PR #88 merged** — cron probe OR +2 max=2026-08-05, MN insertDate +3 | Infrastructure | Shipped |
| 2026-08-06 | Post-ingest baselines OR max=2026-08-05 (+7), MN insertDate=2026-08-06 (+0) | Infrastructure | Shipped |
| 2026-08-06 | Trigger weekly scan after 2026-08-06 probe (OR +2, MN +3) | Infrastructure | Shipped |
| 2026-08-05 | **PR #87 merged** — cron probe OR +2 max=2026-08-04, MN insertDate +20 pending ingest | Infrastructure | Shipped |
| 2026-08-05 | Post-ingest baselines OR max=2026-08-04 (+7), MN insertDate=2026-08-05 (+15) — bulk catch-up after backlog cleared | Infrastructure | Shipped |
| 2026-08-05 | MN resolved baseline 2026-07-28 after GHA run 31055201575 (stale baseline from Jul 27–Aug 2 merge gap) | Infrastructure | Shipped |
| 2026-08-04 | Cron probe — no new ingestable data — **PR #86 open** (superseded; not merged) | Infrastructure | Shipped |
| 2026-08-03 | Cron probe — confirm no new inspection data; update probe baselines — **PR #85 open** (superseded; not merged) | Infrastructure | Shipped |
| 2026-08-03–09 | `validate.yml` on push — **still failing** (10th week): **35/37**; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-08-03–09 | Ingest probe merge cadence **restored** — 5 consecutive nightly merges (#87–#91, Aug 5–8) after Jul 27–Aug 2 backlog; stale open PRs **#76–#82** still unclosed | Infrastructure | Shipped |
| 2026-08-03–09 | Pre-ingest production page spot-check — **153/153 pass** on merged probe PRs (#87–#91) | QA | QA passed |
| 2026-08-03–09 | Weekly state source scan — L5 failures block alert dispatch; TX fail-soft + Loops `submittedAt` on admin-alert template still unresolved | Infrastructure | Blocked |
| 2026-08-03–09 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-08-03–09 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-08-03 → 2026-08-09)

**Dominant work types:** Infrastructure (~90%), QA (~8%), Deployment (~2%).

**Themes:**
1. **Ingest merge regression resolved (Loop 7)** — five consecutive nightly probe PRs merged (#87–#91); OR source advanced to 2026-08-05 (+7 ingested); MN insertDate advanced to 2026-08-08 (+2 ingested after +20/+15/+7/+5/+3 probe chain). Aug 5 bulk catch-up (+15/+7) shows how staged regulator deltas compound when matrix ingest finally runs after a merge gap.
2. **Stale probe PR cleanup needed** — open PRs #76–#82 from Jul 27–Aug 1 backlog were superseded by #87–#91 but never closed; risks confusion and duplicate merge attempts.
3. **No new product development** — second consecutive ops-focused week; Clearing redesign (PR #77) remains the last feature ship (Jul 30).
4. **Validation CI frozen** — 10th consecutive week red at 35/37; no remediation PRs.
5. **State Watch scan partially running (Loop 8)** — Aug 9 Sunday cron dispatched matrix ingest; per-state ingest succeeds but **L5 post-ingest fails** on MN/IL, skipping alert dispatch; admin notify step also fails (Loops template gap persists).

**Emerging loops:** None new. Loop 7 sub-loop formalized: probe → PR → merge → matrix ingest → baseline commit → (optional) weekly scan trigger.

**Resolved from prior week:**
- Ingest probe PR merge backlog — cadence restored Aug 5–8 (#87–#91).
- Production data freshness — OR/MN deltas from Jul 27–Aug 2 backlog ingested via Aug 5–8 catch-up runs.

**New blockers:**
- Stale open ingest PRs #76–#82 need batch close (superseded by #87–#91).
- L5 post-ingest failures on weekly scan block State Watch alert dispatch even when ingest succeeds.

**Open / blocked (carried forward):**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; investigate L5 failures blocking alert dispatch.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-07-27 → 2026-08-02

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-08-02 | Scheduled Weekly state source scan — queued 09:46 UTC (Aug 2 Sunday cron); matrix ingest jobs dispatching | Infrastructure | In progress |
| 2026-08-01 | Cron probe OR + MN new inspection data — **PR #82 open** (not merged) | Infrastructure | Blocked |
| 2026-07-31 | Cron probe OR + MN new inspection data — **PR #81 open** (not merged) | Infrastructure | Blocked |
| 2026-07-30 | **PR #77 merged** — Clearing visual redesign (presentation-only): softer paper stack, white cards, teal chrome across home, hubs, listings, facility profiles, library; copy/offers/GovernanceBar unchanged | Development | Deployed |
| 2026-07-30 | Cron probe OR + MN new inspection data — **PR #80 open** (not merged) | Infrastructure | Blocked |
| 2026-07-29 | style: extend Clearing chrome across remaining pages (library, guides, auth-adjacent shells) | Development | Shipped |
| 2026-07-29 | Cron probe OR source max 2026-07-28 (+2 inspections: Florica Botocan AFH, Stanley Post Acute NF); MN insertDate max 2026-07-29 (+26 events incl. Spes Residential Care) — **PR #79 open** | Infrastructure | Blocked |
| 2026-07-28 | fix(facility): Premium checkout block under first plain-language inspection summary (not mid-page band); MEMORY.md decision logged | Development | Deployed |
| 2026-07-28 | Clearing visual redesign applied without changing copy or offers (`globals.css` token remap + `--color-clearing-*`) | Development | Shipped |
| 2026-07-28 | Cron probe MN Spes Residential Care LLC DT8011 pending ingest — **PR #78 open** | Infrastructure | Blocked |
| 2026-07-27 | fix(funnel): surface Premium earlier (`FacilityWatchPremiumAnchor`), track checkout events, stop hub 404-on-error hardening | Development | Shipped |
| 2026-07-27 | Cron probe — no new inspection data in any covered state — **PR #76 open** | Infrastructure | Shipped |
| 2026-07-27–08-02 | `validate.yml` on push — **still failing** (9th week): **35/37**; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-07-27–08-02 | Nightly ingest probe PRs **backlogged** — 6 open PRs (#76–#82, excl. #77) since Jul 27; last merged ingest PR was #73 (Jul 25); spot-check **153/153 pass** on each open probe PR | Infrastructure | Blocked |
| 2026-07-27–08-02 | Weekly state source scan — Jul 26 run failed; Aug 2 cron queued; TX fail-soft + Loops `submittedAt` still unresolved | Infrastructure | Blocked |
| 2026-07-27–08-02 | **Facility Watch Premium** — operator QA (controlled $9 purchase + first concierge fulfillment) still pending; Premium placement + Clearing chrome shipped via PR #77 | QA | In progress |
| 2026-07-27–08-02 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-07-27 → 2026-08-02)

**Dominant work types:** Development (~40%), Infrastructure (~45%), QA (~10%), Deployment (~5%).

**Themes:**
1. **Design refresh shipped (Loop 14)** — PR #77 lands Clearing presentation system site-wide without touching copy, offers, or SEO inventory; MEMORY.md guards against prototype headline/IA drift.
2. **Funnel hardening post-Premium launch** — Premium anchor scroll, checkout tracking, hub error handling (Jul 27); Premium block moved under first inspection summary to reduce CTA fatigue (Jul 28).
3. **Ingest merge regression (Loop 7)** — nightly probes still run and pass 153/153 spot-checks, but **no probe PR merged Jul 27–Aug 1** (6 open: #76–#82). OR through 2026-07-28 (+2) and MN insertDate through 2026-07-29 (+26) are staged in open PRs, not production. Last merged ingest was #73 (Jul 25).
4. **Validation CI frozen** — 9th consecutive week red at 35/37; no remediation PRs.
5. **State Watch scan still broken (Loop 8)** — weekly scan failed Jul 26; Aug 2 cron queued; operator alerting still blocked by Loops template gap.

**Emerging loops:** Loop 14 — presentation-only design refresh (validated Jul 28–30). Sub-loop of Loop 4 with explicit scope guard in MEMORY.md.

**Resolved from prior week:** Product development resumed after post-launch ops week (PR #77 + funnel fixes).

**New blockers:**
- Ingest probe PR backlog — 6 days of unmerged nightly probes; production data stale vs regulator sources since Jul 25 merge.
- Investigate why probe PRs stopped auto-merging after #73 (owner or automation config).

**Open / blocked (carried forward):**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-07-20 → 2026-07-26

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-07-26 | Post-ingest baselines OR max=2026-07-24 (+10), MN insertDate max=2026-07-25 (+2) | Infrastructure | Shipped |
| 2026-07-26 | Scheduled Weekly state source scan — queued 09:48 UTC (Jul 26 Sunday cron) | Infrastructure | In progress |
| 2026-07-25 | **PR #73 merged** — cron probe OR source max 2026-07-24 (+5 inspections), MN insertDate max 2026-07-25 (+6 events) | Infrastructure | Shipped |
| 2026-07-24 | Post-ingest baselines OR +7 max=2026-07-23; MN +2 max=2026-07-24 | Infrastructure | Shipped |
| 2026-07-24 | **PR #72 merged** — cron probe OR source max 2026-07-23 (+4), MN insertDate max 2026-07-24 (+5) | Infrastructure | Shipped |
| 2026-07-23 | Post-ingest baselines MN insertDate max=2026-07-23 (+99 inspections — large catch-up batch after incremental probes) | Infrastructure | Shipped |
| 2026-07-23 | **PR #71 merged** — cron probe MN insertDate max 2026-07-23 (+7 survey events) | Infrastructure | Shipped |
| 2026-07-22 | **PR #70 merged** — cron probe MN insertDate max 2026-07-22 (+7 events) | Infrastructure | Shipped |
| 2026-07-21 | Post-ingest baselines OR +7 max=2026-07-20 (run 29876029989) | Infrastructure | Shipped |
| 2026-07-21 | **PR #69 merged** — cron probe OR source max 2026-07-20 (+2 AFH inspections) | Infrastructure | Shipped |
| 2026-07-20 | Cron probe — no new inspection data in any covered state (no merge PR) | Infrastructure | Shipped |
| 2026-07-20 | **Layer 0 source contract checks** drafted (`ee312af`, unmerged) — real HTTPS calls to CMS NH Provider Directory + Census Geocoder; catches upstream API field drift before ingest | Research | In progress |
| 2026-07-20–26 | `validate.yml` on push — **still failing** (8th week): **35/37**; unchanged — publishable null/zero beds; repeat-offender composite rank | QA | Blocked |
| 2026-07-20–26 | Weekly state source scan — **failing** on push triggers; TX ingest expected manual-fail + `notify_scan_failure.py` Loops 400 (`submittedAt` data variable missing on admin-alert template) | Infrastructure | Blocked |
| 2026-07-20–26 | Pre-ingest production page spot-check — **153/153 pass** on every probe PR (#69–#73) | QA | QA passed |
| 2026-07-20–26 | **Facility Watch Premium** — no new product PRs; operator QA (controlled $9 purchase + first concierge fulfillment) still pending | QA | In progress |
| 2026-07-20–26 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |

### Week patterns (2026-07-20 → 2026-07-26)

**Dominant work types:** Infrastructure (~85%), QA (~10%), Research (~3%), Deployment (~2%).

**Themes:**
1. **Ingest ops at steady state (Loop 7)** — five consecutive nightly probe PRs (#69–#73); OR source advanced through 2026-07-24; MN insertDate through 2026-07-25 with daily +5–7 event probes plus one +99 catch-up batch (Jul 23) showing incremental probes can lag bulk regulator drops.
2. **No new product development** — first full week post–Facility Watch Premium launch (Jul 19); team focused on keeping data fresh, not shipping features.
3. **State Watch scan reliability regressing (Loop 8)** — weekly scan workflow fails on every push/schedule trigger; TX TULIP failure is expected but workflow treats it as hard-fail; secondary failure in `notify_scan_failure.py` (Loops template missing `submittedAt`) prevents clean operator alerting.
4. **Validation CI frozen** — 8th consecutive week red at 35/37; same two invariants (null beds, repeat-offender composite rank); no remediation PRs this week.
5. **Upstream contract validation researched** — Layer 0 draft (`ee312af`) adds pre-ingest HTTPS checks against live CMS NH + Census APIs; not merged.

**Emerging loops:** Loop 7 nightly probe cadence is now fully automated (probe → PR → merge → matrix ingest → baseline commit). Consider formalizing as sub-loop of Loop 7.

**Resolved from prior week:** None — all Jul 13–19 blockers remain open.

**Open / blocked:**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- Weekly state source scan — fix TX fail-soft handling and Loops `submittedAt` on admin-alert template; confirm Jul 26 scheduled run dispatches alerts.
- Layer 0 source contract checks — merge `ee312af` and wire into `validate.yml`.

---

## Week of 2026-07-13 → 2026-07-19

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-07-19 | **PR #65 merged** — `formatFacilityName()` display formatter (un-invert trailing the/a/an, title-case all-caps); Premium dark panel on facility profiles | Development | Deployed |
| 2026-07-19 | **PR #64 merged** — trim trailing newlines from Stripe env values / Price IDs (checkout was failing on malformed Vercel secrets) | Development | Shipped |
| 2026-07-19 | **PR #62 merged** — derive facility checkout URL from `stateFromCode()` (no `facilities.state_slug` column; fixed 404 on Premium checkout) | Development | Shipped |
| 2026-07-19 | **PR #60 merged** — Facility Watch Premium launch: Stripe checkout ($9/mo, $59/yr), concierge MVP, free per-facility signup closed (410 on `/api/watch`); migrations `0063` + `0064` applied; `FACILITY_WATCH_PAID_ENABLED=1` on production | Development | Deployed |
| 2026-07-19 | Premium offer copy sharpened — headline + hedges on `FacilityWatchPaid` panel | Development | Shipped |
| 2026-07-19 | MEMORY.md updated with Facility Watch launch status and display-name decision | Research | Shipped |
| 2026-07-19 | Weekly state source scan queued — first scheduled run post-PR #54 (migration 0060 ledger) | Infrastructure | In progress |
| 2026-07-18 | Post-ingest baselines OR +4 max=2026-07-17; MN +4 max=2026-07-08 (run 29664571407) | Infrastructure | Shipped |
| 2026-07-18 | **PR #59 merged** — cron probe OR source max 2026-07-17 (+1 AFH), MN insertDate max 2026-07-18 (+5 events) | Infrastructure | Shipped |
| 2026-07-17 | Post-ingest baselines OR +20 max=2026-07-16; MN +13 max=2026-07-08 (run 29619716241) | Infrastructure | Shipped |
| 2026-07-17 | **PR #58 merged** — cron probe OR source max 2026-07-16 (+6), MN insertDate max 2026-07-17 (+27 events) | Infrastructure | Shipped |
| 2026-07-15 | Post-ingest baselines OR +13 max=2026-07-14 (run 29457543361) | Infrastructure | Shipped |
| 2026-07-15 | **PR #57 merged** — cron probe OR source max 2026-07-14 (+2 inspections) | Infrastructure | Shipped |
| 2026-07-14 | Post-ingest baselines OR +4 max=2026-07-12; MN +14 max=2026-07-08 (run 29375112408) | Infrastructure | Shipped |
| 2026-07-14 | **PR #56 merged** — cron probe OR source max 2026-07-12 (+1 AFH), MN insertDate max 2026-07-14 (+16 complaints); restore GHA push trigger on weekly workflow | Infrastructure | Shipped |
| 2026-07-13 | **PR #54 merged** — State Watch automation: `state_scan_runs` ledger, per-source outcomes, area + facility change alerts with subscriber baselines; migration 0060 applied; WA incremental scan; Loops area/facility change templates | Development | Deployed |
| 2026-07-13 | **PR #53 merged** — migration 0062 dedupes 7,168 byte-identical deficiency rows (OR 6,344, PA 780); OR violations + PA PDF backfill idempotency guards | Development | Deployed |
| 2026-07-13 | Orange County watch catch-up — county-scoped CA ingest + recipient-filtered alerts; `ingest_ca()` direct dispatch fix; L5 continue-on-error in county-scoped scan | Development | Shipped |
| 2026-07-13–19 | `validate.yml` on push — **still failing** (7th week): **35/37** checks; remaining — publishable null/zero beds; ≥3-code repeat offender with composite_pct > 55 | QA | Blocked |
| 2026-07-13–19 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before library magnet emails deliver | Deployment | Blocked |
| 2026-07-13–19 | **Facility Watch Premium** — operator-owned: one controlled live $9 purchase → webhook entitlement → welcome email → portal cancel/refund; first Firecrawl concierge fulfillment | QA | In progress |

### Week patterns (2026-07-13 → 2026-07-19)

**Dominant work types:** Development (~45%), Infrastructure (~30%), QA (~10%), Deployment (~15%).

**Themes:**
1. **Monetization milestone (Loop 13)** — Facility Watch Premium shipped (PR #60) with Stripe + Loops paid templates; free per-facility enrollment closed; legacy watchers preserved via `alerts_eligible`. Three launch hotfixes (#62 state slug, #64 Stripe trim, #65 display names).
2. **State Watch reliability (Loop 8 upgraded)** — PR #54 turns weekly ingest into scan-ledger-driven alert dispatch; subscriber baselines prevent historical backfill noise; WA incremental scan; Orange County scoped catch-up proves county-filtered path.
3. **Data quality hardening** — PR #53 removes 7,168 duplicate deficiency rows and patches OR/PA re-ingest idempotency (root cause of OR monthly full-CSV re-inserts).
4. **Ingest ops steady** — daily probes PRs #56–#59; OR through 2026-07-17; MN insertDate through 2026-07-18 (+27 batch Jul 17); GHA push trigger restored on weekly workflow.
5. **Validation CI stuck** — 7th week red at 35/37; PR #53 cleaned duplicates but repeat-offender invariant still failing; null-bed count unchanged.

**Emerging loops:** Loop 13 — Paid Facility Watch launch (concierge MVP). Loop 8 substantially upgraded — supersedes prior facility-watch-only design.

**Resolved from prior week:**
- Migration 0060 (State Watch) applied in production.
- Migrations 0063 + 0064 (Paid Facility Watch) applied in production.
- OR deficiency duplicate root cause identified and patched (PR #53).
- GHA push trigger on weekly inspection workflow restored (PR #56).

**Open / blocked:**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- `validate.yml` — fix null-bed publishable facilities; investigate repeat-offender composite rank invariant.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress.
- MO SOD remaining backfill — 7,987/11,820 deficiencies still rule-text only.
- Facility Watch Premium — controlled live purchase + concierge fulfillment (operator QA).
- First scheduled State Watch Sunday scan — confirm dispatch after run 29682009610 completes.

---

## Week of 2026-07-06 → 2026-07-12

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-07-12 | **PR #51 merged** — parallelize MO SOD OCR across CPU cores (`ProcessPoolExecutor`, `--workers` flag; ~2× throughput on statewide backfill) | Infrastructure | Shipped |
| 2026-07-12 | **PR #50 merged** — migration 0061 re-derives MO deficiency severity from `COALESCE(inspector_narrative, description)`; applied to prod (3,833 narrative-backed rows; 267/267 MO snapshots refreshed) | Development | Deployed |
| 2026-07-12 | Post-ingest baselines OR +9 max=2026-07-10; MN +3; AZ +4 (run 29171558204) | Infrastructure | Shipped |
| 2026-07-11–12 | Full 10-state ingest run 29171558204 — all states green; chained L5b self-healing drift audit + L3 smoke passed | Deployment | Shipped |
| 2026-07-11 | Cron probe — OR source max 2026-07-10 (+3), MN insertDate max 2026-07-11 (+9) | Infrastructure | Shipped |
| 2026-07-10 | Post-ingest baselines OR +25 max=2026-07-09 (run 29129361408) | Infrastructure | Shipped |
| 2026-07-10 | Cron probe — OR source max 2026-07-09 (+1 AFH inspection) | Infrastructure | Shipped |
| 2026-07-09 | **Hub content drift audit self-healing** — patches `<span data-stat>` in place with materiality guard; ends re-approval treadmill (first live run: 59 audited, 16 repaired, 5 guard-blocked) | Infrastructure | Shipped |
| 2026-07-09 | Post-ingest baselines MN +3 (run 29056324608); max=2026-06-30 unchanged | Infrastructure | Shipped |
| 2026-07-09 | Cron probe — MN insertDate max 2026-07-09 (+4 survey findings) | Infrastructure | Shipped |
| 2026-07-09 | Post-ingest baselines OR +13 max=2026-07-06; MN +5; UT +1; AZ +6 (run 28981794558) | Infrastructure | Shipped |
| 2026-07-08 | Cron probe — OR source max 2026-07-06, MN insertDate max 2026-07-08 | Infrastructure | Shipped |
| 2026-07-07–11 | Weekly inspection ingest — 6/7 scheduled cron runs green; Jul 11 WA failed transiently (`psycopg.errors.AdminShutdown` on pooler during baseline read, not missing data) | Infrastructure | Shipped |
| 2026-07-06 | CDSS weekly ingest — scheduled run succeeded | Deployment | Shipped |
| 2026-07-06 | **PR #46 merged** — emotionally-matched CTAs on all 7 library articles + `sendMagnetEmail` (6 magnet types); MJML Loops wrappers + admin-alert labels for digest/magnet/shortlist | Development | Deployed |
| 2026-07-06 | Loops setup docs restructured — separate live facility emails from new magnet templates (`OFFER_EMAIL_SETUP.md`) | Research | Shipped |
| 2026-07-06–12 | `validate.yml` on push — **still failing** (6th week): narrowed to **35/37** checks; remaining — 34/4,207 publishable missing beds; 1 repeat-offender contradiction (Marquis Oregon City Post Acute Rehab, OR) | QA | Blocked |
| 2026-07-06–12 | **Loops magnet templates** — 6 `LOOPS_MAGNET_*` env vars still needed before magnet emails deliver (code merged; falls back silently until templates live) | Deployment | Blocked |

### Week patterns (2026-07-06 → 2026-07-12)

**Dominant work types:** Infrastructure (~45%), Development (~30%), QA (~15%), Deployment (~10%).

**Themes:**
1. **Missouri narrative depth completed (Loop 12)** — prod load landed 3,833 inspector narratives; severity re-derived from narrative (PR #50); OCR parallelized for remaining backfill (PR #51). MO profiles now show real findings where SOD PDFs exist.
2. **Hub content ops breakthrough (Loop 3)** — self-healing drift audit ends the re-approval treadmill; 16 city hubs auto-repaired on first post-ship ingest. Materiality guard preserves human review when prose context could invalidate.
3. **Ingest ops mature** — OR large batch (+25 Jul 10, +9 Jul 12); MN insertDate surveys advancing daily (+4 to +9 events/probe); first full 10-state run with self-healing L5b green.
4. **Buy-side conversion code complete (Loop 11)** — PR #46 merged; all 7 library articles have emotion-matched CTAs. Blocked only on Loops template setup (owner action).
5. **Validation CI narrowing** — down from multi-check failures to 2 residual invariants (null beds, 1 repeat-offender); freshness list for AZ/PA/IL/MO no longer failing.

**Emerging loops:** None new — Loop 12 validated end-to-end; Loop 3 upgraded in place with self-healing repair step.

**Resolved from prior week:**
- PR #46 library magnet CTAs — merged and deployed.
- MO SOD OCR prod load — 3,833/11,820 deficiencies now have inspector narratives.
- Hub content drift treadmill — self-healing audit shipped Jul 9.

**Open / blocked:**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- Migrations `0049` + `0052` (Facility Watch monitoring) not applied.
- `validate.yml` — fix 34 null-bed publishable facilities; review Marquis Oregon City repeat-offender ranking.
- 6 Loops magnet templates + Vercel env vars before magnet emails go live.
- AZ deficiency backfill (`--mode deficiencies`) — still in progress from prior week.
- Jul 11 WA scheduled ingest — transient pooler shutdown; retry on next cron.

---

## Week of 2026-06-29 → 2026-07-05

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-07-04 | Post-ingest baselines MN +4 insertDate=2026-07-03; AZ +3 inspections (run 28722515007) | Infrastructure | Shipped |
| 2026-07-04 | Cron probe — MN +6 insertDate (max 2026-07-04); all other 9 states no new source data | Infrastructure | Shipped |
| 2026-07-03 | Post-ingest baselines OR/AZ max=2026-07-01; MN insertDate=2026-07-02 (run 28627138554) | Infrastructure | Shipped |
| 2026-07-03 | Cron probe — MN +7 insertDate (max 2026-07-03) | Infrastructure | Shipped |
| 2026-07-02 | Post-ingest baselines OR max=2026-06-30, MN max=2026-06-24; MO spot-check hub path fix in `production_page_spot_check.py` | Infrastructure | Shipped |
| 2026-07-02 | Cron probe — OR +2 (max 2026-07-01), MN +9 insertDate (max 2026-07-02) | Infrastructure | Shipped |
| 2026-07-01 | Cron probe — OR +3, MN +5/+9 insertDate; baselines from run 28483922249 (AZ +5, PA +3, OR +15); **MO added to probe + spot-check** (10-state matrix) | Infrastructure | Shipped |
| 2026-07-01 | **PR #45 merged** — shareable shortlist link (`?shortlist=slug1,slug2`) + `ShortlistSharePanel` (localStorage sync, Web Share API) | Development | Deployed |
| 2026-07-01 | **PR #44 merged** — `LibraryOfferCta` on 4 high-dwell library pages (crisis playbook, tour checklist, deficiency guide, cost guide) | Development | Deployed |
| 2026-07-01 | Press kit + 9 pitch email drafts + `CONTENT_CALENDAR` update | Research | Shipped |
| 2026-06-29 | **PR #41 merged** — Missouri full buildout (10th state): DHSS Socrata directory + FOIA inspections ingest, hub/guides/articles, sitemap routes; 587-license probe 100% join; AZ perf fixes (`React.cache`, rail de-fan-out, migration 0055 snapshot cache); broken link fix (HubDifferentiators `city_slug` via migration 0056); Ahrefs audit A1–A6, B1–B8 | Development | Deployed |
| 2026-06-29 | Fix severity inflation + size-normalize hero severity callout; remove letter grade from mobile facility hero | Development | Shipped |
| 2026-06-29 | `db_invariants.py` — add AZ, PA, IL, **MO** to allowed `state_code` set (resolves prior-week 2,293+ facility flag) | QA | Shipped |
| 2026-06-29 | CDSS weekly ingest — scheduled run succeeded | Deployment | Shipped |
| 2026-06-29–07-05 | `validate.yml` on push — **still failing** (5th week): allowed-state fix shipped; remaining failures — null beds, repeat-offender contradictions, scraper freshness list still missing AZ/PA/IL/MO | QA | Blocked |
| 2026-07-02–05 | **PR #46 in progress** — emotionally-matched CTAs + 6 Loops magnet emails on all 7 library articles (`sendMagnetEmail`); validation CI failing on PR | Development | In progress |
| 2026-07-05 | **PR #47 open** — nightly cron 2026-07-04 MN +4, AZ +3 ingest; spot-check 153/153 pass | Infrastructure | In progress |
| 2026-06-29 | MO SOD/POC OCR pipeline researched — Playwright crawl + Tesseract OCR + fuzzy requirement match; end-to-end verified on Fremont Senior Living; **load not yet run against prod** | Research | Research complete |

### Week patterns (2026-06-29 → 2026-07-05)

**Dominant work types:** Development (~40%), Infrastructure (~35%), QA (~15%), Research (~10%).

**Themes:**
1. **Missouri state launch (10th state)** — full Loop 1 in one PR (#41): ingest + frontend + Ahrefs fixes + AZ perf regression fix bundled. Site headline now "Ten states."
2. **Buy-side conversion deepening** — library offer CTAs (#44), shareable shortlist (#45), magnet-email CTAs on all 7 articles (#46 in progress). Shift from instrumentation (Jun) to conversion surface area.
3. **Ingest pipeline stable** — all 7 scheduled daily cron runs green; MN insertDate surveys advancing daily; MO wired into probe + spot-check Jul 1. First week with zero matrix-level failures since stabilization.
4. **Validation CI partially unblocked** — `db_invariants.py` allowed-state list fixed Jun 29; push-triggered `validate.yml` still red on residual checks (null beds, repeat-offender, stale freshness list).
5. **Press/outreach prep** — press kit + 9 pitch drafts logged; no sends yet.

**Emerging loops:** Library buy-side conversion funnel (Loop 11) — contextual library CTA → Loops magnet email → watch/offer capture → shortlist share. Validated in pieces via PRs #44–#46.

**Resolved from prior week:**
- `db_invariants.py` allowed-state list — IL, PA, AZ, MO added (was P0 backlog item).
- AZ perf regression — `React.cache()` + rail de-fan-out shipped in PR #41.
- HubDifferentiators broken links — `city_slug` in RPC (migration 0056).

**Open / blocked:**
- Migration `0047_hub_content.sql` still not applied in Supabase SQL editor.
- Migrations `0049` + `0052` (Facility Watch monitoring) not applied.
- `validate.yml` — extend scraper freshness list to AZ/PA/IL/MO; fix null beds + repeat-offender contradictions.
- PR #46 — needs 6 Loops transactional templates (`LOOPS_MAGNET_*` env vars) before magnet emails go live.
- MO SOD OCR load — `mo_sod_ingest.py load` not run against prod (inspector narratives still rule-only on MO profiles).
- AZ deficiency backfill (`--mode deficiencies`) — still in progress from prior week.

---

## Prior weeks (month context)

### Week of 2026-06-22 → 2026-06-28

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-06-28 | Post-ingest baselines after run 28304562662 — MN +3 inspections, OR +0 (all 9 states green) | Infrastructure | Shipped |
| 2026-06-27–28 | **First full 9-state ingest success** — run 28304562662: CA, TX, OR, WA, MN, UT, IL, PA, AZ all succeeded; chained validate job (L3 smoke + L5b drift) also green | Deployment | Shipped |
| 2026-06-27 | Evening probe — MN +5 insertDate surveys pending; AZ baseline set to 2026-06-23 | Infrastructure | Shipped |
| 2026-06-27 | Post-ingest baselines OR +3 (max 2026-06-25), MN +6; AZ county hub spot-check slug fix in `production_page_spot_check.py` | Infrastructure | Shipped |
| 2026-06-26 | **AZ deficiency parsing merged** — Playwright DOM scrape for per-deficiency rows (`--mode deficiencies`); re-enables AZ deficiency evaluation after backfill | Infrastructure | Shipped |
| 2026-06-26 | Mobile hub UX — grade badge in hero, prominent Browse CTA on state/county hubs, `scroll-mt` clearance on anchored sections | Development | Deployed |
| 2026-06-26 | Cap severity ratio display at 50× to prevent absurd outlier numbers on facility profiles | Development | Shipped |
| 2026-06-26 | Ingest pipeline hardening — add AZ to weekly matrix; fix TX skip exit code; skip WA on push; reduce matrix to `max-parallel: 1` | Infrastructure | Shipped |
| 2026-06-24–26 | OR/MN baselines advancing — OR through 2026-06-25; MN insertDate surveys through 2026-06-24 | Infrastructure | Shipped |
| 2026-06-22 | CDSS weekly ingest — scheduled run succeeded | Deployment | Shipped |
| 2026-06-22–28 | `validate.yml` on push — failing (4th week): `db_invariants.py` allowed-state list missing IL, PA, AZ | QA | Blocked |

**Key pattern:** Ingest stabilization + AZ deficiency depth. TX skip exit fixed; first all-green 9-state matrix.

### Week of 2026-06-15 → 2026-06-21

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-06-20 | **PR #37 merged** — AZ data display fixes: narrative badge path, hide 0-deficiency stats, per-state regulator labels, sitemap inner-join, 14 title + 4 meta trims | QA | Deployed |
| 2026-06-18 | **PR #34 merged** — Arizona ADHS ingest pipeline Phase 0–5 | Infrastructure | Shipped |
| 2026-06-17 | **Arizona full launch** — 1,908 publishable Directed Care facilities, 6,133 inspections; ninth covered state | Development | Deployed |
| 2026-06-15–21 | Weekly inspection ingest — TX chronic failure marked whole workflow red | Deployment | In progress |
| 2026-06-15–21 | `validate.yml` — failed on every `main` push (3 weeks red) | QA | Blocked |

**Key pattern:** Arizona launch + post-launch YMYL QA (Loop 9 validated).

### Week of 2026-06-08 → 2026-06-14

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-06-14 | **PR #33 merged** — deterministic per-facility offer CTA A/B test | Development | Deployed |
| 2026-06-13 | **PR #31 merged** — buy-side journey instrumentation Phase 1 | Development | Deployed |
| 2026-06-13 | **PR #30 merged** — hub differentiation RPC + CA/UT/IL regulatory pages | Development | Deployed |
| 2026-06-12 | Source-only inspection freshness probe + weekly ingest automation | Infrastructure | Shipped |
| 2026-06-09 | Facility Watch monitoring — email alerts on inspection changes | Development | In progress |
| 2026-06-08 | Weekly multi-state inspection check + ingest pipeline (8 states) | Infrastructure | Shipped |

**Key pattern:** Ingest automation at scale + buy-side journey instrumentation.

### Week of 2026-06-01 → 2026-06-08

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-06-08 | Hub content bulk-publish script + workflow; mobile facility profile engagement pass | Development | Shipped |
| 2026-06-07 | Hub content pipeline Phase 1 — migration 0047, generator, admin review, drift audit | Development | In progress |
| 2026-06-06 | **PR #26 merged** — Pennsylvania frontend launch | Development | Deployed |
| 2026-06-01 | **PR #25 merged** — proximity-based scale interactions | Development | Deployed |

### Week of 2026-05-25 → 2026-05-31

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-05-31 | May 31 analytics audit remediation — all 10 todos | QA | Shipped |
| 2026-05-25 | **PR #24 merged** — Utah audit fixes (7 issues) across all states | QA | Deployed |
| 2026-05-24 | Pennsylvania data-ingest pipeline — DHS HSD + CMS NF overlay (355 facilities) | Infrastructure | Shipped |

### Week of 2026-05-18 → 2026-05-24

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-05-23 | Firecrawl pilot v2 — news monitor + pricing triangulation | Research | Research complete |
| 2026-05-18 | **PR #23 merged** — Utah wiring + nav/label UI cleanup | Development | Deployed |

### Week of 2026-05-11 → 2026-05-17

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-05-16 | **PR #22 merged** — Washington full data rebuild + California truth fixes | Infrastructure | Deployed |
| 2026-05-14 | **PR #20 merged** — 5-layer automated validation and self-healing | Infrastructure | Shipped |
| 2026-05-13 | **PR #16 merged** — Stage 6 analyses (7 data stories) | Research | Shipped |

### Week of 2026-05-04 → 2026-05-10

| Date | Description | Category | Status |
|------|-------------|----------|--------|
| 2026-05-10 | **PRs #1–9 merged** — national homepage, state hubs, facility profile redesign, Watch conversion | Development | Deployed |
| 2026-05-09 | Phase 0 SEO recovery + Texas editorial library | Development | Deployed |

---

## Month-level progress and learning (May → early September 2026)

| Metric | Start (May 4) | End (Sep 6) |
|--------|---------------|-------------|
| States with frontend | CA + partial OR/WA/MN/TX | CA, OR, WA, MN, UT, IL, PA, AZ, **MO** (TX hidden) — **10 covered** |
| Merged PRs | — | 58 total (#1–#77, #87–#95, **#106**, **#113**; probe-only merges dominate Aug–Sep; gaps at #27–29, #32, #35–#36, #38–#40, #42–#43, #47–#49, #52, #55, #61, #63, #66, #68, #74, #78–#86, #92–#105, #107–#112, #114–#116) |
| Publishable facilities | ~850 (CA-heavy) | ~4,450+ (MO 267 publishable; AZ 1,908 Directed Care) |
| MO inspector narratives | 0 | 3,833 / 11,820 deficiencies (32%) |
| Validation layers | 0 | 5 (L1–L2 in CI, L3 smoke in ingest workflow, L5 post-ingest, L5b hub drift **+ self-healing repair**) |
| Scheduled ingest workflows | 1 (CA-only) | 2 (CA weekly + **10-state** daily inspection matrix + **State Watch dispatch**) |
| Email provider | Resend | Loops (audience + transactional + Watch alerts + **paid watch** + magnet emails — magnets pending) |
| Revenue products | 0 | **Facility Watch Premium** ($9/mo, $59/yr) — concierge MVP live |

**Key learnings logged (cumulative):**
- Pull broad, filter via signals — never prefilter at scrape (`SCRAPER_MODEL.md`).
- Physical city from Census Geocoder, not directory CSV city field.
- City-first hub strategy beats county replication (Ahrefs: zero county query volume).
- Supabase session pooler caps parallel CI matrix jobs — `max-parallel: 1` required at 9+ states.
- **(Jun 17):** AZ Care Check REST API viable for inspection ingest; Directed Care = memory care gate.
- **(Jun 20):** States without row-level deficiency data must not show CA-specific Type-A/B stats.
- **(Jun 21):** `validate.yml` red for weeks — invariant config drifts when new states ship.
- **(Jun 22):** Salesforce Experience Cloud blocks guest Aura API — Playwright DOM scrape for AZ deficiencies.
- **(Jun 26):** TX ingest failure was exit-code bug in skip logic, not missing data.
- **(Jun 28):** Chained validate job passes after ingest workflow; push-triggered `validate.yml` fails on stale L1/L2 invariants.
- **New (Jun 29):** MO FOIA Excel is TAG-level only — rule text in `description`, not inspector finding; real narratives live in ShowMeLTC SOD/POC PDFs (OCR pipeline).
- **New (Jun 29):** AZ perf regression root cause — deficiency backfill enlarged peer corpus + ~60 live `facility_snapshot` RPCs per page; fix = `React.cache()` + strip RPC from discovery rails.
- **New (Jun 29):** `facilityProfilePath(state, city, facility)` is canonical for 3-segment facility URLs — prevents HubDifferentiators-style broken links.
- **New (Jul 1):** Buy-side conversion surfaces expanding beyond facility pages — library articles are high-dwell capture points.
- **New (Jul 9):** Hub drift self-healing — repair `data-stat` spans at audit time (not render time); materiality guard for prose-invalidating metric moves; supersedes set-only drift design.
- **New (Jul 12):** MO severity from narrative — keyword match on inspector prose comparable to rule-text rate (6.75% vs 7.77% severity 4); no runaway inflation.
- **New (Jul 12):** MO SOD OCR parallelization — `ProcessPoolExecutor` with `OMP_THREAD_LIMIT=1`; ~2× throughput (memory-bandwidth bound, not linear with cores).
- **New (Jul 13):** OR violations ingest had zero idempotency — monthly full-CSV re-runs re-inserted every row; fix = `(inspection_id, description)` guard when `code IS NULL`.
- **New (Jul 13):** State Watch alerts are scan-ledger gated — partial/failed scans send no family-facing email; subscriber `baseline_at` prevents historical noise.
- **New (Jul 19):** Premium replaces free per-facility watch — `alerts_eligible` gates dispatch; display names formatted at render, never mutated in DB (slug stability).
- **New (Jul 19):** Stripe Price IDs with trailing newlines in Vercel env silently break checkout — trim on read.
- **New (Jul 23):** MN regulator can drop large insertDate batches (+99) that daily incremental probes under-count — post-ingest baseline commits are the ground truth for catch-up.
- **New (Jul 26):** Weekly state source scan hard-fails on expected TX TULIP skip; `notify_scan_failure.py` also fails when Loops admin-alert template lacks `submittedAt` — breaks operator alerting on partial scans.
- **New (Jul 20):** Layer 0 source contract checks — validate live upstream API shapes (CMS NH, Census Geocoder) before ingest; complements DB-only Layers 1–5.
- **New (Jul 28):** Clearing visual redesign is presentation-only — token remap in `globals.css`; never ship prototype headlines, thinner home IA, or free Watch CTAs from design handoff.
- **New (Jul 28):** Premium CTA belongs under the first plain-language inspection summary — mid-page duplicate module causes CTA fatigue; anchor scroll still targets `#facility-watch-premium`.
- **New (Aug 2):** Nightly ingest probe PRs can backlog without blocking spot-checks — 6 days of open probes (#76–#82) while last merge was #73 (Jul 25); regulator deltas staged but not in production until PRs merge.
- **New (Aug 5):** After a multi-day probe merge gap, a single merged probe can trigger bulk catch-up ingest (MN +20 probe → +15/+7 post-ingest) — staged regulator deltas compound when matrix ingest finally runs.
- **New (Aug 5):** Stale probe baselines (MN stuck at 2026-07-28) require manual resolution after backlog clears — GHA run ID must be traced to update `probe_inspection_freshness.py` comments.
- **New (Aug 9):** Weekly scan ingest can succeed while L5 post-ingest fails — alert dispatch is correctly gated but operator gets no clean failure signal when `notify_scan_failure.py` also fails on Loops template.
- **New (Aug 16):** L5 post-ingest failures are matrix-wide, not state-specific — Aug 16 Sunday scan shows MN, OR, UT, CA all failing L5 while ingest steps succeed; alert dispatch correctly skipped on every state.
- **New (Aug 16):** Probe merge cadence can continue without post-ingest baseline commits — #94–#95 merged Aug 12–13 but last baseline commit on main remains Aug 8; probe script baselines may drift from committed state.

- **New (Aug 17):** Sunday GHA run 31935924974 ingested OR +11 (to 2026-08-14) and MN +16 (to 2026-08-13) despite L5 marking every state job failed — nightly probes must treat Sunday catch-up as the freshness baseline.
- **New (Aug 22):** Second ingest merge regression within a month — no probe PR merged Aug 14–22; OR backlog compounds in superseding open PR chain (#98→#101: 3→13 rows).
- **New (Aug 22):** Nightly probe automation lacks `DATABASE_URL` and cannot `workflow_dispatch` ingest (403) — merge to main is the only ingest trigger path.
- **New (Aug 26):** Single probe merge (#106) after 10-day gap triggered bulk matrix catch-up — GHA 33021970807 ingested OR +11 and MN +5 in one run; validates Aug 5 learning that staged deltas compound on merge.
- **New (Aug 26):** `validate.yml` scraper-freshness invariant regressed 35/37 → 31/37 after ingest — `updated_at` freshness checks may lag actual per-state ingest cadence; tune thresholds or exclude states with Sunday-only catch-up.
- **New (Aug 30):** Sunday GHA (Aug 23 run 32627736751) is the primary catch-up path when nightly probe merges stall — OR +28/AZ +46/CA +81 ingested before #106 nightly merge closed the gap.
- **New (Sep 1):** Boom-bust probe merge cadence — #113 merged Sep 1 after Aug 26 #106 recovery, then 5-day re-gap (Sep 2–6); OR/MN deltas compound in superseding chain #114→#115→#116 without production ingest.
- **New (Sep 6):** L5 post-ingest failures persist into September GHA runs (33569498104 Sep 1; 34031195270 Sep 6) — ingest steps succeed but alert dispatch remains blocked matrix-wide.
- **New (Sep 20):** Sep 20 Sunday GHA **35511299137** completed failure — closes Sep 14–20 in-progress item; bulk catch-up still depends on merge-triggered runs.
- **New (Sep 22–26):** Post-ingest baseline PR chain (#135–#143) restores committed `probe_inspection_freshness.py` ground truth after GHAs without waiting for the next regulator delta — manual merge per PR remains the bottleneck.
- **New (Sep 27):** First non-Clearing product UX since Jul 30 — optional Venmo support ask after full-record email capture (#144); validation CI still red on product merges.
- **New (Oct 26):** **#187** — `validate.yml` should fail only on **published** YMYL errors; ended **22-week** red streak but did not auto-fix **schedule** weekly scan or **Customer promise audit**.
- **New (Nov 8):** **CI green ≠ loop green** — merge validation passes on probe PRs while **schedule** matrix (**41316847867**, **42490606983**) and promise audit stay red; operator merge still required to ingest.
- **New (Nov 15):** Eight nights of open OR/MN probe PRs (**#219–#224**) without a `main` merge reproduce pre-**#187** staleness — probes document backlog but do not ship data.

**Week-over-week trajectory:**
- **Jun 1–8:** Content automation (hub pipeline) + PA ship + mobile engagement.
- **Jun 8–14:** Ingest automation at scale + hub differentiation + buy-side journey instrumentation.
- **Jun 15–21:** Ninth state launch (AZ) + post-launch YMYL QA. Shift to "run pipelines + ship states fast."
- **Jun 22–28:** Pipeline stabilization (9-state all-green) + AZ deficiency depth + mobile hub polish.
- **Jun 29–Jul 5:** Tenth state (MO) + buy-side conversion surfaces + stable ingest ops. Shift to "ship states + grow conversion + deepen narratives."
- **Jul 6–12:** MO narrative completion + hub content self-healing + ingest ops at scale. Shift to "deepen data quality + reduce manual ops overhead."
- **Jul 13–19:** State Watch reliability + Facility Watch Premium monetization. Shift to "ship revenue product + harden alert infrastructure."
- **Jul 20–26:** Post-launch ops cadence — nightly ingest probes dominate; no new feature PRs. Shift to "keep data fresh + fix alert/validation infrastructure debt."
- **Jul 27–Aug 2:** Design refresh + funnel polish resume; ingest probe merge regression surfaces. Shift to "improve conversion UX while unblocking data freshness pipeline."
- **Aug 3–9:** Ingest ops recovery — merge cadence restored, bulk OR/MN catch-up ingested; no new features. Shift to "stabilize data pipeline + close infrastructure debt (validation, scan alerts, stale PRs)."
- **Aug 10–16:** Ingest ops steady — OR/MN probes through Aug 13; L5 failures escalate to matrix-wide; stale PR debt grows. Shift to "fix L5 post-ingest + operator alerting before next state launch or feature work."
- **Aug 17–23:** Ingest merge regression returns — 10-day merge gap; OR backlog compounds in open PRs; Sunday GHA provides partial catch-up. Shift to "unblock probe auto-merge + fix L5/alerting before data staleness affects family-facing alerts."
- **Aug 24–30:** Merge gap partially closed (#106); Sunday + post-merge GHA runs advance OR to 2026-08-25 and MN to 2026-08-19; validation CI regresses on freshness invariants. Shift to "tune validation invariants to match ingest cadence + auto-commit baselines + batch-close stale PRs."
- **Aug 31–Sep 6:** Boom-bust merge cadence resumes — single #113 merge then 5-day gap; OR +8 / MN insertDate +8 pending in #116; L5 still blocks alerts. Shift to "break probe merge dependency (auto-merge or baseline-only commits) + fix L5 root cause."
- **Sep 7–13:** Four-night merge streak (#119–#122) recovers Sep 2–6 gap; L5/validate unchanged.
- **Sep 14–20:** Six-day merge gap then #129–#130 bulk MN +52; Sep 20 GHA completes failure.
- **Sep 21–27:** Daily merges + post-GHA baseline PRs; #144 support ask ships; L5/validate/alert blockers unchanged. Shift to "auto-merge baseline PRs + fix L5/validate so alerts and CI reflect ingest reality."

---

## Repeatable loops

### Loop 1 — New state launch

```
scrape universe → parity audit → recompute_publishable → frontend config
  → county/city hubs + articles → PR + Vercel preview → merge → smoke test
  → [post-launch] YMYL QA (Loop 9)
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Scrape licensed universe | Trigger | Partial | Per-state Python ingest scripts |
| Parity audit vs playbook | Yes | No | `docs/NEW_STATE_PLAYBOOK.md` checklist |
| `recompute_publishable.py` | Trigger | Yes | Manual `--apply` |
| Frontend config + hubs + articles | Yes | No | ~15 files per state |
| PR + preview deploy | Yes | Partial | Vercel auto-preview on PR |
| Post-deploy smoke test | Yes | No | `smoke_test.py` — manual, not in CI |
| Post-launch YMYL QA | Yes | Partial | Ahrefs + sitemap diff; see Loop 9 |

**Last run:** Colorado **#205** (Oct 31 ingest + national directory); Illinois + Missouri narrative summaries on `main` (**c0fdde9**, Oct 31) after parity audit draft. Prior: Missouri PR **#41** (Jun 29). **Automation opportunity:** scaffold script from nearest state config; auto-update `db_invariants.py` allowed-state + freshness lists on launch; IL/MO-style summarization batch checklist tied to `ERRORS.md` IL/MO entries.

---

### Loop 2 — Weekly data ingest (California)

```
cdss-weekly-ingest.yml (Mon 10:00 UTC) → ccld_citations_ingest → hub_content_drift_check
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| CDSS citation scrape | No | Yes | Cron + `workflow_dispatch` |
| Post-ingest validation (L5) | No | Partial | `post_ingest_check.py` not yet chained in CDSS workflow |
| Hub content drift audit (L5b) | No | Yes | Flags `drift_detected`; hides stale content |

**Last run:** Scheduled success Jun 29. **Automation opportunity:** chain `post_ingest_check.py` in CDSS workflow; alert on failure.

---

### Loop 3 — Hub content generation → publish *(upgraded Jul 9: self-healing drift)*

```
generate_hub_content.py → admin review (/admin/hub-content) → approve → publish
  → [next ingest] drift_check → auto-repair data-stat spans OR flag+suppress if material
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Draft generation | Trigger | Yes | `generate-hub-content.yml` (manual dispatch) |
| Stats verification gate | No | Yes | `verifyHubStats` / `verify_stats` — deterministic |
| Human prose review + edit | Yes | No | HTML-source editor |
| Approve + publish | Yes | Partial | Admin UI; `bulk_publish_hub_content.py` + workflow |
| Drift re-audit | No | Yes | Runs on every CDSS + weekly ingest |
| **Auto-repair minor drift** | No | Yes | **New Jul 9:** patches `<span data-stat>` in place; refreshes `stats_snapshot` |
| **Materiality guard → re-approve** | Yes | Partial | Zero-crossing, 50% line, >25pt pct move, >2× count change → flag-and-suppress |

**Last run:** Jul 9 shipped self-healing; Jul 11–12 ingest run 29171558204 — L5b green (16 hubs auto-repaired on first live run Jul 9). **Blocked:** migration 0047 not applied in prod SQL editor.

---

### Loop 4 — Deploy QA

```
merge to main → Vercel production deploy → smoke_test.py → Ahrefs/Clarity audit → fix regressions
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Merge + deploy | Yes | Yes | `main` auto-deploys to production |
| L1+L2 validation CI | No | Yes | `validate.yml` on push — **green on `main` since Oct 26 #187**; was failing **22 weeks** at **31/37** |
| L3 smoke tests | No | Partial | Chained in ingest workflow — green on recent runs |
| External audit (Ahrefs/Clarity) | Yes | No | No new audit this week |

**Last run:** Nov 30–Dec 6 — **`validate.yml` success** on **twenty-one** merges (**#283–#305**). **`Comparison Guards`** on Vercel **deployment_status** — green on production after **#305** (**47555695304**). **`Customer promise audit` failure** nightly Dec 1–4 (continues since Oct 26). **#301** open — decision follow-up sender wired to audit ledger when merged. **#239** notes production smoke false positives on `$undefined` in page source. **Automation opportunity:** fix **Customer promise audit**; stabilize **Comparison Guards** on preview deploys; smoke visible-text-only then drop `|| true` on weekly workflow.

---

### Loop 5 — SEO/analytics audit remediation

```
Ahrefs or Clarity audit → triage findings → fix → validate → deploy → re-audit
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Audit execution | Yes | Partial | Ahrefs script in repo; Clarity passive |
| Triage + prioritize | Yes | No | Jun 29: MO launch + AZ perf regression |
| Fix + PR | Yes | No | PR #41: A1–A6, B1–B8 |
| Re-audit | Yes | No | |

**Last run:** Nov 30–Dec 6 — sitemap `lastmod` tied to profile/hub template release (**#303**); city/state headline counts match publishable universe (**#296–#298**); **#295** removes aggregate rank schema from public pages. **Automation opportunity:** scheduled sitemap diff; **#268** headline gate before merge.

---

### Loop 6 — Research pilot → ship or kill

```
hypothesis → pilot script → honest results doc → MEMORY.md decision → ship or archive
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Pilot run | Trigger | Partial | Firecrawl pilots (news, pricing) |
| Results documentation | Yes | No | `FIRECRAWL_PILOT_RESULTS.md` |
| Go/no-go decision | Yes | No | Pricing killed; news v2 at 96% |
| Production integration | Yes | No | None shipped to prod yet |

**Last run:** MO SOD OCR pipeline Jun 29 — Playwright + Tesseract verified on Fremont Senior Living; load pending. Firecrawl v2 May 23.

---

### Loop 7 — Multi-state weekly inspection ingest

```
probe_inspection_freshness.py → weekly-inspection-ingest.yml (per-state matrix)
  → post_ingest_check.py (L5) → baseline commit on main
  → [Sep 2026+] post-ingest baseline PR (cron) after GHA run ID → merge
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Source freshness probe | No | Yes | Read-only; no DB writes |
| Per-state ingest | No | Yes | Matrix: CA, TX, OR, WA, MN, UT, IL, PA, AZ, **MO**; daily 23:00 UTC |
| Post-ingest validation (L5) | No | Partial | Chained per-state (`|| true`) |
| Baseline commit | No | Partial | Auto-commit on delta |
| Pooler-aware parallelism | No | Yes | `max-parallel: 1` (sequential) |

**Last run:** Dec 7–13 — **#315** OR idempotency; nightly baseline sync PRs **#309**/**#314**/**#316**/**#317** (still open); **no** probe merges; legacy **#276**/**#221** unchanged. **Automation opportunity:** single standing probe PR (**#239**); auto-close superseded nights; OR duplicate-row cleanup after **#315**.

---

### Loop 8 — State + Facility Watch alerts *(upgraded Jul 13: scan-ledger driven)*

```
weekly-inspection-ingest.yml → state_scan_runs ledger → dispatch_watch_alerts.py
  → Loops area/facility change templates (baseline-gated, deduplicated)
  → [facility] Premium checkout (Loop 13) or legacy free watcher (alerts_eligible)
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Weekly state scan | No | Yes | Consolidated workflow; CA included; TX manual-fail |
| Per-source outcome ledger | No | Yes | `state_scan_sources` — migration 0060 |
| Facility/public-record fingerprints | No | Yes | `state_scan_facility_deltas` |
| Alert dispatch (area + facility) | No | Yes | Only on `completed` scan; `watch_alert_deliveries` dedupe |
| Subscriber baseline at signup | No | Yes | No historical backfill noise |
| County-scoped ingest (OC catch-up) | Trigger | Partial | `ingest_ca()` direct dispatch; recipient-filtered alerts |
| Legacy free facility watch | No | Yes | `alerts_eligible=true` rows still dispatch |
| Paid Premium path | Yes | Partial | See Loop 13 — concierge fulfillment manual |

**Last run:** Dec 7–13 — Dec 6 **schedule** **47674304757** **failure** (~4h) — **sixth** consecutive Sunday red. Last green scan **45909464140** (Nov 26 `workflow_dispatch`). **`Customer promise audit` failure** through Dec 12. **#301** open (dirty merge vs `main`). **Automation opportunity:** fix **schedule** workflow conclusion; fix promise audit; rebase + merge **#301** after Loops template.

---

### Loop 9 — Post-launch YMYL QA *(validated Jun 20, Jun 29)*

```
new state deploy → spot-check facility + hub pages → Ahrefs/sitemap audit
  → fix misleading stats/copy/schema → PR → redeploy
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Spot-check facility profiles | Yes | No | AZ Jun 20; MO `deficiencyTextIsRuleOnly` flag |
| Ahrefs health score / sitemap diff | Yes | Partial | `sitemap_diff.py`, Ahrefs crawl |
| Fix state-specific stat labels | Yes | No | MO: "Regulation cited" vs "Verbatim citation text" |
| Update `db_invariants.py` allowed states | Yes | No | Fixed Jun 29 for MO; freshness list still stale |
| PR + redeploy | Yes | Partial | PR #41 bundled launch + fixes |

**Last run:** Dec 7–13 — **#320** CA ALW badge ingest validates post-launch spot-check pattern (browser preview + match table). Missouri Jun 29 (PR #41) remains last full-state launch QA. **Automation opportunity:** extend launch checklist to supplementary open-data badges; WA queue (**#291**) → refetch batch.

---

### Loop 10 — State deficiency depth backfill *(validated Jun 22–26)*

```
launch with narrative-only → research API/DOM endpoint → Playwright or API backfill
  → re-enable frontend deficiency stats → post-launch YMYL QA (Loop 9)
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Endpoint research (API vs DOM) | Yes | Partial | Browser agent, Aura probe, bundle grep |
| Playwright scrape mode | Trigger | Yes | `--mode deficiencies`; ThreadPoolExecutor workers |
| Per-inspection delete-replace | No | Yes | Resumable via `NOT EXISTS` + `--offset` |
| Frontend re-enable | Yes | No | `HAS_DEFICIENCY_TABLE`, severity tags, copy |
| Backfill run | Trigger | Partial | Long-running; 3 concurrent Playwright workers |

**Last run:** Arizona Jun 22–26 — Playwright DOM scrape shipped; backfill still in progress. **Automation opportunity:** generic Playwright deficiency scaffold.

---

### Loop 11 — Library buy-side conversion *(emerging Jul 1)*

```
identify high-dwell library article → contextual CTA (emotion-matched)
  → Loops magnet email or offer capture → watch/shortlist → share link
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Article selection (dwell time / intent) | Yes | Partial | Clarity session replay |
| CTA copy + placement | Yes | No | PR #46: 7 articles, 6 magnet types |
| Loops template setup | Yes | No | 6 `LOOPS_MAGNET_*` env vars needed |
| Capture endpoint | No | Yes | `/api/watch/digest` with `magnet` field |
| Shortlist share | No | Yes | PR #45: `?shortlist=` + `ShortlistSharePanel` |
| A/B measurement | No | Partial | Clarity tags from Phase 1 instrumentation |

**Last run:** Nov 23–29 — **#248** operator confirm form (outreach capture); discovery guides unchanged from **#234**. **Blocked:** 6 `LOOPS_MAGNET_*` env vars; **`Customer promise audit` nightly failure** through Nov 27. **Automation opportunity:** fix promise audit; tie confirm-form submissions to Loop 11 magnet flow when templates exist.

---

### Loop 12 — MO SOD/POC narrative backfill *(validated Jun 29, completed Jul 12)*

```
FOIA tag-level ingest (rule text only) → research real narrative source
  → Playwright crawl ShowMeLTC → Tesseract OCR → fuzzy-match to deficiency rows → load
  → [optional] re-derive severity from narrative
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Portal crawl (WebForms) | Trigger | Yes | `mo_sod_ingest.py crawl` — Playwright required |
| PDF OCR + parse | Trigger | Yes | Tesseract; `token_set_ratio` fuzzy match; **parallelized PR #51** |
| DB load | Trigger | Yes | `mo_sod_ingest.py load` — sets `inspector_narrative` |
| Severity re-derive | Trigger | Yes | Migration 0061 + `load()` keyword check (PR #50) |
| UI relabel until loaded | No | Yes | `deficiencyTextIsRuleOnly` flag in MO profile config |
| Remaining backfill | Trigger | Partial | 7,987/11,820 still rule-text only (pre-2019 or unmatched) |

**Last run:** Jul 12 — prod load complete (3,833 narratives); severity re-derived (PR #50); OCR parallelized (PR #51, ~2× throughput). **Automation opportunity:** nightly crawl for new SOD PDFs post-ingest; auto-trigger load + severity after OCR.

---

### Loop 13 — Paid Facility Watch launch *(new Jul 19)*

```
feature flag on → Stripe checkout → webhook entitlement → Loops paid welcome
  → [manual] Firecrawl monitor setup + curated alert forwarding (concierge MVP)
  → [deferred] automated Firecrawl provision + signed webhooks (~5–10 subscribers)
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Stripe Products + Prices | Yes | No | $9/mo, $59/yr; trim env values on read |
| Checkout + webhook sync | No | Yes | `facility_watch_subscriptions` (migration 0063) |
| Close free per-facility signup | No | Yes | 410 on `/api/watch`; Premium CTA only |
| Legacy watcher preservation | No | Yes | `alerts_eligible` (migration 0064) |
| Paid welcome email | No | Yes | Loops paid-watch template |
| Concierge Firecrawl setup | Yes | No | Operator creates monitors; see `FACILITY_WATCH_CONCIERGE.md` |
| Curated alert forwarding | Yes | No | Phase 1 promise: "usually within a day" |
| Controlled live purchase QA | Yes | No | Owner: $9 purchase → entitlement → cancel/refund |
| TX/MO exclusion | No | Yes | No paid CTA until official scans dependable |

**Last run:** Nov 7 **5364e8a** — free Watch path via completed records request (Premium/concierge unchanged). Jul 19 **#60** + Jul **#77** chrome. **Blocked:** operator QA (live $9 purchase + first concierge fulfillment). **Automation opportunity:** Firecrawl provision after webhook; delivery ledger (Phase 2).

---

### Loop 14 — Presentation-only design refresh *(new Jul 28)*

```
design handoff → scope guard (MEMORY.md) → token remap in globals.css
  → extend chrome page-by-page → preserve copy/offers/SEO → PR + preview QA → merge
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Design handoff review | Yes | No | Clearing `1c` + pages zip |
| Scope guard (presentation-only) | Yes | No | MEMORY.md: no prototype headlines, no free Watch CTAs, no GovernanceBar removal |
| Token / CSS remap | Yes | No | `--color-paper` → `#FBF9F4`; `--color-clearing-*` tokens |
| Page-by-page chrome extension | Yes | No | Home → hubs → listings → profiles → library |
| Preview QA (sections + offers intact) | Yes | Partial | PR #77 test plan checklist |
| Merge + deploy | Yes | Yes | PR #77 Jul 30 |

**Last run:** Jul 28–30 — Clearing visual system shipped site-wide (PR #77). **Automation opportunity:** visual regression screenshot diff on key routes; automated checklist that GovernanceBar + magnet CTAs + Premium paths still present post-redesign.

---

### Loop 15 — AEO editorial publish *(emerging Oct 31)*

```
draft article (published=false) → review UI → approve → public URL
  → deepen live articles (FAQ/schema) → citation panel when public → sitemap/index signals
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Author draft + register route | Yes | Partial | **#199–#202** batch |
| Approval gate | Yes | Yes | **#198** hides until reviewed |
| Editorial approve | Yes | No | Blocks citation panel rerun |
| FAQ / schema / depth pass | Yes | Partial | **#203** on eight live articles |
| Ship public guides + canonical SEO | Yes | Partial | **#206** publishes how-to guides |
| Citation panel | Trigger | Partial | Blocked until articles public (**#202** note) |

**Last run:** Nov 30–Dec 6 — **#287** documents licensed-home listing goal in **MEMORY.md**; facts-first copy on live pages supersedes draft-only AEO backlog for public claims. Hidden **#199–#200** still awaiting approval. **Automation opportunity:** **#268** indexability gate; approve → citation panel.

---

### Loop 16 — Facts-first Phase 1 + snapshot performance *(new Dec 2026)*

```
YMYL audit / reviewer rulings → remove or guard unverified claims (grades, ranks, referrals)
  → licensed-home breadth + honest empty states → precompute facility_snapshot
  → stale-OK read path + incremental rebuild → edge cache + geo policy → Comparison Guards on deploy
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Claim inventory + reviewer sign-off | Yes | Partial | **#299**, **#303** copy rulings |
| Remove aggregate scores from UI/schema | Yes | No | **#295** |
| Guard comparison layers when unmeasured | No | Yes | **#302** + **Comparison Guards** CI |
| Reversible thin-state hide | Yes | No | **#300** TX until TULIP depth |
| Snapshot store + precompute | No | Yes | **#303**, **#304** |
| CDN/page cache TTL policy | Yes | Partial | **#297**, **#305** (city 7d, facility 6h) |
| Nightly snapshot cache cron | No | Partial | **47540610691** **failure** Dec 5 — fix path |
| Deploy-time regression guards | No | Yes | **Comparison Guards** on **deployment_status** |

**Last run:** Dec 21–27 — state hub counts/dates/coverage (**#404**); perf follow-up (**#407**). Prior: ALW claim removal, authored labels, CareScout medians (Dec 14–20). **Automation opportunity:** extend guards to preview deploys without noise; `test:state-record-dates` pattern for other hubs.

---

### Loop 17 — Search crawl budget + reports conversion *(new Dec 2026)*

```
GSC / Clarity insight → ship SEO or UX fix (robots, indexability gates, offer placement)
  → add guard scripts → deploy → Search Console / Clarity verification (~2 weeks)
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Measure crawl mix + dead clicks | Yes | Partial | GSC crawl stats; Clarity heatmaps (**#318**, **#319**) |
| `robots.txt` / link gating changes | Yes | No | Disallow `_rsc`; `linksToFullReports` shared with noindex (**#318**) |
| Conversion surface parity | Yes | No | Same `assignOffer` on `/inspections` (**#319**) |
| Regression tests | No | Yes | `test:robots`, `test:reports-link`, `test:reports-offer` |
| Post-merge monitoring | Yes | Partial | URL Inspection + Dec ~26 crawl-stats check |

**Last run:** Dec 21–27 — **#394** GSC template remediation (facilities 308, licensing titles, library snippets); **#398**/**#401**/**#403** CA research/report stack. Prior: **#385**/**#386** (Dec 14–20). **Automation opportunity:** scheduled GSC crawl-stat diff; Clarity funnel alert when reports `offer_convert` / session moves.

---

### Loop 18 — California supplementary open-data badge *(new Dec 2026)*

```
identify family search gap → find regulator open data → ingest + strict match → profile badge + FAQ
  → monthly workflow with row-count guard → spot-check ambiguous rows stay off-site
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Source selection | Yes | No | DHCS ALW ArcGIS layer (**#320**) |
| Ingest + match | Trigger | Yes | `scrapers/ca_alw_ingest.py`; `match_ca_alw()` |
| Publish guard | No | Yes | Refuses feed &lt;800 rows; ambiguous never badged |
| Monthly cron | No | Yes | `.github/workflows/ca-alw-ingest.yml` |
| Hub list page | Yes | No | Follow-up: Medi-Cal waiver browse on CA hubs (not in **#320**) |

**Last run:** Dec 12–13 — **#320** + migrations **0093–0096** applied; **798** homes matched, **522** publishable badged. **Automation opportunity:** hub browse page generation from `ca_alw_listed_as_of`.

---

### Loop 19 — Inspection summary pipeline *(new Dec 2026)*

```
fix loader counts + caps → state parser / recount → hide or skip thin surfaces
  → draft summary (code facts) → QA gate → manual workflow_dispatch → optional peer-band rules
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Loader truth fixes | Yes | Partial | **#343**, **#334**, **#336** |
| Parser + FOIA recount | Trigger | Partial | IL **#360–#363**; OR text **#359** |
| Thin-data UX hide | Yes | No | OR **#339** |
| Weekly scan skip gates | Yes | Partial | WA summaries off until backlog read (**#342**) |
| Draft + QA + CLI flags | Trigger | Partial | **#344**, **#367–#372**, **#379**, **#382** |
| Operator batch runs | Yes | No | `--cited-since`, `--only-table`, plain-refresh on `main` |

**Last run:** Dec 21–27 — **#390** CA cited-deficiency prompts + QA holds; **#392** stale-summary invalidation across loaders; MN date cap at post (**#389**). Prior: IL/OR parser + workflow stack (Dec 14–20). **Automation opportunity:** queue facilities from missing-summary audits; auto-open draft PR per state batch.

---

### Loop 20 — Hub / browse SQL performance *(new Dec 2026)*

```
identify timeout (build or request) → SQL aggregate or materialized view migration
  → single-query page loader → validate.yml + Comparison Guards → deploy
```

| Step | Manual? | Automated? | Notes |
|------|---------|------------|-------|
| Profile slow query | Yes | Partial | Build timeouts **#376**; browse 60s **#370** |
| Migration + backfill | Yes | Partial | **0098**, **0099**, **0107** |
| Replace N+1 or disk sort | Yes | No | **#358**, **#369**, **#381** |
| Deploy + guard | No | Yes | **validate.yml** + **Comparison Guards** green |

**Last run:** Dec 21–27 — **#384** cross-instance `unstable_cache` for state stats; **#396** 10s public fetch timeout; **#407** state dates without extra inspection query. Prior: migrations **0098**/**0099**/**0107** (Dec 16–19). **Automation opportunity:** `EXPLAIN` budget test in CI for hub/browse RPCs.

---

## Automation priority backlog

| Priority | Loop | Gap | Effort |
|----------|------|-----|--------|
| P1 | Loop 7 | Adopt single standing probe PR per **#239** (legacy stacks superseded by **#308+**) | Owner action |
| P0 | Loop 8 | **`schedule` scan** — **50633704630** **failure** Dec 20 after **49177639147** green; diagnose vs MN volume spike | Small |
| P0 | Loop 8 | Confirm **`Customer promise audit`** green after **#405** User-Agent (failures through **Dec 25** **51843145891**); then reconcile promise drift | Small |
| P0 | Loop 7 | Merge latest MN probe (**#402**) after operator ingest; batch-close **#308–#329**, **#355**, **#391**, **#395**, **#397** | Owner action |
| P1 | Loop 19 | Automate summary batch queue from missing-summary / state audit reports | Medium |
| P1 | Loop 20 | CI `EXPLAIN` or query-budget smoke on hub/browse loaders | Medium |
| P0 | Loop 8 | Rebase + merge **#301** — create Loops “Decision follow-up” + `LOOPS_DECISION_FOLLOWUP_ID` | Owner + Small |
| P0 | Loop 13 | Operator QA — one controlled live $9 purchase → webhook → welcome → cancel/refund; first concierge fulfillment | Owner action |
| P1 | Loop 17 | Scheduled GSC crawl-stat regression + Clarity reports-offer funnel check | Medium |
| P1 | Loop 18 | CA ALW waiver browse on city/county hubs (follow-up from **#320**) | Medium |
| P1 | Loop 7 | Oregon DELETE duplicate Dec 6 inspection rows after **#315** in weekly path | Small |
| P0 | Loop 3 | Apply migration 0047 in Supabase SQL editor | Owner action |
| P0 | Loop 15 | Editorial approve hidden **#199–#200** articles → rerun citation panel | Owner action |
| P0 | Loop 4 | Smoke test: visible-text-only check; then remove `|| true` on weekly workflow (**#239** follow-up) | Small |
| P1 | Loop 7 | **Skip or auto-close superseded probe PRs** when **`main` baseline commit** (e.g. **6e123df**) lands | Small |
| P1 | Loop 7 | Auto-**merge** post-ingest baseline PRs after green GHA | Small |
| P1 | Loop 4 | Merge Layer 0 source contract checks (`ee312af`) into `validate.yml` | Small |
| P1 | Loop 11 | Create 6 Loops magnet templates + Vercel env vars | Owner + Small |
| P1 | Loop 13 | Firecrawl concierge playbook automation (provision monitors from webhook) | Medium |
| P1 | Loop 12 | Expand MO SOD crawl beyond loaded facilities; nightly auto-crawl post-ingest | Medium |
| P1 | Loop 10 | Complete AZ deficiency backfill (`--mode deficiencies`) | Medium (running) |
| P1 | Loop 9 | Post-launch checklist: invariant allowed + freshness lists on COVERED_STATES change (CO **#205**, IL/MO Oct 31) | Small |
| P1 | Loop 2 | Chain `post_ingest_check.py` after CDSS ingest | Small |
| P1 | Loop 4 | Post-deploy `smoke_test.py` in GitHub Actions | Medium |
| P2 | Loop 3 | Auto-trigger hub draft generation for guard-blocked drift rows (5 cities on first run) | Medium |
| P2 | Loop 1 | New-state scaffold generator from playbook | Medium |
| P2 | Loop 10 | Generic Playwright deficiency scaffold for Salesforce Experience Cloud states | Medium |
| P2 | Loop 11 | Dwell-time → CTA placement recommender | Medium |
| P2 | Loop 14 | Visual regression screenshot diff on key routes post-redesign | Medium |
| P2 | Loop 15 | Approve-triggered citation panel + sitemap ping | Medium |
| P3 | Loop 5 | Scheduled sitemap/meta diff script | Medium |
| — | Loop 4 | ~~Fix `validate.yml` 31/37~~ — **done Oct 26 #187** | — |
| — | Loop 7 | ~~Nine-day `main` freeze~~ — **ended Nov 16** (**#214–#216**); **32-merge week Nov 23–29**; **zero probe merges Nov 30–Dec 6** | — |
| — | Loop 8 | ~~Green weekly scan~~ — **45909464140** Nov 26 (`workflow_dispatch`); **`schedule` green** **49177639147** Dec 13/14 | — |
| — | Loop 16 | ~~Phase 1 facts-first + ISR~~ — **shipped Dec 4–5** (**#283–#305**); YMYL passes Dec 9–20 | — |
| — | Loop 16 | ~~Nightly snapshot cache red~~ — **green** nightly Dec 8–19 | — |
| — | Loop 17 | ~~Crawl + reports offer sprint~~ — **shipped Dec 12–13** (**#318**, **#319**); extended Dec 19 (**#385**, **#386**) | — |
| — | Loop 19 | ~~Summary pipeline bootstrap~~ — **shipped Dec 15–19** (**#344**, **#367–#372**, **#379**, **#382**); IL/WA backfill in progress | — |
| — | Loop 20 | ~~Hub/browse timeout fixes~~ — **shipped Dec 16–19** (**#358**, **#369**, **#370**, **#376**, **#377**, **#381**); cache/timeout layer **#384**/**#396**/**#407** Dec 21–27 | — |
| — | Loop 19 | ~~CA summarizer cited-text path~~ — **#390**/**#392** Dec 20–21; IL/MN backfill still operator-driven | — |
| — | Loop 17 | ~~CA repeat-citations + local reports~~ — **#398**/**#401**/**#403** Dec 24–25 | — |
| — | Loop 4 | ~~Promise audit Loops 1010 alert~~ — **#405** Dec 26; verify schedule green | — |

---

## How to update this file

The weekly automation (cron `0 13 * * 0`) should:

1. Pull merged PRs, closed issues, and `git log --since="7 days ago"` on `main`.
2. Check GitHub Actions runs for ingest, validation, hub-content, and deploy events.
3. Append new rows to the current week table (dedupe by description).
4. Roll the prior week table into "Prior weeks" on first run of a new week.
5. Refresh loop "Last run" notes and automation backlog if status changed.
6. Update the month-level progress table and "Last updated" date.
