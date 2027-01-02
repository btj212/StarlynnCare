# MEMORY.md — Decision log

Append-only log of durable architectural and data-shape decisions. Read at the start of any non-trivial session. Never contradict a logged decision without flagging it first.

Format per entry: **decision**, why it was made, what was rejected, source. Newest at the top.

---

## 2027-01-02: A rescinded Washington fine is left off the banner

**Decided:** A lift is a second sentence. A Stop Placement reads "Washington DSHS issued a Stop Placement order on {date}. That order was lifted effective {date} (letter dated {date})." or "That order was lifted on {date}." Conditions read "Those conditions were lifted effective {date} (letter dated {date})." or "Those conditions were lifted on {date}." Fine wording is decided per letter. "A civil fine" is used only when one letter remains and that letter is headed "IMPOSITION OF CIVIL FINE" and lists one fine. "Civil fines" is used when the letter is headed FINES, lists more than one fine, or more than one fine letter remains. When the letter does not say which, the banner says "sent a civil-fine notice" or "sent civil-fine notices". Repeated fine dates are listed once, oldest first. A civil-fine rescission drops only the fine whose letter date matches the enforcement notice named in that rescission. A revocation or Stop Placement rescission is still ignored. The banner prints no numeric fine count.

**Why:** Hampton 2227's June 3, 2026 letter rescinds the May 28, 2026 fine and does not rescind the October 27, 2026 fine. Three Rivers 2536's July 28, 2025 letter rescinds only the July 23, 2025 fine. Weatherly Inn 1577 is headed "IMPOSITION OF CIVIL FINE" and lists one fine. Aegis Living Kirkland 2596 is headed "IMPOSITION OF CIVIL FINES" and lists two fines. "Issued a Stop Placement order on 2026-08-21 and was lifted" reads as if DSHS was lifted.

**Rejected:** Dropping every fine when any rescission letter is on file. Treating a revocation rescission as a fine rescission. Printing a numeric fine count. Calling every single remaining letter "a civil fine". Joining the lift onto the order sentence.

**Source:** DSHS letters for licenses 2227, 2536, 1577, 2596, 756680, 758114, 2497, and 2481, read January 2, 2027.

## 2027-01-02: A Washington continuation keeps the original order date

**Decided:** The compliance banner dates a Stop Placement, condition, or revocation from the letter that imposed it. A later continuation, amendment, or re-certification does not replace that date. A later letter that newly imposes the action, and does not say the order is continued, does replace it. A lift banner uses the effective date when the letter states one, and still names the letter date. The banner does not print a count of civil fines.

**Why:** Bella Serene 756680 was dated from the October 27 continuation. The November 17 lift letter says the order was imposed on August 18 in a notice dated August 21. BEST COMFORT 758114 stays on the February 17 letter; the February 19 letter re-certified that order. Beacons of Hope 756400 stays on September 15, because that letter is a new revocation and Stop Placement, not a continuation of the May 29 order.

**Rejected:** Letting the latest imposing letter win. Counting fines from unique dollar amounts, which counted Bella as 3. Counting listed fines from WAC lines, which missed an assisted living fine printed on an RCW line.

**Source:** DSHS letters for licenses 756680, 756400, 755287, and 758114, read January 2, 2027. Tests: `python3 -m pytest -q scripts/test_compliance_flags.py`.

## 2027-01-01: Pennsylvania's unlisted homes are read by a new reader, and earlier owners' visits are left off

**Decided:** `scrapers/pa_lis_reader.py` reads the state's Licensing Inspection Summary for homes with no record here. Visits go to private tables first. `pa_unlisted_promote.py` copies the ready ones and lists the homes, and runs only when told to.

**Earlier owners:** the state lists a building's old reports under its new license. A visit whose report carries another license number belongs to whoever ran the home then, so it is left off. It is not shown under the current owner's name.

**Held homes:** license gone or under appeal, programs for mental health, brain injury or disability, homes where most residents are under 60, and homes with no citation in three years. Reasons are in `backup.pa_publish_20270101b`.

**Summaries:** written by one model, checked by a second, and rewritten or held when they disagree. Where the state's copy is too blacked out, the page says so.

**Undo:** delete the inspections with `raw_data->>'reader' = 'pa_lis_reader'` and restore `before` and `publishable_before` from that table.

**Also:** a license number that ends in 1, 2 or 3 is a provisional license. Pages do not show that yet. The weekly Pennsylvania job still uses the older reader.

**Source:** the state's reports and directory, January 1, 2027. Tests: `python3 -m pytest scripts/test_pa_lis_reader.py scripts/test_pa_unlisted_choose.py`.

---

## 2027-01-01: Texas is back on the public site, by the same rules as every other state

**Decided:** this replaces the Dec 4 entry "Texas stays in the database and off the public site" and the Texas hold in the Dec 3 and later listing entries. `HIDDEN_STATE_CODES` is empty and stays as the switch. Texas assisted living (TYPE A, B, C) is on the license list, in Python, in the SQL rule and in TypeScript. Every Texas row is an assisted living license, so "home care" in a name does not keep a home out. `--all-states` now includes Texas. Draft migration 0108 adds Texas to the peer list in `facility_snapshot`; apply it before the Texas snapshot refresh.

**Why:** Texas was hidden because we held almost no visits. HHSC sent its visit history for January 2020 to October 2026 and we hold 20,141 of those visits at 1,387 homes.

**How a Texas page reads:** HHSC's file gives the rule tag and a letter, not what the inspector wrote. The page says so. The rule is named in our own words (`scrapers/data/tx_rule_tags.csv`) and labeled that way, never in quotes. J to L is "Immediate threat", the state's words (26 TAC 553.751), not "Immediate Jeopardy". A citation with no letter gets no tag. Tags before July 2023 meant other rules, so they show as a code only. So do two later kinds: staff-record tags P-1918 to P-1957 from December 31, 2024, when HHSC renumbered them, and follow-ups to a visit before 2023, which keep the old numbers. A visit has no page of its own on HHSC's site, so there is no report link.

**Older rows:** 347 rows from two earlier loaders are moved to `backup` tables at go-live (`--retire-older-sources`). They were penalty orders that repeat a visit's violations, and visit headers with no result, which printed as "No findings".

**One change to the value rule:** a Texas visit the state's file marks "(none)" counts as a record, next to report text and a deficiency row. Texas visits carry no report text, so without it every home with no citation is held back and every Texas city reads "100% have a citation".

**Rejected:** keeping "HHSC has not published a citation count", which is now untrue. Listing only Alzheimer-certified homes. Holding homes the state visited and did not cite.

**Source:** HHSC visit history and intake files, its license directory of December 2026, 26 TAC 553.5, 553.253, 553.327 and 553.751. Tests: `scripts/test_texas_profile.ts`, `scripts/test_tx_hhsc_refresh.py`.

## 2027-01-01: Colorado's December workbook layout has its own loader

**Decided:** `scrapers/co_survey_file_ingest.py` reads the layout CDPHE has sent since December 2026. It only adds visits we do not hold, never changes a stored one, and prints every row it leaves out. A visit already stored from the May file under `home|event|complaint` is the same event and is not added again.

**Why:** the December files were loaded by a script that is not in the repository, and it left out 48 visits without saying so, 17 of them at 10 homes that were not published. Those 17 are loaded. The other 31, with 118 citations, belong to 25 published homes and are not loaded yet.

**Also:** Excel turns an id like 2301E9 or event 81E111 into a number. Those rows are reported, never matched by guess. 36 complaint visits at unpublished homes said only "Complaint"; they now carry the state's own visit type, because five of them were relicensure surveys as well.

**Undo:** `backup.co_complaint_labels_20270101` and `backup.co_unlisted_visits_20270101`. The 17 visits are the rows with `raw_data->>'draft_source' = 'CDPHE ALR Surveys and Citations 12.15.2026.xlsx'`.

**Source:** CDPHE workbook of December 15, 2026, 14,880 rows, compared with the database on January 1, 2027. Test: `python3 -m pytest scripts/test_co_survey_file.py`.

---

## 2026-12-31: Colorado's combined surveys count as routine inspections

**Decided:** on the inspections page, Colorado "Licensure and Licensure Complaint (Combined)" and "State Certification and State Certification Complaint (Combined)" are routine inspections. A complaint visit whose inspector comments describe only a complaint is not, whatever its type says.

**Why:** the routine test looked for "re-licensure", so it missed the first wording. In the last three years the inspector calls 68 of the 73 "Licensure and Licensure Complaint" surveys a relicensure survey, and 33 of the 34 certification ones a recertification survey. Colorado types first surveys "Initial". The other way round, a few "State Licensure Survey" visits read "A complaint investigation, prompted by #CO42758".

**Effect:** 68 of 344 published Colorado homes with records change. The "also routine" count changes at 67, and "Last routine inspection" at 21, where 17 had none before.

**Rejected:** reading only the comments, because some rows have none. Changing the visit labels, which print the state's own type.

**Source:** read-only SQL, January 1, 2027. Test: `npm run test:record-brief`.

## 2026-12-31: The complaint count on the inspections page says how many visits were also routine

**Decided:** "Complaints, 3 years" at the top of a home's inspections page adds the visits the state typed as both kinds, as in "7 complaint visits (4 also routine inspections)". It uses the same routine test as the "Last routine inspection" line. California and Minnesota file one report per complaint and keep "investigated".

**Why:** the visit labels, the profile summary and the tour questions have named both kinds since November 30. This line came later, with the brief on December 27, and counted every visit with a complaint flag without saying the rest. It touches about 1,200 published homes, nearly all in Arizona and Missouri.

**Rejected:** leaving those visits out of the complaint count, because each one did investigate a complaint.

**Source:** Yuma Senior Living, license AL10505C: seven visits, four typed "Complaint;Compliance (Annual)". Test: `npm run test:record-brief`.

## 2026-12-27: Vercel skips a build when no site file changed

**Decided:** `ignoreCommand` in `vercel.json` runs `scripts/vercel-ignore-build.sh`. It skips a production or preview build when every file changed since the last build is in `.claude/`, `.cursor/`, `.github/`, `docs/`, `logs/`, `scrapers/`, `scripts/`, or is a root `.md` file. Everything else builds, and so does any case the script cannot settle. The Vercel install runs `npm install --no-audit --no-fund`.

**Why:** notes, loader and nightly probe commits each ran a full build. Replayed on 356 deployments from December 2 to 27, the rule skips 129 (42 of 108 production, 87 of 248 previews), and none of the skipped ones changed a file outside those folders. `npm install` took 129 to 137 seconds in all eight builds read, with nothing to install. Without the audit and funding lookups it took under one second on the preview.

**What still builds on purpose:** `supabase/`, because a deploy starts an empty page cache and a migration can change what cached pages show. `data/`, because `src/lib/wa-review/loadQueue.ts` imports two files from it.

**Side effect:** four California research pages (`/research/california-*`) read a count of published homes at build time. It now refreshes only when a site change deploys. One of the four prints the date of its count, the other three say "now".

**Rejected:** comparing with `HEAD^`, the example in Vercel's docs. It would have skipped site changes pushed under a notes commit. Building production only, because previews are used for review.

**To force a build:** redeploy from Vercel and untick "Use project's Ignore Build Step".

**Source:** Vercel deployment list, December 2 to 27, 2026, and the preview build logs of this change. Tests: `npm run test:ignore-build`.

## 2026-12-27: The Utah loader stores which visits began with a complaint

**Decided:** `ut_ccl_inspections_scraper.py` writes `is_complaint` with each visit, and marks a complaint visit it already holds when the flag is missing. It never removes the mark.

**Why:** the loader worked the flag out and left it off the insert. The 98 complaint visits marked today came from a backfill on May 18, 2026. All 24 loaded since then, at 22 homes, read as ordinary visits, so complaint counts missed them.

**Rejected:** treating `inspection_type = 'complaint'` as the flag in the page. Every other count on the site reads `is_complaint`.

**Source:** reading live pages after pull request 409. No database write. The next Sunday run marks the 24 rows.

## 2026-12-26: Inspection pages open with what to check first, and lead to the contract and record review

**Decided:** `/inspections` opens with a brief (`src/lib/facility/recordBrief.ts`): how recent the record is, up to three findings with a question for each, what the record leaves out, and the contract review offer. Findings are chosen by a fixed rule, one per topic: the most serious level the inspectors gave, then the same rule number cited on more than one visit, then the newest. No score, grade or comparison. Robots and the records offer are unchanged, and the brief shows in both arms of the records label test.

**Why this page and this offer:** inspection pages earned 463 of 781 search clicks in the 28 days to December 12. Families already ask for the review: five requests since October 19, and both contracts that arrived got a written answer that used the state record. Facility Watch has no paying customer.

**Corrections found while checking the data:**
- California inspectors sometimes stop before an annual inspection is done. 563 of 13,254 inspections in three years say so, and 400 of those printed "No findings". The visit heading and the brief now say the inspection was not finished (`unfinishedInspection.ts`). The patterns miss some wordings on purpose, so a finished inspection is not called unfinished.
- Pennsylvania's 21,755 state findings are our PDF reader's summaries, stored in `inspector_narrative`. Pages and records emails called them "Verbatim citation text". They are now labeled as summaries. The same goes for Minnesota's `MN-SUBST` rows.
- Washington's "Type A/B/C" was chosen by our PDF reader. DSHS ranks violations as minimal, moderate, serious or imminent danger (ALF Enforcement Action Options). Visit cards, the brief and the records email no longer print it (2,629 findings at 617 homes in three years). Serious-citation counts, hub pages and the Washington data guide still use it: **open, needs Blake**. This changes the entry "2026-11-28 — A Washington inspection is not a complaint, and a California citation is a row", which treats Type A as Washington's own term.
- "FF0689" and "RR9-10-806" now print once-prefixed, and our own row ids no longer print as rule numbers.

- The intro, title and meta description promised "the full citation file, every visit, in the inspector's own words". That was untrue at about 3,100 published homes: all or part of the text was the rule cited, our summary, or a link to a PDF. `src/lib/facility/recordText.ts` now reads the home's own rows and says which. A wording per state was rejected, because Colorado and Missouri hold both kinds and nursing homes differ from the state's file. The title keeps "Full" only where every finding is the inspector's text. Home name, city, state and "inspection reports" stay in every title, because reports pages earn a 7.7% click rate on home-name searches.
- 764 Washington rows at 567 homes are only a link to a state PDF. The visit heading and the records email counted each as a finding. They now say the report is held as a PDF. Profile and hub totals still count those rows: **open, needs Blake**.

**After an independent review:** complaint counts include California reports marked by outcome only, use Minnesota's and Colorado's stored outcomes, and leave out Colorado revisits. "Last routine inspection" in California skips case management visits stored as `inspection`; the visit cards still call those "Annual Compliance Visit". "Abuse" and "restraint" headings come only from the first 200 characters of the finding. A review request keeps one commitment per home.

**After reading the live pages, December 27:**
- Colorado files one visit as a row for each rule set, and files the license and the state certification as separate events with their own complaint numbers. The brief counted rows, so 171 homes showed more complaints than visits (1,342 rows on 915 days in three years). It now counts days, and one tag on two rows of a day is not a repeat.
- One Arizona visit covered three complaint numbers and read "1 investigated". Outside California and Minnesota a row is a visit, so the brief says "complaint visits". Those two states file a report for each complaint and keep "investigated".
- The profile's "Last inspection" line still said "no findings" for an unfinished California inspection. It now says "inspection not finished".

**Known gaps:** topic headings are keyword matches, checked on about 130 live findings plus 190 on abuse and restraint. Minnesota visit dates are wrong upstream and are being corrected separately.

**Price:** `CONTRACT_REVIEW_PRICE_USD` in `src/lib/facility/contractReview.ts` is null, so the review stays free. A number shows that price everywhere the review is offered. Nothing charges a card.

**Turnaround:** the offer says 2 business days from the agreement arriving. Of two agreements received, one was answered in time (December 21 to 23) and one a day late (October 19 to 22). Blake answers them alone.

**Rejected:** restarting the paid watch, a paid comparison product (one request ever), and any new letter or star.

**Source:** Blake, December 26 2026: "identify and implement the most valuable next improvement." No database write.

## 2026-12-25: State pages date the record by newest visit and last load, and say which homes are listed

**Decided:** A state hub prints two dates per source: the newest visit on file and the day records were last added (`src/lib/data/stateRecordDates.ts`). CMS nursing home surveys get their own line, because they load on their own schedule (Pennsylvania's newest is March 19, 2026; its state records run to December 8). `facilities.updated_at` stays out of any sentence about the record. It is the footer's "Listings updated" date and the page's `dateModified`. A visit dated after the day its row was loaded is skipped. Washington dates print as a month.

**Counts:** Pennsylvania's 946 is 357 personal care and assisted living homes and 589 nursing homes, so the description gives both. Arizona's 1,923 includes 48 homes without a Directed Care license, and Washington's 1,516 includes 191 nursing homes and 196 assisted living facilities with no dementia record, so neither is described as a dementia care count.

**Coverage lines:** "Step 02" and the FAQs on every hub now say which homes are listed and what earns the memory care label. They still said "only" memory care homes, which predates the decision to list every licensed home. Pennsylvania and Illinois say plainly that some licensed homes are not listed.

**Report pages:** the page intro and its meta description share one source of wording. It was chosen per state here (`inspectionTextPhrase()`); the entry above replaced that with `recordText.ts`, which reads the home's own rows.

**Rejected:** a typed date per state (Colorado's "May 18" went stale). Using `updated_at` with a new label on the stat block.

**Known gaps:** published studies with a date and a frozen sample keep their own counts. The Arizona and Washington hub titles still say Directed Care and Dementia Care.

**Source:** Blake, December 25 2026: "Fix the state pages." Counts read from the database that day. No database write.

---

## 2026-12-25: The California repeat citations count is 656, after removing findings the state issued twice

**Decided:** A finding the state issues again in a corrected or replacement report counts once. Four homes were in the December 24 count of 660 only because of a reissue, so the report now says 656 of 5,245 homes (12.5%), 201 of 649 homes with 50 or more beds, and 455 of 4,596 smaller homes. Rule 87303(a) goes from 156 homes to 155. "About 1 in 8" and "about 3 in 10" still hold. The excluded citations are listed in the query in `docs/analyses/repeat_citations_dec_2026.md`.

**Kept in:** a follow-up visit that cites the same problem because it is still open. That is a second citation.

**Rejected:** dropping every pair with similar finding text. Inspectors reuse template wording, so that removes homes cited for separate events.

**When rerunning:** search the second report of each new pair for reissue wording ("amended", "rescind", "reissue", "not generated correctly") before publishing a count.

**Source:** Full check of the qualifying pairs on December 25, 2026. No database write.

---

## 2026-12-24: The California repeat citations report was rerun on every published home

**Decided:** `/reports/california-rcfe-repeat-citations-2026` is no longer the frozen May 2026 study of 484 homes. It was rerun on December 23, 2026 on 5,245 published California homes, visits from January 1, 2022. The measure is now two citations within 12 months under the same rule number, which follows Health and Safety Code 1569.49. The result is 660 homes (12.6%), and 202 of 649 homes with 50 or more beds. The numbers are constants in `src/lib/content/reports/california-rcfe-repeat-citations-2026.ts`; the query is in `docs/analyses/repeat_citations_dec_2026.md`. This updates the 2026-11 entry that kept this report frozen. The other May 2026 papers stay frozen.

**Wording:** say "cited twice under the same rule". Do not say a home "repeated the violation" or "broke the rule again". The second citation can cover an earlier event or one open problem. Do not call the figure statewide: published California homes sit in 22 of 58 counties by address, with no homes in San Jose or Concord.

**Removed:** the top 20 table (it led with Opal Care, which closed on June 23, 2026, and its label for 87468.2(a)(4) was wrong), the 2021 to 2025 rate chart, and the operator scorecard with its two checks in `scripts/validate/content_checks.py`, and the scorecard drift check in `scripts/validate/post_ingest_check.py`, which would have failed every California run and held back subscriber alerts. Homes named on the page had every counted citation opened on the state site.

**Known gap:** `deficiencies` has no field for a dismissed or appealed citation, and `license_status` does not carry the state's "Revocation Action Pending" flag. Check the state site before naming a home.

**Source:** Blake's request for an updated report page, December 24 2026. No database write.

---

## 2026-12-21: State-hub browse CTAs jump to #browse; statewide search reads stay cached

**Decided:** On a state hub, browse CTAs target the in-page `#browse` city/county directory. They do not reload `/{state}`. SiteNav on city hubs, profiles, and guides still points at `/{state}`. Statewide name-search (`/{state}/facilities?q=`) keeps the unfiltered 308 and the filtered `noindex,follow` behavior, and `loadStateFacilitiesBrowse` stores a good statewide list in the Next data cache for 6 hours. Repeated `?q=` values are normalized to the first non-empty string.

**Why:** Review of PR 394 found same-page no-op CTAs after `/facilities` links were folded into the hub, a 500 on repeated `q` keys, and an uncached full-state read on every search after the page became dynamic.

**Rejected:** Restoring an indexable statewide A-to-Z `/facilities` page. Caching failed or incomplete browse reads.

**Source:** PR 394 review, December 21 2026. Template, cache, and test changes only. No database write.

---

## 2026-12-21: City titles name licensing inspections; unfiltered /facilities leave the index

**Decided:** City-hub titles lead with licensing inspection records and the listed-home count, for example `Gilbert, AZ: Licensing Inspection Records (79 Homes)`. Unfiltered `/{state}/facilities` 308s to `/{state}`, matching the existing city-browse redirect. Name-search `?q=` views stay renderable, `noindex,follow`, canonical to the hub. `/facilities` list URLs are omitted from sitemaps. Internal browse CTAs point at the state or city hub. This updates the 2026-11 note that statewide `/{state}/facilities` stayed unchanged, and the AGENTS.md rule that the nav CTA must target `/{state}/facilities`.

**Why:** Search Console for 2026-11-22 to 2026-12-19 still showed duplicate `/facilities` URLs splitting hub queries, and inspection wording that collided with residential home-inspector searches. Index discipline: do not add indexable URLs.

**Rejected:** Leaving the statewide list indexable. Putting a full statewide A-to-Z grid on the editorial state hub in this change. Writing publishable flags or recomputing the publish gate.

**Source:** Dec 21 2026 weekly GSC audit. Template, sitemap, and redirect changes only. No database write.

---

## 2026-12-20: Loaders blank a stale summary when citation text first arrives

**Decided:** When a loader writes new non-empty `deficiencies.inspector_narrative` onto an existing inspection, `scrapers/_summary_invalidation.py` sets `narrative_summary` and `narrative_summary_version` to NULL only if the stored summary is a pre-citation placeholder (for example "No citation text was included") or the visit is moving from zero cited narratives to at least one. An identical re-upsert leaves the summary alone. Dry-run logs the count and writes nothing. `publishable` is not touched.

**Why:** On Dec 19, 2026 a Colorado workbook load attached citation text to 66 visits whose summaries still said the citation text was missing. `summarize_inspections.py` only rewrites NULL summaries, so those pages stayed wrong.

**Rejected:** Clearing every summary whenever deficiencies are rewritten. That would spend another model pass on weekly no-op reloads. A database trigger. Changing `publishable`.

**Source:** Colorado stale-summary invalidation, December 20 2026. Code and unit tests only; no database write.

---

## 2026-12-20: Stale-summary clear is compare-and-swap and undoes pending drafts

**Decided:** `scrapers/_summary_invalidation.py` treats added citation text as a rise in normalized narrative counts, not a new distinct string. The clear updates a row only when `narrative_summary` is still the snapshotted value. A successful clear also sets `undone_at` on unpromoted `inspection_summary_drafts` for that inspection so `--skip-drafted` can draft a replacement. Dry-run still writes nothing.

**Why:** A second cited row can repeat earlier wording. A concurrent summarizer can replace the stale sentence before the loader clears it. The manual summary workflow skips any current-template pending draft, which would otherwise leave a cleared summary NULL.

**Rejected:** Clearing whenever `narrative_summary` is merely non-NULL. Changing `--skip-drafted` in `summarize_inspections.py` as the only fix, because a loader can clear a summary outside that script.

**Source:** Review of the Colorado stale-summary invalidation change, December 20 2026. Code and unit tests only; no database write.

---

## 2026-12-20: California cited summaries describe LIC 809-D findings, not the walk-through

**Decided:** For a cited California inspection, `summarize_inspections.py` sends the model a `CITED DEFICIENCIES` block built from `deficiencies.inspector_narrative` (Plan-of-Correction tail stripped, finding text never truncated). The LIC 809 walk-through follows as labelled background only. The QA gate holds `CA_REASSURANCE`, `NOT_ANCHORED_TO_CITATION`, and `NO_USABLE_CITATION_TEXT` on cited CA visits, and `UNGROUNDED_CAUSAL_CLAIM` when a draft states a cause-and-effect link the POC-stripped citation text does not. Walk-through boilerplate and bare words such as "results" or "lead paint" do not ground that link. Cited CA rows with no usable citation text are held before any model call. `_defs_by_inspection` orders by `COALESCE(code, ftag) NULLS LAST, cited_date NULLS LAST, id`, and `input_sha256` hashes a canonically sorted projection of the original deficiency content fields (`code`, `description`, `inspector_narrative`) so an unchanged pending draft can still promote. `--skip-drafted` skips only a draft from the current prompt/template pair. Template version is `tmpl-4`. Colorado and other states keep their existing prompt paths.

**Why:** A 93-row CA QC audit found drafts describing walk-through advisories (LIC 9102) instead of the citation text, which lives on the deficiency row in 99.2% of cited CA deficiency rows. Tour reassurance such as "otherwise clean and in good repair" also survived while other citations stood. Unordered `ORDER BY COALESCE(code, ftag)` flipped `input_sha256` when duplicate or NULL codes came back in a different order.

**Rejected:** Sending only `raw_data->>'narrative'`. Truncating citation text. Treating the walk-through as the finding. Leaving deficiency order without a unique tie-breaker.

**Source:** CA cited-inspection summarization fix, December 20 2026. Code and unit tests only; no database write and no model call.

---

## 2026-12-19: saint-* city hubs fold into explicit st-* canonicals

**Decided:** Six city pairs resolve to one `st-*` hub: Minnesota `saint-anthony`→`st-anthony` and `saint-paul`→`st-paul`; Missouri `saint-charles`→`st-charles` and `saint-louis`→`st-louis`; Pennsylvania `saint-marys`→`st-marys` and `upper-saint-clair`→`upper-st-clair`. `src/lib/redirects/saintCityAliases.ts` is the map. Alias URLs 308 to the canonical hub. Hub and profile queries use `citySlugGroup` so `saint-*` rows still match before the companion `facilities.city_slug` cleanup. Sitemaps and state-hub city lists emit only the canonical slug.

**Why:** Split slugs produced duplicate city hubs and 404 risk on the unused form. Census/physical-city ingest can still write `saint-*` until the 15-row cleanup lands.

**Rejected:** A blanket `saint-`→`st-` rewrite. Single-form cities (`oregon/saint-helens`, `utah/saint-george`, `missouri/saint-james`) stay unchanged.

**Source:** City-alias consolidation, December 19 2026. Code-only; no database write.

---

## 2026-12-19: Zero-inspection homes stay in the sitemap

**Decided:** Keep published homes with zero inspection rows on file (274 homes as of the Dec 19 audit: 268 in Washington, 6 in Arizona) in the sitemap and indexable. Do not filter them out in `withoutZeroInspectionHomes` (`src/lib/sitemap/buildSitemapEntries.ts`).

**Why:** City lists already link these Washington and Arizona pages. Leaving them out of the sitemap hid live, indexable homes.

**Supersedes:** The Dec 3, 2026 notes that kept zero-inspection homes out of the sitemap: "An empty inspection file is not a peer" and "A live home with no inspection row stays listed." Formally records commit `06ab0ac` (Dec 4, 2026), which put them back into the sitemap so city-linked WA and AZ homes were not hidden.

**Rejected:** Filtering published homes with zero inspection rows out of the sitemap.

**Evidence & Source:** Dec 19, 2026 read-only GSC/thin-page audit showed Washington zero-inspection homes already earn search traffic (163 of 268 pages had impressions and 13 clicks in 28 days). Explicitly approved by Blake on Dec 19, 2026.

---

## 2026-12-18: Frequency uses every visit; peer bands split <= 6 and NULL beds

**Decided:** Draft migration `0106_facility_snapshot_frequency_and_6bed_peers.sql` changes `facility_snapshot` so Frequency divides 36-month citations by every visit in that window, including complaint investigations. Peer bands are Option A: `unknown` (beds NULL), `xs` (<= 6), `small` (7-24), `medium` (25-60), `large` (61-100), `xl` (101+). `beds IS NULL` is never grouped with <= 6. Corrected citations in the 36-month window still count. `src/lib/facility/peerCohort.ts` `sizeBand` mirrors the SQL. Listing chips stay `facilities.capacity_tier` (<= 6 / 7-49 / 50+). Blake applies 0106 and refreshes `facility_snapshot_store`; this change does not apply the migration.

**Why:** 0091 counted complaint citations in the Frequency numerator while excluding complaint visits from the denominator. The old `<= 24` band mixed 6-bed homes with larger homes and put unreported bed counts in that same group. Illinois published homes have `beds IS NULL` and must stay in their own band.

**Rejected:** Collapsing NULL beds into `<= 6`. Discounting corrected citations. Changing `facilities.capacity_tier` or `pa_bed_tier_severity()`.

**Source:** Methodology fix draft, December 18 2026. Not applied.

## 2026-12-16: Citation text is labeled by where it came from

**Decided:** `citationTextKind()` (`src/lib/facility/citationTextKind.ts`) labels every citation block on the profile and in the records email. Inspector text is "Verbatim citation text". A CMS F-tag row or a rule-only state is "Regulation cited". Washington text read from the DSHS PDF by the model is "Summary of the citation, from the state report", shown without quotes, with a note that StarlynnCare wrote it. The email preface says plain-language summaries are StarlynnCare's. Meta descriptions promise "in the inspector's words" only for CA, AZ, MN, OR, PA and UT.

**Why:** Law firms buy the records email. Calling model-written text verbatim was false, and Washington had 5,260 such rows at 778 homes.

**Rejected:** Re-reading the Washington PDFs to store exact wording. Too costly for now; the label is honest today.

**Source:** PR #373.

## 2026-12-16: California keeps the keyed report row when a legacy twin exists

**Decided:** A legacy CA inspection (positional `inx=N`, no `raw_data.report_key`) that has a keyed twin (same home, date and text) is deleted. Its summary moves to the keyed twin only when that twin had none and the summary passes the year and clean checks. 2,757 legacy rows were deleted; 15 were kept because the legacy row had more citation rows than its twin. Backups: `backup.ca_dup_inspections_20261216`, `backup.ca_dup_deficiencies_20261216`, `backup.ca_dup_pairs_20261216`, `backup.ca_dup_delete_20261216`, `backup.ca_dup_twin_summaries_20261216`.

**Why:** The duplicates inflated counts. Meadowbrook at Agoura Hills showed 65 visits and 48 citations since 2021; the true figures are 52 and 40.

**Left for Blake:** 33 keyed-keyed pairs (the state published two reports with the same text) and about 130 legacy-legacy pairs whose types differ.

## 2026-12-16: Summaries that contradict the file are blanked, then rewritten

**Decided:** 3,003 summaries were set to null (backup `backup.blank_summaries_20261216`, full candidate list `backup.bad_summaries_v2_20261216`): 328 California summaries naming a year that is in neither the visit's raw data nor its citation text (e.g. "October 31, 2026" on a 2024 visit), and 2,675 MN, OR and WA summaries saying "No citation text was included" or "no deficiencies" on visits whose citation rows do have text. Countable rows exclude C0010, M9999, `^[A-Z]0000$` and Oregon rows with no code.

**Rejected:** Year checks on Washington and Arizona. Their summaries come from PDF or settlement text that is not stored, so a missing year proves nothing.

---

## 2026-12-16: Summary backlog runs draft, gate, sample, promote

**Decided:** Bulk summaries go through `.github/workflows/summaries-manual.yml`. Code-written summaries (`plain_visit_summaries.py`) are simulated against live rows before `plain-apply`. Model drafts (`--cited-since`, `--skip-drafted`) land in `inspection_summary_drafts`, a person or agent reads a random sample against the narrative, then `promote` re-runs the gate and writes only null summaries. The visit-type gate (MODEL_TYPE) stays strict on purpose: the template states the type. After a bulk write, `revalidate-from-table.yml` rebuilds the touched homes' pages, which otherwise cache for seven days.

**Why:** On 2026-12-16 this wrote 3,512 code-written summaries (8 states), 4,709 California model summaries (about $12 on Haiku 4.5) and 1,229 Washington rule-only summaries. California summary coverage of cited visits (last 36 months) went from 26% to 74%; every other state is 98 to 100%.

**Rejected:** Loosening the visit-type gate to pass ~300 held drafts. Re-drafting held visits (that is what `--skip-drafted` prevents).

**Source:** `scrapers/summarize_inspections.py`, `scrapers/plain_visit_summaries.py`, `scripts/revalidate_from_table.py`.

## 2026-12-16: Illinois code-written summaries name the cited rule, most serious first

**Decided:** An Illinois citation row's line is its raw piece when that piece names only its own section, otherwise the clean `code` plus the tier. Citations sort Type 1, 2, 3, then fine, before the four-item cut. A visit whose count the recount could not read says the line is unclear, never "No citation was recorded".

**Why:** `finding_text` dropped recount fragments ("5000 V"), so 700 cited visits would have read "No citation was recorded". Storage order left a Type 1 off the list at Peoria Bickford Cottage.

**Source:** `scrapers/plain_visit_summaries.py` (`illinois_line`, `_citation_rank`), `scripts/test_plain_il_lines.py`.

## 2026-12-16: Arizona visit count is the number of citation rows

**Decided:** Where an Arizona visit has citation rows, `total_deficiency_count` equals the countable rows (2,447 visits set; backup `backup.az_counts_20261216`). A visit with a count and no rows keeps its count.

**Why:** The ingest's first pass guessed a count from the narrative (usually 1); the deficiency pass sets it to `len(defs)`, but rows loaded later left the guess in place.

**Not done:** Pennsylvania counts run about double their rule rows (11 vs 6); not changed without checking the DHS page. Oregon has ~200 mismatches; display is withheld.

## 2026-12-16: Hub and browse counts come from SQL functions

**Decided:** `region_hub_stats` (migration 0099) groups the per-home trend from `region_insp` directly; `state_browse_counts` (migration 0100) returns per-home inspection, citation and serious counts for `/{state}/facilities`.

**Why:** A 60-city county hub took 22 s and timed out; California's browse page made ~450 sequential requests and hit the 60 s limit. Outputs were checked equal before and after.

## 2026-12-16: Oregon citation claims stay off

**Decided:** `OR_CITATION_CLAIMS_ENABLED` stays false. 2,863 null-code rows remain, ~22 visits have countable rows with a zero count, and 187 cited visits with a complaint id have no text (121 nursing-home ids the portal rejects). Blake decides the flip.


## 2026-12-15: Statewide hub rate comes from a materialized view

**Decided:** `region_hub_stats` reads the statewide citations-per-home figure from `public.state_hub_citation_rates` (migration 0098) instead of recounting the state on every city hub request. `recompute_publishable.py` refreshes the view (`REFRESH ... CONCURRENTLY`) after each state's commit, and a failed refresh fails the run. Los Angeles went from 300 ms to 86 ms; every state's rate matched the old query exactly. Applied to production 2026-12-15.

## 2026-12-15: Cost guides print published medians only

**Decided:** A cost figure on a guide page is a published number with its source and date (for example CareScout's 2025 Pennsylvania median of $76,218 a year for assisted living), never a range we built. `/pennsylvania/personal-care-home-cost` was rewritten around the CareScout 2025 Pennsylvania release and the PA DHS September 2026 personal care home report. Its old regional ranges, the "$300 to $800" dementia premium, LIFE paying room and board, and CMS terms (Immediate Jeopardy) used for personal care homes were removed. The title now matches what people search ("assisted living cost in Pennsylvania"); Search Console showed 785 impressions at position 9.8 and a 0.4% click-through rate in the 28 days to December 13.

**California (same day):** `/california/cost-guide` and `/california/cost-by-city` now read `src/lib/costs/carescout2025.ts`, which holds CareScout's 2025 California statewide and 25 metro-area medians copied from its data tables and cost-of-care tool (retrieved 2026-12-15). The old metro bands, the "$7,800 working median", level-of-care and community fee ranges, and the add-on price table were removed. There is no published California memory care median, and the pages say so. `/research/california-cost-vs-quality` is a dated May 2026 analysis on Genworth 2024 county medians and was left as published.

**Source:** Blake, December 15 2026: "real inspection records and summaries throughout."

## 2026-12-15: One rule for memory care

**Decided:** A home is memory care only when a regulator's record designates it for dementia care, or a person logged a review (`mc_review_status = 'reviewed_publish'`). Regulator records: OR endorsement, MN ALDC license, MO special care unit disclosure or ALF**, IL Alzheimer's Special Care Program flag, TX Alzheimer certification, PA secure dementia or special care designation, AZ Directed Care, UT secure beds, WA memory care certification, dementia contract or operator page, a filed memory care disclosure, and a California CDSS citation under the dementia-care rules (87705/87706). A name, a chain list, a directory listing and `il_mc_name_match` are never evidence. California client type 983 (RCFE / Dementia) means the home accepts residents with dementia: the profile says so, it is a `care-level` basis, and it is never counted as memory care. `serves_memory_care` holds the rule, and every count, title, list page, card chip and profile reads it; a card gets a memory care chip only when the home carries the label (`memoryCareCardChip`). Publishing does not depend on the label.

**Applied:** 366 rows backed up to `backup.mc_rule_20261215` (CA 274, CO 85, IL 3, WA 4); 357 lost the label and 9 California rows with a dementia-rule citation were restored. Published labeled homes: CA 705 to 482, CO 71 to 0, IL 300 to 297, WA 1,132 to 1,129; other states unchanged. Colorado care categories were reset to general to match. California `care_category` now follows the label both ways (227 name-only rows to `rcfe_general`, 282 labeled rows to `rcfe_memory_care`, CCRC untouched; backup `backup.ca_care_category_20261215`), because the profile header and peer groups read it. `ccld_rcfe_ingest.py` no longer sets the memory care category from a name, and the recompute's California step keeps the two in step. Texas was not touched (Texas hold); 32 unpublished Texas rows will flip at its next recompute. Colorado leaves the memory care list states (CDPHE publishes no roster); Illinois joins them. The Camarillo hub said 3 in its title and 17 in its lede; both now count the same homes.

**Rejected:** Counting California 983 as memory care (2,574 homes; it is acceptance, not a designation). Keeping name, chain and directory signals. Dropping logged human reviews.

**Source:** Blake, December 15 2026: "make a call on how to count memory care and be consistent."

---

## 2026-12-15 — Oregon joins the memory care list pages

**Decided:** OR is added to `MEMORY_CARE_LIST_STATES` after its endorsement label was corrected and put on the weekly sync. Oregon list pages print no citation sentence while `orHomeWithholdsCitationClaims` holds, the same as a failed citation read; the cards already withhold Oregon citations.

**Source:** Blake, December 15 2026.

---

## 2026-12-15 — Oregon's endorsement label follows the state roster every week

**Decided:** `mce_endorsed` for Oregon comes from the state's Memory Care roster (`or_csv_export.py --providers`), refreshed weekly by `scrapers/or_mce_sync.py` before `recompute_publishable.py --state OR`. The sync only adds a label and clears `unendorsed_mc_violation` for a home on the roster. A labeled home missing from the roster is printed for review, not changed. A file that is short (under 150 IDs), not all Memory Care = Yes, or under 90 percent matched writes nothing. On December 15 2026 the 122 stale rows were corrected by hand from that day's roster after a backup to `backup.or_mce_20261215` (columns before the change), and `serves_memory_care` was set for the same 122 with the recompute's own expression. Publishability was not recomputed then; 12 open endorsed homes stay unpublished.

**Rejected:** Taking a label from the home's name. Removing `mce_endorsed` from `PRESERVE_ON_UPDATE` in the providers ingest (that ingest is not in the weekly run). Unlabeling homes that drop off one export.

**Source:** Blake, December 15 2026 ("let's do it" on the Oregon correction).

---

## 2026-12-15 — Memory care has its own list pages; state hubs say licensed care homes

**Decided:** `/{state}/memory-care` and `/{state}/{place}/memory-care` list only homes in the hub's memory care group whose record has `serves_memory_care` true (`isMemoryCareListHome`). Launch states are CA, MN, MO, CO and UT (`MEMORY_CARE_LIST_STATES`). A page exists only with at least 3 such homes (`MEMORY_CARE_LIST_MIN_HOMES`); below that, or in any other state, the route 404s. A failed read throws; it never renders a short list. The title, H1, lede and list share one count. The state hub title, H1 and `/california` title now say care homes, and keep memory care only when every published home in the state is labeled (`stateHubIsAllMemoryCare`, Illinois and Texas today). The state hub and each qualifying city or county hub link to the list. The hub sitemap adds the list URLs by the same rule. The city hub's card builder moved unchanged to `src/lib/city-hub/hubListFacility.ts`, and the state browse loader to `src/lib/facility/loadStateFacilitiesBrowse.ts`, so both list pages build cards and counts the way their hubs do.

**Why:** The site lists every licensed home, but memory care searches had no page that was only memory care, and the state hubs called mixed lists "memory care" (Minnesota: 1,402 homes, 579 labeled). Memory care queries drew about 10,000 impressions and 0 clicks in the 28 days before this change.

**Rejected:** Oregon at launch (107 RCF homes named memory care, 106 without `mce_endorsed`; label fix first). Illinois (the hub already is the list). AZ, WA, PA, TX (their hubs keep the memory care clause off). Noindexing a thin place page instead of a 404. A per-state "what the label means" paragraph (label sources vary within a state, including manual-review rows in California, so the page points to each profile's own basis instead).

**Source:** Blake, December 15 2026, positioning audit and agent brief Package 2. Checked locally against production data: 240 sitemap URLs, all 200; 215 listed homes across three pages, all labeled and published.

---

## 2026-12-15 — California findings text is read when a report has no NARRATIVE table

**Decided:** The complaint narrative still comes from tables whose first cell is "NARRATIVE", unchanged, including pages that also print an "INVESTIGATION FINDINGS:" heading. When a report has no NARRATIVE table, the narrative is the paragraph cells under that heading, in reading order, without the line-number cells and without the outcome banner. A page with both layouts keeps the NARRATIVE text once, so the opening is not written twice. There is no character cap.

**Rejected:** Prepending the findings paragraphs onto pages that already have a NARRATIVE table. That would change the narrative on the saved reports that print both sections. Reading the allegation block as the narrative. Capping the text.

**Source:** Pavilion at El Dorado Hills complaint pages for controls 59-AS-20260819115901 and 59-AS-20260818094110, fetched December 15 2026. The list positions were still inx 11, inx 6, and inx 10.

---

## 2026-12-15 — A citation number is mailed only when the counts confirm it

**Decided:** This narrows the fallback in the entry below. If the saved before count or the saved after count is missing, the whole citation clause is left off, including a saved "+3 citations". The sentence's number is mailed only when those counts confirm a positive change, and the mailed number is the one the counts show. A code that is not a real two-letter US state, such as XX, is unknown and the clause is left off. Oregon and Texas still never include one. The visit email still goes out.

**Rejected:** Keeping a positive citation number from the saved sentence when the counts were not stored. Treating an unrecognized state code as a state that may name a citation count.

**Source:** Re-review of draft pull request 347 at `d6c3370`, December 15 2026.

---

## 2026-12-15 — Positioning is the inspection record, and memory care stays a labeled list

**Decided:** StarlynnCare publishes state inspection records for licensed elder-care homes. Memory care is labeled where the state file supports it. Homepage H1, default metadata, and state hub headlines change together. Memory care keeps dedicated list pages. The how-to-check page descriptions now say "the licensed homes we publish", because `lookupFacilities` searches every published home and does not filter to memory care. That updates the coverage claim in the 2026-11 how-to-check entry. The search box sentence in `FacilityLookupBox.tsx` still says it searches the memory care homes StarlynnCare publishes. That sentence was not changed here.

**Supersedes:** The open question in the 2026-12-04 Round 2 entry ("Headlines still say memory care until Blake picks") that left the homepage H1 and the seven state hub titles unchanged.

**Rejected:** Calling the site as a whole a memory care site. Leaving the homepage H1 and the default metadata on the memory-care wording while the site lists every licensed home.

**Source:** Blake, 2026-12-15, after the positioning audit.

---

## 2026-12-15 — A positive citation change prints for every state except Oregon and Texas

**Decided:** This corrects the sentence in the entry below that said a positive change prints "+N citations" only for California. A positive change prints "+N citations" for every state except Oregon and Texas. Notes saved at scan time are rewritten when they are mailed. The citation clause is rebuilt from the saved before and after counts, and the state comes from the scan run or the facility. The saved sentence is not the source of the state. If those counts are missing, zero-citation phrases are removed from the saved sentence, and the whole citation clause is removed for Oregon, Texas, and an unknown state. An unknown state is treated like Oregon and Texas. The visit email still goes out.

**Rejected:** Mailing the summary text that was stored when the scan ran. Reading the state out of that sentence. Keeping a positive citation count when the state cannot be determined.

**Source:** Re-review of draft pull request 347 at `c196b91`, December 15 2026.

---

## 2026-12-15 — Family notes never print a zero-citation phrase, and expiry is California-only

**Decided:** This narrows the entry below from the same day. A family note never prints "+0 citations", "0 citations", "no citations", or "no new citations", even when the stored count is truly 0. A count that was not measured stays null. `SUM(total_deficiency_count)` is not wrapped in `COALESCE`, so an all-null sum stays unknown and the citation clause is left off. A positive California change still prints "+N citations". Oregon and Texas notes never include a citation-count clause. Oregon rows with no code are left out of the alert count, the same rows the site hides. The visit email still goes out. That keeps the October 2026 decision that the email itself is not dropped. Expiry of an unsent note older than 7 days runs only for California, and only when that run is actually sending. A dry run and a Sunday preview write nothing. An old Oregon or other non-California scan is not expired. Would-send lines and the manifest redact the subscriber address. The failure line on stderr names the reason, such as "Loops 401 Unauthorized", and does not print a key. The deferred facility-watch path uses the same `CA_ALERTS_SEND` switch, default 0, and leaves the event pending when the switch is off.

**Rejected:** Printing "+0 citations" when the rows were loaded and the stored count was 0. Coercing an unknown sum to 0. Counting Oregon rows that have no code. Expiring a scan during `--dry-run` or a preview, or expiring a non-California scan on a hand re-send. Logging the full subscriber email. Sending the deferred facility-watch note while California mail is paused.

**Source:** Review of draft pull request 347, December 15 2026. The earlier same-day entry allowed "+0 citations" when the stored count was 0. That wording is superseded here. The email still sends.

---

## 2026-12-15 — Family alerts count real record changes, and California mail stays off

**Decided:** An area alert counts only homes with a new inspection or new citation rows. A publish or unpublish flip is not an update, and the number in the note is the number of homes listed. The note prints "+0 citations" only when the citation rows were loaded and the stored cited count is 0. If the rows are missing, or the stored count is above 0 and did not change, the citation clause is left off and the visit note still goes out. This narrows the October 2026 decision that the note should say the citation count stayed put, including the words "+0 citations". That decision still stands on the point that the email itself is not dropped. Alert citation counts follow the site rule: a blank code counts, and C0010, M9999, and a code shaped like C0000 do not. A California bulk-file change with no new report id is a warning. The snapshot stays pending so the next run retries it. Real errors still exit 1. A Loops 401 exits non-zero, writes `alert_send_error` on the scan and a failed manifest, and is not counted as sent. An unsent alert older than 7 days is expired and is not mailed later as a backlog. `CA_ALERTS_SEND` defaults to 0. The Mac job does not pass `--send` unless that value is 1. With 0, the would-send list is printed and written to the manifest.

**Rejected:** Counting every area delta, including publication flips, and then listing only the first 20 lines. Printing "+0 citations" when the stored count is above 0 or the rows were not loaded. Treating the bulk-file gap as a fatal error. Letting the Mac wrapper exit 0 after a Loops 401. Sending every held note once mail is turned back on. Leaving `--send` hardcoded, which a git pull would turn back on.

**Source:** Phase 2 addendum items 6, 7, 7b, and 7c. Branched from `0446a2c`. California family alerts were paused on 2026-12-14.

---

## 2026-12-15 — Weekly ingest classifies steps and stops recompute when a required loader fails

**Decided:** Each step in `scripts/weekly_inspection_ingest.py` is required, optional, or recompute, in one table. A required failure marks that state failed, skips the rest of that state's steps including `recompute_publishable`, prints `recompute skipped: required step failed`, closes the ledger as failed, and exits non-zero. An optional failure is recorded, later steps including recompute still run, the ledger status is `partial`, and the process exits 1. That exit skips that state's snapshot refresh and the normal success-path alert. Washington SDCP is optional: zero licenses exits 1, later Washington steps still run, and the state exits 1 with a partial ledger. Missouri's directory ingest is required, so a failure skips Missouri's recompute. California's county roster stays optional. Illinois and Texas have no loader that can sensibly be required. The row-drop guard fails the state when inspections or deficiencies fall by more than the smaller of 0.5% and 50 rows. The fingerprint is read-only SQL with a bound state code. Its hash is id, inspection date, and total deficiency count, so `narrative_summary_version` is not in it. California county recompute stays before citations, so a later citation failure cannot un-run it. Washington's AFH flag update skips rows already set and does not alter the table at runtime. The smoke step fails if any check fails. HTTP 429 is retried once, and a second 429 is a failed check. Per-step row counters (read, inserted, updated, skipped) are null on real runs because only `STEP_REPORTS` fills them; they are planned as a follow-up, and the manifest currently records exit codes, failed-step counts, and input file hashes.

**Rejected:** Leaving every non-zero step as a state failure, which hid a required loader failure inside a long optional list and still refreshed publish flags. Treating Washington SDCP as required, which would skip discovery and PDF download. An 80% smoke pass share. Exiting 0 on an optional failure, which would still refresh that state's snapshot and send the normal alert. One shared concurrency group for the weekly ingest and the nightly snapshot. Cancelling an in-progress ingest. Changing what `recompute_publishable` does. Putting the Arizona inspect overwrite fix on this branch. That shipped as pull request 345.

**Source:** Phase 2 orchestrator brief, branched from `ca7c7cad`, December 15 2026. The Washington AFH `ALTER TABLE` waited 120 seconds on manual run 49160669865 (December 13) and blocked site reads.

---

## 2026-12-15 — Arizona weekly inspect inserts new visits and does not rewrite stored ones

**Decided:** `scrapers/az_adhs_inspections_ingest.py --mode inspect` inserts a visit only when the unkeyed conflict key is new. `ON CONFLICT DO NOTHING` leaves `total_deficiency_count`, `narrative_summary`, `narrative_summary_version`, and `raw_data` (where the Care Check status lives) as stored. A new visit still records the parsed count and raw payload, and writes `narrative_summary` as SQL NULL. `--mode deficiencies` does not run unless `--apply` is passed. The Sunday workflow calls `--mode inspect` only.

**Rejected:** Keeping the weekly `DO UPDATE` of count, summary, and raw payload. Updating only `source_url` on conflict. Letting `--mode deficiencies` delete and rewrite findings from a scheduled or accidental run.

**Source:** Sunday inspect run overwrote hand-corrected counts, statuses, and held summaries. Next scheduled run is 2026-12-20 08:00 UTC.

---

## 2026-12-14 — Chart "Last citation" stays on the stored trajectory

**Decided:** The profile chart's "Last citation" month stays the newest `trajectory_series` month whose `facility_score` is above zero. That series is the JSON in `facility_snapshot_store`, read in `deriveTimeline`. The header's last visit and the Type A / Type B sentence stay on the live inspection and deficiency rows. A chart that lags a visit ingested after `computed_at` is a stale store row, not a filter in the page. Do not recompute the chart label from the live rows, and do not change the snapshot function to close that gap.

**Rejected:** Painting the chart's last-citation label from `totals.lastCitation` while the bars still come from the store. That would name a month the bars do not mark. Calling `facility_snapshot()` on the request path. Editing the trajectory SQL.

**Source:** In Home Care Center, North Hills, license 197609877, December 14 2026. The store row was computed at 2026-12-13 23:17:59Z and its only positive month is 2025-10. The November 19, 2026 visit and its Type B row (`87463(h)`) were inserted at 2026-12-14 14:24:23Z. Pioneer Care Home, Long Beach, is a different gap: its last deficiency visit is 2024-11-12, which is inside the 3-year count and outside the 24-month trajectory, so a fresh store row would still show no cited month on the chart.

---

## 2026-12-14 — Colorado hubs: higher-severity count uses serious_citations

**Decided:** 2026-12-14 Colorado hubs: higher-severity count uses serious_citations; any-citation count keeps its own label.

**Rejected:** Calling the any-citation count higher-severity or Level C, D, or E. Changing other states' wording.

**Source:** Aurora, Denver, and Colorado Springs city hubs, December 14 2026.

---

## 2026-12-11 — Oregon Event ID match also requires the inspection type

**Decided:** This narrows the entry below. An Event ID match on `complaint_id` or on `(OR-ODHS, source_event_id)` also requires `inspection_type`. Fifty-four May 17 Event IDs are two types on the same home and date. A keyed CSV row skips a stored row with a blank `complaint_id` only when `total_deficiency_count` matches, including both null. A CSV row with no Event ID still matches any stored row for that facility, date, and type, and the count is not used. The loaded index and the rows inserted earlier in the same file both carry type and deficiency count.

**Rejected:** Treating the Event ID alone as the whole visit. Skipping every keyed row that shares a date and type with any blank `complaint_id`. Requiring the deficiency count when the incoming Event ID is blank.

**Source:** Review of draft pull request 315, December 11 2026.

---

## 2026-12-11 — Oregon inspection re-runs skip visits already stored

**Decided:** `scrapers/or_inspections_ingest.py` writes the CSV Event ID to `inspections.complaint_id` and leaves `source_event_id` null. That is the 2026-05-17 shape (`source_agency = 'OR-ODHS'`). Before insert, skip the row when that facility already has the Event ID on `complaint_id` or on `(source_agency, source_event_id)`. Also skip when the same facility, date, and type already exists for `OR-ODHS` or a blank agency, and either the incoming Event ID is blank or the stored `complaint_id` is blank. Two same-day visits with different non-empty Event IDs are both kept. The insert uses `ON CONFLICT DO NOTHING`, and a conflict counts as skipped. `or_ltc_to_bundle.py` still exits immediately and does not write inspections.

**Rejected:** Setting `source_event_id` (a third row shape; the May rows match on `complaint_id`). A new unique index or migration. Deleting the 2026-12-06 duplicate rows in this change. Collapsing two different Event IDs that share a date and type.

**Source:** The 2026-12-06 full-file run inserted 10,173 Oregon rows, 10,109 of them copies of the 2026-05-17 load. The insert wrote `complaint_id` null, and the unkeyed unique index treats that as a different key from `complaint_id = Event ID`.

---

## 2026-12-10 — Bring back the independent wording that describes StarlynnCare

**Decided:** Blake picked "Bring back the independent wording that describes StarlynnCare, like the footer, terms page and Editorial Independence labels." The footer says "An independent civic-data publisher." Terms say "an independent editorial publisher." The home description says "Public regulator data, independent family resource." The methodology, mobile trust bar, and governance bar use the Editorial Independence label again. The full llms file says StarlynnCare is "an independent memory care directory." The organization schema adds "Independent of operators." The state facilities metas for Arizona, Washington, and the default states end with "Independent {regulator} data."

**Rejected:** Bringing back commission, paid-placement, lead-fee, referral-fee, reader-membership, "funded by," or "verified" claims. Changing "Each listing uses state inspection records." Restoring the deleted stat bar, the city-intro "independent signal" lines, or the "for independent verification" FAQ lines.

**Source:** Blake, December 10 2026.

---

## 2026-12-10 — Keep "independent"; only the commission wording comes off

**Decided:** Blake said "why wouldn't we say independent? i think leave independent as is". The city facilities meta, the mobile footer, and the facility snippet keep the Independent wording that is on main. Arizona, Washington, Pennsylvania, and the default state-hub descriptions end with "Independent {regulator} data." Colorado never had that sentence. Only ", no commissions" stays removed. The records email source line stays "Sources: state licensing portals and verified public records." The refreshed date stays out of the meta.

**Rejected:** Taking "independent" off because a reviewer asked for it. Putting ", no commissions" or "refreshed {date}" back. The refreshed value is the newest facility row's updated_at, not a date on the state's record.

**Source:** Blake, December 10 2026.

---

## 2026-12-10 — State hub metas and the records email drop the commission line

**Decided:** State-hub meta descriptions no longer say ", no commissions." The records email source line is "Sources: state licensing portals and verified public records." Those metas do not append "refreshed {date}". `stats.lastRefreshed` is the newest publishable facility row's `updated_at`, not a date on the state's record. Home counts and "severe deficiencies" use `pluralize`, including 1. `records-email-loops.zip` and the live Loops template were not republished.

**Rejected:** Treating `facilities.updated_at` as the state's data date. Editing the Loops zip in the same change. Removing other "Independent" lines that are a different sentence; those stay until there is a ruling.

**Source:** Copy pass on the state hub and records email, December 10 2026. Pull request 310 merged while this branch was open. Its disclaimer stays at the end of the records email. This change does not rewrite that sentence.

---

## 2026-12-08 — Every page and email carries the same short report disclaimer

**Decided:** The footer sentence is "These reports are compiled and summarized automatically. They can contain errors, and we can make mistakes. Please read the full state record." It lives in `src/lib/legal/reportDisclaimer.ts` and is rendered by the site footer, the mobile footer, and the pages that do not use those footers (sign-in, the preview gate, admin, and the Washington review tool). The same sentence is the last block of every MJML template.

**Rejected:** A longer warranty paragraph in the footer. The terms already disclaim accuracy, and the methodology page already says the records are not medical or placement advice. Repeating that legal text on every page would bury the point.

**Source:** Blake, December 8 2026. The existing footer line "Each listing uses state inspection records" stays. It is a source claim, not this disclaimer.

---

## 2026-12-06 — The live Loops templates now match the new emails

**Decided:** The published records template is titled "What the state wrote," with the notes under "Visits and citations." Its subject is `What the state wrote for {facilityName}`. The published watch welcome no longer has a comparison block. Its subject stays `You're watching {facilityName}`. Both keep the same Loops template ids the site already uses.

**Rejected:** Sending the new notes through the old template, which still said the citations had been translated and still had an empty "How it compares" heading.

**Source:** Published in Loops on December 6 2026, on the existing Records Delivery and watch-welcome transactional emails. The site still sends the old short body until pull request #307 is deployed.

---

## 2026-12-06 — The records email heading is "What the state wrote"

**Decided:** The records email title is "What the state wrote for {facility name}." The eyebrow is "Since 2021." The label above the notes is "Visits and citations." The watch confirmation does not get a replacement for "How it compares." That block is gone. "Recent inspections" stays the label on the short date list.

**Rejected:** Leaving "Full Inspection Record" and "How it compares" as the headings. "Full" overclaims a file that stops at 2021 and, on a very long record, stops again so the message can be delivered. A comparison heading with the sentence removed is an empty section.

**Source:** Blake, December 6 2026, on the records-email pull request. The Loops subject has to be set to `What the state wrote for {facilityName}` when `records-email-loops.zip` is published. The zip does not set the subject.

---

## 2026-12-06 — Inspection-record emails quote the state file and skip the comparison

**Decided:** The records email lists every visit since January 1, 2021, with that state's tag, the section, and the inspector's words. When the file only has the cited rule, the email says so. It does not include the weighted-citations-per-bed comparison. That sentence is off every product email. The profile page still shows the comparison when its guard passes. A record longer than 80,000 characters stops at a finding boundary and says the rest is on the profile. The email does not call the notes a translation. The offer on the profile says the same thing.

**Rejected:** Leaving the three-date list and the peer ratio in the records email. Writing a plain-language rewrite of each citation. Sending the whole file when it would be clipped in Gmail. Calling `facility_snapshot` while building the email.

**Source:** Blake, December 6 2026, after the Britta Care records email. The published Loops template still has to be replaced with `records-email.mjml` and `watch-welcome.mjml` before the live message drops the old heading.

---

## 2026-12-05 — Bot protection challenges unknowns, and public pages skip the proxy

**Decided:** This narrows the same-day country deny and removes the crawler user-agent bypass. Vercel Bot Protection is on, action challenge. AI crawlers and AI assistants stay allowed. Custom rules, in order: bypass only `/api/stripe/webhook`, `/api/revalidate-profiles`, and the header `x-starlynn-ci` (GitHub secret `FIREWALL_CI_TOKEN`); deny SemrushBot, MJ12bot, DotBot, DataForSeoBot, BLEXBot, PetalBot, Bytespider, YandexBot, and HeadlessChrome by name; challenge the Netherlands, Singapore, Germany, France, Brazil, Pakistan, Argentina, and Bangladesh; rate limit facility and inspections pages to 100 requests per IP per minute, excluding prefetch. `src/proxy.ts` matches only `/admin`, `/api/admin`, and `/sign-in`. A hidden state 404s from `src/app/[state]/layout.tsx`, and the Texas article files 404 from `src/app/texas/layout.tsx`. `robots.ts` allows the search and assistant agents and disallows the named low-value crawlers. AhrefsBot is left alone.

**Rejected:** A user-agent allow list for Googlebot and the LLM crawlers. Anyone in a blocked country could send that name and skip the geo rule, and Vercel already checks real crawlers by IP. Denying those countries, which blocks families and VPN users while US-hosted scrapers pass. Leaving Clerk's proxy on every public page, including a CDN hit. Turning AI bots to deny. Blocking AhrefsBot.

**Source:** Blake, December 5 2026, after the Ahrefs country chart. Google Search Console for November 5 through December 4 still showed almost no readers in those countries. `SITE_UNLOCK_PASSWORD` is not set on the Vercel project, so the preview password gate has no password to enforce. The gate code remains and runs on the paths the proxy matches.

---

## 2026-12-05 — The firewall blocks seven countries, not the rest of the world

**Decided:** This narrows the same-day worldwide deny. The live rule denies only the Netherlands, Singapore, Germany, France, Brazil, Pakistan, and Argentina. The crawler bypass is unchanged: Googlebot, Google-Extended, Google-InspectionTool, Bingbot, GPTBot, ChatGPT-User, OAI-SearchBot, ClaudeBot, Claude-User, anthropic-ai, PerplexityBot, Perplexity-User, and CCBot pass from any country, and so do `/api/revalidate-profiles` and `/api/stripe/webhook`. India, Bangladesh, Canada, the United Kingdom, the Philippines, and US territories stay open.

**Rejected:** Leaving the deny as "country is not the US," which blocked families abroad and territories for a few search clicks a month. Blocking India, which is a real audience for this directory and a small share of the chart. Turning on Vercel's AI-bot ruleset, which would close the LLM crawlers. A bots-only rule, which misses scrapers that look like a normal browser.

**Source:** Ahrefs geography Blake sent December 5 2026: Netherlands 1,996 (21.2%), Singapore 1,893 (20.1%), United States 1,594 (16.9%), Germany 903 (9.6%), France 310 (3.3%), Bangladesh 267 (2.8%), Pakistan 246 (2.6%), India 179 (1.9%), Argentina 161 (1.7%), Brazil 154 (1.6%). Google Search Console for November 5 through December 4 had 536 US clicks and, for those countries, Netherlands 0, Singapore 0, Germany 1, France 1, Brazil 1, Pakistan 0, Argentina 0, India 1, Bangladesh 4.

---

## 2026-12-05 — City hubs stay a week, and visitors outside the US are blocked

**Decided:** City hubs use `revalidate = 604800`. An ingest posts each touched home's city path to `POST /api/revalidate-profiles`, along with the profile and inspections paths. A failed `region_hub_stats` call logs and leaves that block off the page. It does not call `connection()`. The home list is already loaded, and a 500 was being requested again by crawlers. Sitemap routes stay `force-dynamic` so a deploy does not query every facility while it builds. Their `Cache-Control` is one day (`86400`), which is what the edge holds. Vercel functions stay in `iad1`. The project firewall denies requests whose country is not the US. It bypasses that deny for Googlebot, Google-Extended, Google-InspectionTool, Bingbot, GPTBot, ChatGPT-User, OAI-SearchBot, ClaudeBot, Claude-User, anthropic-ai, PerplexityBot, Perplexity-User, and CCBot, and for `POST /api/revalidate-profiles` and `/api/stripe/webhook`.

**Rejected:** Caching a city page for six hours. Turning a stats timeout into a 500 so the page is not stored. Giving the sitemaps `revalidate = 86400`, which prerendered the full facility list into every deploy and failed a build that has no database. Blocking the named crawlers, which would close the site to search and to the LLM bots already named in `robots.ts`. Blocking Stripe webhooks or the rebuild route, which are called from outside the US.

**Source:** Vercel usage for the cycle that opened November 27 2026. City-hub `region_hub_stats` timeouts were still in the production logs on the morning of December 5. Function regions in the earlier logs included Singapore, São Paulo, and Paris. Blake asked to stay open for LLMs and to block foreign traffic.

---

## 2026-12-04 — A missing snapshot is a normal cached page

**Decided:** This reverses the same-day "cold miss returns 500" decision for the missing-snapshot case only. `profileSkipsStoredPage` is true only when `profile.degraded` (the facility or inspection read failed). A home with no `facility_snapshot_store` row renders the record without the comparison block, and that page is stored. The same rule is on `/[facility]/inspections`. The request path does not call `facility_snapshot()`. A real read failure still throws, or calls `connection()`, and is not stored. Facility profile and inspections `revalidate` is 7 days (`604800`). Changed homes are rebuilt by `POST /api/revalidate-profiles` (secret `REVALIDATE_SECRET`), which also expires that home's snapshot data-cache tag immediately. The per-instance snapshot map no longer answers from a fresh hit, so that expiry is what the re-render reads. It still returns the last good snapshot when the read fails. The refresh job bumps `computed_at` on every successful recompute and posts only the homes whose snapshot JSON changed. Ingest posts homes it touched (`facilities.updated_at`, or a new inspection or deficiency row). The nightly job fails and emails the operator when coverage of publishable homes is under 99%, or any publishable `computed_at` is older than 48 hours. Vercel functions are pinned to `iad1`. Peer medians stay in the snapshot JSON; a medians table waits until the nightly fill does not finish.

**Rejected:** Removing the live RPC while still treating a missing snapshot as `connection()` — that 500s every home not yet in the store. Caching a null snapshot in `unstable_cache` for 24 hours, which would rebuild a 7-day page with no comparison after the row exists. Leaving functions in whichever region handled the request (logs showed iad1, sfo1, sin1, gru1, cle1, and cdg1) while Supabase is us-east-1.

**This also overrides** the same-day note that said not to edit the `unstable_cache` arrow. That arrow was edited once so a missing row is not cached and does not open the 45-second cooldown. Next 16.2.6 keys the data cache from the arrow's source, so this deploy drops cached snapshots. The read is a primary key, so that flush is not a stampede of live RPCs. Do not edit the arrow again for a drive-by change. The "snapshots are stored at refresh time" note still holds, except the request path no longer falls back to the RPC.

**Source:** Amendments to the snapshot plan, verified Dec 4 2026, 10:30 PM PT. Idle `facility_snapshot` timings that evening: Utah 46 ms, Pennsylvania nursing 63 ms, Oregon adult foster home 0.4 s, California 6-bed 0.9 s.

---

## 2026-12-04 — Facility snapshots are stored at refresh time

**Decided:** Profile pages read `facility_snapshot_store.snapshot` first (migration 0092) and call the live `facility_snapshot` RPC only when no row exists. `scrapers/refresh_snapshot_cache.py` upserts the full JSON after each RPC, and still writes `composite_percentile`. Nightly and post-ingest workflows run that script, by state. Peer medians stay fixed between refreshes. That matches the grading-plan rule that a band moves only when a home's record changes.

**Rejected:** Computing `facility_snapshot()` on every Next data-cache miss. Editing the `unstable_cache` callback in `readSnapshotFromNextCache` to change load behavior — Next 16.2.6 keys that cache from `cb.toString()`, so any edit empties every cached snapshot on the next deploy.

**Source:** Phase 1 round 2 live spot check, Dec 4 2026 evening. Vercel logs after PR #302: 18 snapshot timeouts and cooldowns in 17 minutes. Migrations 0009 / 0024 / 0030 already named this swap when p95 > 400ms.

---

## 2026-12-04 — City-hub memory-care group follows the card tag when a chip is passed

**Decided:** `listedInMemoryCareGroup` uses the card chip for every state when the caller passes `careChip` as a string or `null`. A chip puts the home in the group, except Washington `CONFIRMED_ACCEPTS_CHIP` and `DEMENTIA_CREDENTIAL_CHIP`, which stay out. Arizona still requires `Directed Care`. Callers that omit `careChip` keep the row-flag rule (`serves_memory_care` / disclosure / Texas Alzheimer), which `scripts/test_mc_cohorts.ts` relies on. California 50+ / 7–49 section headings say "Memory care · …" again because those sections are the tagged group.

**Rejected:** Two tests on the same city page: intro count and section split on row flags, card tag on `listCareChip` / recorded basis. That made Orange, CA print "4 with memory care" while 19 first-screen cards carried the tag, and put tagged Citrus Hills in "Other licensed".

**Source:** Phase 1 round 2 live spot check, Dec 4 2026 evening (Orange, CA).

---

## 2026-12-04 — Search snippets use the window citation count, not the last-citation clause

**Decided:** `buildFacilityDescription` calls `citationRecordPhrase` without `olderCitation` / `lastCitationDate`. The snippet is the window count ("9 citations in the last 3 years") plus last inspected. The profile body still uses the "Last citation <date>" clause from `citationRecordPhrase`.

**Rejected:** Reusing the profile-body phrase in the meta description, which printed "; Last citation Nov 12, 2025, last inspected November 12, 2025" with a capital mid-sentence.

**Source:** Phase 1 round 2 live spot check, Dec 4 2026 evening (Mission Viejo Care Cottages 2; Cedar Court, Adams, MN).

---

## 2026-12-04 — Headlines still say memory care until Blake picks

**Decided:** Round 2 does not change the homepage H1 ("Find memory care you can trust") or the seven state-hub titles ("{State} Memory Care Inspection Reports"). Body copy already does not claim every listed home offers memory care. Whether the search wedge stays memory care or the site is now elder care is Blake's call; change the headlines together when that lands.

**Rejected:** Silently retitling hubs and the homepage in this round.

**Source:** Phase 1 round 2 fix list, item 10.

---

## 2026-12-04 — A page with any unmeasured comparison layer prints no per-bed figure

**Decided:** The per-bed severity figure stays off a facility page when `severity_measured === false` or `memory_care_severity_measured === false`, or when `facility.beds` is null. That covers the overall layer, the memory-care layer, the hero, the meta description, and JSON-LD. A Colorado assisted-living home can have a measured overall peer group and an unmeasured memory-care group on the same snapshot. Printing the overall figure next to "severity is not compared" on the memory-care group is the same unsupported number. Repeat share and Frequency stay. Missing flags still mean measured, which is the older snapshot rule.

**Rejected:** Showing the overall per-bed figure when the memory-care layer on the same page is unmeasured. Editing migration 0091 to null `sev_raw` for null beds.

**Source:** Live comparison-guard check on the Phase 1 preview, Dec 4 2026 (Brookdale Skyline ALR, Grace Pointe Greeley). Phase 1 fix list P0.1–2. No database write.

---

## 2026-12-04 — Snapshot cooldown sits inside the Next data cache; a cold ISR 500 stays

**Decided:** The 45-second family cooldown for facility-profile reads stays. It is checked inside the `unstable_cache` callback for `facility_snapshot`, not before it. A Next data-cache hit still serves during a burst. A cache miss during the cooldown throws `database cooldown` and is not stored. Facility and city routes remain ISR-only (`revalidate = 21600`, empty `generateStaticParams`). A failed read still calls `connection()`, so a cold page with nothing cached returns HTTP 500. That is the later same-day decision ("Dynamic facility and city routes are ISR only"). It overrides the earlier same-day rejection of "Throwing so a first visit with no snapshot returns 500".

**Rejected:** Dropping the family-level cooldown. Checking cooldown before `unstable_cache`, which skipped the shared 24-hour snapshot and turned a burst of crawler traffic into 500s on pages that already had a cached snapshot. Serving a 200 noindex notice on a cold ISR miss.

**Source:** Live audit Dec 4 2026 (8 parallel requests, 44 of 193 profiles 500; Vercel `database cooldown served_stale=false` and `DYNAMIC_SERVER_USAGE`). Phase 1 fix list. No database write.

---

## 2026-12-04 — Texas stays in the database and off the public site

**Decided:** `HIDDEN_STATE_CODES` in `src/lib/states.ts` is `["TX"]`. `COVERED_STATES` leaves those codes out, so the footer, homepage grid, state picker, national totals, the "N STATES" badge, sitemap loops, llms files, and state APIs do not list Texas. `src/proxy.ts` rewrites `/texas`, `/tx`, `/api/facilities/texas*`, and Texas sitemap paths to a page that calls `notFound()`, which is a real 404 with the branded page. The `/tx` redirects in `next.config.ts` stay off while Texas is hidden, because those redirects run before the proxy. To publish Texas again, remove `"TX"` from `HIDDEN_STATE_CODES`.

**Rejected:** A 410, a noindex 200, a redirect, or any write to `publishable`. Deleting the Texas page files. Stripping plain-text mentions of Texas from articles.

**Source:** Owner decision, December 2026. No database write.

---

## 2026-12-04 — Dynamic facility and city routes are ISR only with generateStaticParams

**Decided:** Facility profiles, their inspection pages, and city hubs stay on `revalidate = 21600`. Each of those segments also exports `generateStaticParams` returning an empty list and `dynamicParams = true`. Next.js renders a dynamic segment on every request, with `cache-control: private, no-store`, until that function exists. No paths are built ahead of time. The first healthy request is stored. A failed read still calls `connection()`, which throws `DynamicServerError` on these ISR routes, so that render is not stored. A cold page, with nothing cached, returns HTTP 500. It does not return the 200 noindex notice a fully dynamic route would render. An `error.tsx` boundary does not catch that throw, so the cold response stays the bare 500. A later failure does not replace a page that was already stored. The city hub's facility list reads `?q=` under a Suspense boundary. The list itself is the fallback, so the homes stay in the prerendered HTML. The `?q=` filter applies after hydration.

**Rejected:** `dynamic = 'force-static'`, which would also cache a degraded render. Prerendering every facility at build time. Treating `reviews.body` as the cause: the profile loader selects `*` and the column is `overall_summary`, and a healthy production profile was already showing real citation counts.

**Source:** Production cache headers after PR 294, re-checked after PR 295. No database write.

---

## 2026-12-04 — The PA facility-size insight does not use parser severity

**Decided:** `/pennsylvania/insights/bigger-not-safer` keeps that URL. Its title is "Facility size and PA DHS inspection records". The page says PA DHS cites a personal care home under 55 Pa Code Chapter 2600 and an assisted living residence under Chapter 2800, by regulation section, and that bed count is not that record. It does not call `pa_bed_tier_severity`. That loader's average counts deficiency rows with `severity >= 3`, so those averages, the 4× ratio, the tier sample sizes, and the words severe, serious, severity, and IJ are off the page and off its cards, registry line, and llms line. Class I/II/III is Missouri's scale, not Pennsylvania's, and is not used here.

**Rejected:** "Bigger isn't safer", "5.1 severe findings", "four severe citations", and any bed-tier count taken from the severity RPC.

**Source:** Follow-up on the Dec 4 2026 data-team correction. No database write. Not pushed.

---

## 2026-12-04 — State hub headlines page ids; they do not use a new SQL function

**Decided:** `loadStateHubData` counts every publishable home in the state. The inspection headline and the severe headline share `headlineLookbackWindow`: `inspection_date` from 24 calendar months before now through today's UTC date. Severe is `deficiencies.severity >= 3` on a visit in that window. The inspection label is "State inspections in the last 24 months". Facility ids and in-window inspection ids are read with `.order("id").range()` because PostgREST stops at 1,000 rows. Counts use `{ count: "exact", head: true }` in chunks of 200. A failed page or chunk is a hub `fetchError` and the total is not a partial sum. California on 2026-12-04 is 3,551 publishable homes, 17,063 inspections in the window, and 3,792 severe deficiencies in the same window. Visits on or before that day with no start date are 35,033, and that is not the headline.

**Rejected:** A new count RPC, view, or migration. Using `count_serious_deficiencies`, which is Type A or severity >= 3 with no end date. Treating the first 1,000 facility ids as the state. Summing the chunks that succeeded after one chunk failed.

**Source:** Read-only SQL on project `fwvrupjgwvvzqiutwwdg`. No database write.

---

## 2026-12-04 — Penn Highlands Jefferson Manor is a personal care home page, not an immediate-jeopardy ranking

**Decided:** `/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy` keeps that URL. Its title, H1, meta title, share image, and card title are exactly "Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records". The body is one sentence: the page covers the PA DHS personal care home, license 40624, and a separate nursing home with the same name on that campus is licensed by PA DOH and is not covered here. The only record link is the DHS report list for id 40624. The page shows no finding count, no bed count, no license status, and no data-as-of date. The Chester and Montgomery page keeps its URL and is an index of those two county pages and their facility lists, with no severity ranking. `PA_DATA_AS_OF` is not used on either page because the existing loaders do not return each home's newest inspection date. The banned-copy guard rejects "immediate jeopardy" on `src/app/pennsylvania/insights` and on the reused hub, registry, llms, and thumbnail strings. It is not sitewide yet.

**Rejected:** "21 immediate-jeopardy findings", "highest", "more than any other", "most severe citation level", "rural", "north-central", "since 2002", "concentrated in 2018–2020", an active-license line, and calling this personal care home a nursing home. Hardcoding 2026-06-07 or 2026-08-28 as the data date. Adding a query to invent a facility list or a newest inspection date.

**Source:** Data-team correction, Dec 4 2026. No database write. Not pushed.

---

## 2026-12-04 — Profile and hub cooldowns are separate

**Decided:** This narrows the same-day note that opened one 45-second cooldown for the whole process. Facility-profile reads (snapshot, inspection bundle, compliance flag, reviews, the Washington posted report, Arizona address history, and slug redirects) share one key. City hubs, state hubs, the national homepage, and the facility browse lists share another. A failure in one family does not skip the other. A success clears only its own family. The key is still the family, not the facility. A degraded facility page is noindex. A slug-redirect read error calls `connection()` and throws instead of becoming a stored not-found. A compliance-flag, review, Washington report, or Arizona address-history error sets `degraded`. Sibling cards stay silent on a failed read.

**Rejected:** Keeping one process-wide cooldown after a routine hub count failure was marking healthy profiles degraded. A per-facility cooldown. Confirming the coupling from production logs before splitting the key. Returning HTTP 404 when a slug lookup itself failed.

**Source:** Third review of draft PR 294. No database write.

---

## 2026-12-04 — A failed inspection read is not a zero

**Decided:** This extends the same-day snapshot entry. When a profile inspection or citation read errors, times out, or is skipped because the database cooldown is open, the profile sets `degraded` and `degradedReasons`. The facility page and the inspections page call `connection()` in that case, and the citation sections say the records could not be loaded. They do not say zero citations, no findings, a clean record, or the Texas unpublished sentence. A city hub with no last-good payload uses a title with no count, `noindex`, and the same notice. `connection()` keeps that render out of the six-hour cache. A city hub whose inspection or deficiency query fails still lists the homes, without per-home citation counts. App Router pages do not have a reliable 503 with Retry-After, so the hub uses noindex plus `connection()` instead.

**Rejected:** Treating the empty default bundle as an empty file. Returning HTTP 503 from the page component. Indexing a "0 homes" title while the database is down.

**Source:** Second review of draft PR 294. No database write.

---

## 2026-12-04 — Facility and hub pages revalidate every six hours

**Decided:** This overrides the same-day note below that left `revalidate` at one hour. Facility profiles, their inspection pages, city hubs, state and city facility lists, and the state hub use `revalidate = 21600`. The state hub was `force-dynamic`; it only reads `params` (no cookies, headers, or searchParams), so it is ISR now. A failed snapshot or hub query opens one 45-second cooldown for the whole server process, then serves the last good payload or calls `connection()` when there is none. The snapshot map keeps at most 2,000 entries. `ca_memory_care_designation_basis` stays off the profile select.

**Rejected:** A per-facility cooldown, which would keep querying the hub while one facility was already timing out. Caching a degraded hub count for six hours. Leaving the state hub dynamic after confirming it has no per-request input.

**Source:** Follow-up on draft PR 294. No database write.

---

## 2026-12-04 — A failed facility snapshot keeps the last good value

**Decided:** `facility_snapshot` is cached for 24 hours under the tags `facility-snapshot` and `facility-snapshot:<id>`. A null or failed read is not stored, and the next call retries. When a good value is already cached, a later failure returns that value and logs `served_stale=true`. The facility profile calls `connection()` when the snapshot is still missing, so that render is not stored for the one-hour ISR window. A first visit with nothing cached still renders. City-hub metadata and the page share one request-scoped read of facilities, inspections, and deficiencies. The profile and the state-hub counts select the columns they read. `ca_memory_care_designation_basis` stays off the profile select because it is not a live column.

**Rejected:** Caching a null snapshot. Throwing so a first visit with no snapshot returns 500. Changing `revalidate`. Rewriting the city hub's county inspection loops. Putting `import "server-only"` on the cache helper, which breaks the tsx tests.

**Source:** Production timeouts on facility and city pages, December 2026. No database write.

---

## 2026-12-04 — The city list is every publishable licensed home

**Decided:** City-hub explainers and the Illinois cost answer describe the list as every publishable licensed home. Memory care is a label on a home's record (Oregon: the DHS Memory Care Endorsement when that home holds one; Illinois and Utah: the dementia-care label when the state file has one). Illinois prices assisted living, and memory-care pricing applies only to homes with that label. The cost figures stay the existing `formatCostRange` bands. A California newly published home can be an RCFE, RCFE-CCRC, Residential Care Elderly, or a nursing home, so the FAQ does not say the list is RCFEs only. Minnesota prints the ALDC count clause only when that count is above zero. Oregon attributes the citation tally to homes on the page. The Houston 40 / 12 and Chicago 40 / 9 figures in the H1 examples are literals in `scripts/test_city_hub.ts`, not live counts. The full old/new table is in `PR_BODY.md`.

**Rejected:** Treating those 40s as a database or sitemap count. Inventing a share of California memory care that lives in RCFEs. Querying the database to check the Dec 3 audit totals.

**Source:** Reviewer on the city-hub listed-count branch, Dec 4 2026. Copy and tests only. No database write.

---

## 2026-12-04 — A city H1 counts listed homes in every state

**Decided:** `cityHubH1` uses the listed-home count for every state. The topic word stays (`Memory care`, `Licensed homes`, `Directed Care homes`, and the other state topics). A memory-care count of zero still uses the topic "Licensed homes". The city collection ItemList counts the same listed homes. The H1 does not add an "including N with memory care" clause.

**Rejected:** Leaving Colorado's H1 on the memory-care subset (40 listed, 6 in the heading). Keeping California, Oregon, Missouri, and Minnesota headings with no listed count.

**Source:** Reviewer on the city-hub listed-count branch, Dec 4 2026. Copy and the city collection list only. No database write.

---

## 2026-12-04 — Colorado headings name licensed homes, and the excluded-homes note covers only some small Arizona homes

**Decided:** Colorado `h1Topic` is "Licensed homes" and `collectionName` is "Licensed homes in {place}", matching the capital-first shape of "Memory care" and "Memory care in {place}". The city H1, the facilities section heading, breadcrumbs, and collection JSON-LD names follow those fields. The excluded-homes footnote keeps its first two sentences and ends with "Some Arizona homes of 10 beds or fewer stay off this list under the listing rules."

**Rejected:** Saying every Arizona home of 10 beds or fewer stays off the list. Leaving the Colorado H1 and collection name as "Memory care" after the list noun became "licensed homes".

**Source:** Reviewer on the city-hub listed-count branch, Dec 4 2026. Copy only. No database write.

---

## 2026-12-04 — City hub copy counts every listed home and does not treat a zero as a clean record

**Decided:** City hub title, meta, and lede lead with the listed-home count. The memory-care clause (`, including {mc} with memory care`) is only for California, Missouri, Oregon, Minnesota, and the default states (Colorado, Illinois, Utah). Arizona, Washington, Pennsylvania, and Texas do not get that clause. Colorado's whole-list noun is "licensed homes". "memory care facilities" remains only as `memoryCareNoun` for a memory-care subset, such as a nearby deck. A zero citation or finding count is omitted. Copy does not say "no finding", "no citations", "clean record", "none on listed homes", or any other sentence that turns a missing count into reassurance. A data limitation can stay: Oregon severity is not in the records we hold, the default meta can say "Includes the citation history we hold", and Colorado can say CDPHE does not publish a memory-care roster. The short disclaimer "StarlynnCare does not publish letter grades" stays in the city FAQ. Titles and metas do not say top N%, bottom N%, percentile, rank, ranked, ranking, or a letter grade such as Grade B.

**Rejected:** Leading a title with the memory-care subset or Minnesota's dementia-license count. Calling a mixed Colorado list "memory care facilities". The Minnesota sentence "{clean} of the homes with memory care have no finding on file". The Arizona footnote that said small homes have no citations. The Pennsylvania label "No citations in the PA DHS records we hold".

**Source:** Reviewer on the city-hub listed-count branch, Dec 4 2026. Copy only. No database write.

---

## 2026-12-03 — A new memory-care home needs the same phone, address, and report check

**Decided:** This replaces the sentence in the value-rule entry below that let a memory-care label skip the value rule. A home that is not already publishable needs a fresh visit in the existing window (36 months in California), report text or a deficiency row, a phone, a street address, and lat/lng. That includes a memory-care home. A home that is already publishable stays exempt, including a live memory-care home that is missing a phone. The zero-inspection hold, the nursing cohort, the license list, the Texas hold, the Minnesota id exception, the Oregon empty-type exclusion, and the Arizona Assisted Living Home / Washington adult-family-home name exception stay as they are. The same predicate is `publishable_from_signals` and `new_home_rule_sql` in `scrapers/recompute_publishable.py`, and `eligibleUnderNewGate` in `src/lib/facility/peerCohort.ts`. Migration 0089 still reads `publishable` and does not recompute it. It is not applied.

**Rejected:** Dropping a live memory-care home that is missing a phone. Leaving a not-yet-listed memory-care home off the value rule. Copying the value rule into the snapshot, which only groups homes that are already listed.

**Source:** Blake, Dec 3 2026, relayed by the Reviewer on PR 289 round 14. No database write.

---

## 2026-12-03 — A known license code on a sibling card uses the state's name

**Decided:** This replaces the round 12 rule that every short code says "Licensed home". `listLicenseLabel` is still unchanged. On the card only, a known code is the license's plain name, before any "Licensed home" fallback. "Licensed home" is an empty type, Texas TYPE B, or a code that still has no name. Minnesota ALDC says "Assisted living with dementia care license". Minnesota AL or ALF says "Assisted living", and when `mn_dementia_care_licensed` is false the card keeps the chip's sentence "Assisted living (no dementia care license)". AL, ALF, and Illinois ALE say "Assisted living". Washington BH, ALF, and BH/ALF say "Assisted living", not "boarding home". Oregon and Washington AFH say "Adult family home". Oregon RCF and Missouri RCF / RCF* say "Residential care facility". Arizona ALC and ALH say "Assisted Living Center" and "Assisted Living Home". California RCFE, RCFE-CCRC, and RESIDENTIAL CARE ELDERLY say "RCFE" (the chip for the long form still says "RCF"). Pennsylvania special care says "Assisted living - special care". When the chip already names the license in words, the card uses those words, including an Arizona Personal or Supervisory care level. "RCFE" is the only all-caps card label. A card label does not say "memory care".

**Rejected:** Leaving AL, ALF, ALE, ALDC, RCF, and BH as "Licensed home". Saying "Residential care" for an Oregon or Missouri RCF. Saying "boarding home" for a Washington BH. Restoring the old card default that printed RCFE on every non-Colorado home.

**Source:** Review of PR 289, round 13, including the reviewer's wording correction. No database write.

---

## 2026-12-03 — A sibling card does not print a raw license code

**Decided:** The sibling card still starts from `listLicenseLabel`, and that function is unchanged, so the facility page chip is unchanged. On the card only: a California `RESIDENTIAL CARE ELDERLY` license says "RCFE"; a Washington `wa_facility_type` of AFH says "Adult family home"; a code the chip does not spell out ("BH", "TYPE B", "ALF", "ALE", and the same kind of abbreviation) says "Licensed home"; the chip's "Care facility" fallback says "Licensed home". A license already written in words stays in those words. Nursing homes still say "Nursing home". Colorado still says "Assisted living" unless the home is a nursing home.

**Rejected:** Changing `listLicenseLabel` so the facility page chip changes with the card. Printing "RCF" for a California residential care home. Printing "Care facility" for a Washington adult family home. Upgrading Next.js to get past an intermittent Google Fonts build error.

**Source:** Review of PR 289, round 12. Read-only distinct types on publishable homes. No database write.

---

## 2026-12-03 — A sibling card uses the facility's own license label

**Decided:** The "other facilities" card takes its type from `listLicenseLabel`, the same chip the facility page already shows. A nursing home uses the page's "Nursing home" badge, so the card does not say RCFE, assisted living, or memory care. Colorado's card still says "Assisted living" unless the home is a nursing home. An empty type says "Licensed home". The card does not default to RCFE. This does not change the facility page chip.

**Rejected:** A second license-type table. Leaving "RCFE" on every non-Colorado card that has a bed count.

**Source:** Review of PR 289, round 11, the Desert Breeze card. No database write.

---

## 2026-12-03 — An empty file does not link to a record, and draft flags use the service role

**Decided:** A page whose loaded inspection count is zero hides the links that open a record: the inspection-record and citation-report links, both "Get the full record" buttons, the sticky bar, and the peer, record, and full-record nav anchors. "Compare homes in [city]" stays. A page with any inspection row keeps those links as they are. The third tour question on that empty page asks whether the state has inspected the home yet. It does not name an agency or a report. A page with inspections keeps the report question, including the agency name. The draft Washington adult-family-home check reads `facility_compliance_flags` with the existing service-role client, because the public policy hides an unapproved Tier 1 flag. That query throws on error. It does not treat a failure as "no flags." This adds to the empty-file and fail-closed entries. It does not change who is published.

**Rejected:** Reading those flags with the anon client. Leaving "View inspection record" and "Get the full record" on a page that has no inspection row. Naming ADHS, DSHS, or CDSS in the tour question when no report is on file.

**Source:** Review of PR 289, round 10. No database write.

---

## 2026-12-03 — A failed window, complaint, or list read is not a zero

**Decided:** The window count, the complaint count, and the short inspection list throw when the query errors, the same way the all-time count throws. A zero or an empty list is shown only when that query succeeded. The peer band and the full-record deck use the empty-file sentence only when that loaded count is zero. An omitted count is not that sentence. Draft city pages use the Washington adult-family-home records check (`state_records_checked_at`, and no unapproved Tier 1 flag) instead of the 48-month inspection window. That is the same check production and the draft cohort count already use. This adds to the empty-file entry. It does not change who is published. No live home changes cohort because of it.

**Rejected:** Logging the error and showing "0 inspections" or an empty-window sentence. Leaving draft city pages on the inspection window for adult family homes.

**Source:** Review of PR 289, round 9. No database write.

---

## 2026-12-03 — An empty inspection file is not a peer

**Decided:** A home with zero inspection rows stays listed, says "No inspection data available," and stays out of the sitemap. Blake confirmed that for the 351 Washington adult family homes as well as the 12 Arizona homes. Those homes are not peers. They are out of the elder, memory-care, and nursing sets, including the count N, the median, and the percentile. Any `inspections` row counts, dated or not. The same predicate is `hasAnyInspection` / `ANY_INSPECTION_EXISTS_SQL` in `src/lib/facility/inspectionPresence.ts` and `has_any_inspection` / `ANY_INSPECTION_EXISTS_SQL` in `scrapers/recompute_publishable.py`. A failed inspection-count query throws. It does not render the empty-file sentence. This adds to the entry below. It does not unpublish the homes.

**Rejected:** Counting an empty file as severity 0. Treating a query error as zero inspections. Limiting the sentence and the sitemap to Arizona after Blake confirmed Washington.

**Source:** Data Pipeline check of PR 289 at `2e87d98`, and Blake, Dec 3 2026, 9:52 AM PT. No database write.

---

## 2026-12-03 — A live home with no inspection row stays listed

**Decided:** Freshness does not unpublish a home that is already publishable and has zero inspection rows. A home with any inspection, including one older than the window, gets no such hold. The hold does not publish a home that is not already live. License status, a rejection, the closed-successor hold, and the Texas hold still apply. The page says "No inspection data available" and shows no comparison, chart, or citation count. The sitemap omits that URL. The page stays reachable and is not given a noindex tag. Migration 0089 reads `publishable` and does not recompute it, so the hold is not copied into that file. This replaces the round-6 note that the 12 Arizona homes stay on the freshness drop.

**Rejected:** Unpublishing those 12. A noindex tag. Treating a stale inspection the same as no inspection. Publishing a not-yet-live home because its inspection table is empty.

**Source:** Blake, Dec 3 2026, 9:23 AM PT. No database write.

---

## 2026-12-03 — Home-care names stay in for two residential licenses

**Decided:** The outside-California home-care and home-health name rule does not exclude Arizona `license_type` `Assisted Living Home` or Washington `wa_facility_type` `AFH`. The exception is the license type, never an id list. Arizona Assisted Living Center and every other type with that name stay out. Group-home, behavioral, and the other name exclusions still run first, including on those two licenses. This replaces the "home-care name rule was not loosened" sentence in the entry below.

**Rejected:** An id list of the 65 Arizona and 28 Washington live pages. Letting an Assisted Living Center with "home care" in the name through.

**Source:** Review of PR 289, round 7. No database write.

---

## 2026-12-03 — Six license strings that were leaving live pages with no cohort

**Decided:** These exact strings are elder care, on top of the Dec 3 list: Utah `Assisted Living Facility - Type I` and `Type II`, Missouri `mo_level_of_care` `ALF**`, Pennsylvania `PERSONAL CARE HOMES`, Washington `wa_facility_type` `AFH` (the license type is null), and Illinois `ALE`. Name exclusions and the home-care name rule still run first. The home-care name rule was not loosened. The 12 Arizona homes with no inspection stay on the existing freshness rule.

**Rejected:** Treating those six as out because they were absent from the first filled list. Adding a string for the Arizona group-home and behavioral names, which the name rule already excludes.

**Source:** Data Pipeline check of PR 289 at `5c8b9ee`, and the reviewer's round 6 additions. No database write.

---

## 2026-12-03 — Blake filled the list, the value rule, and a nursing layer

**Decided:** The production license-type list is filled. Elder care is CA RCFE and RCFE-CCRC (including "Home Care" in the name), CO ALR ONLY and ALR/ACF, MN AL and ALDC, MO RCF, RCF*, and ALF, OR ALF plus AFH and RCF only when or_facility_type is AFH or RCF, PA ASSISTED LIVING*, WA BH/ALF, AZ ALC and ALH. Nursing is its own cohort: facility_type Nursing Home, OR NF, UT Nursing Care Facility. Name exclusions still run first. The 145 Minnesota ids in mn_moved_to_elder.csv are elder even when the name would exclude them. CO ALR/BISL, home-care names outside California, and Oregon rows with an empty or unknown type stay out. A home that is not already publishable and is not memory-care labeled also needs a fresh inspection (36 months for California, in this rule only), report text or a deficiency row, and phone, street, and lat/lng. Already-publishable homes and memory-care-labeled homes keep the previous checks. Texas unpublished homes stay unpublished. The 155 newly added Minnesota homes with an expired MDH license are flagged, not gated. Migration 0089 computes the same three layers and is still not applied. This replaces the empty-list decision in the entries below.

**Rejected:** Loosening the name rule so the Minnesota group homes pass without an id list. Putting nursing homes in the elder-care overall cohort. Adding a rule for the expired Minnesota licenses before Blake decides.

**Source:** Blake, Dec 3 2026, 8:14 and 8:18 AM PT. Data Pipeline dry run v2.3, v3, v3b, v3c, and OR-1.

---

## 2026-12-03 — Draft stand-in, Texas hold, and the empty production allow-list

**Decided:** Draft cohort counts use a stand-in allow-list marked "PLACEHOLDER from Data Pipeline dry run v2 elder-care bucket, pending Blake. Nursing homes excluded." Homes already publishable stay in those counts. Nursing homes and can't-tell homes are off. The production allow-list in `scrapers/recompute_publishable.py` stays empty. `scripts/test_production_allowlist_is_filled.ts` fails on purpose until Blake fills it. Texas rows keep today's `publishable` flag, in Python, in the SQL UPDATE, and in the TypeScript mirror, so the 109 unpublished Texas homes do not go live from this change. Draft peer figures use the snapshot weights (1, 3, 10, 25) over 36 months. Migration 0089 is still not applied.

**Rejected:** Filling the production allow-list before Blake approves it. Using the memory-care rent band as an assisted-living price. Treating the old snapshot median as the new cohort median.

**Source:** Review of PR 289, 2026-12-03. No database write.

---

## 2026-12-03 — Two peer layers, and the listing gate is no longer pending

**Decided:** Blake's decision replaces the "pending" sentence in the 2026-12-02 listing-goal entry. A licensed, fresh, not-rejected home can be listed without a memory-care signal. `serves_memory_care` stays a label. Peer comparison is two layers in the same state and size group: overall is every home the new gate would list, and memory care is only `serves_memory_care`. A labeled home shows memory care first, then overall. Each layer needs 10 peers on its own. Migration `0089_peer_cohort_by_memory_care.sql` is in the repo and is not applied. The live snapshot stays the old cohort until Blake runs it. Draft pages under `/draft` render only when `VERCEL_ENV` is `preview`. There is no reliable field for standalone versus mixed memory care, so none was invented. The license-type allow-list is empty until Blake approves types.

**Rejected:** Treating the old snapshot's single cohort as the memory-care layer. Inventing a standalone-versus-mixed flag. Applying the migration or running `recompute_publishable` in this change.

**Source:** Blake, 2026-12-02, listing every licensed home and seeing draft pages before either category goes live.

---

## 2026-12-03 — A Washington follow-up letter is not a second visit

**Decided:** When a follow-up letter closes a complaint or follow-up report, the visit to approve is that cited report: its date, its kind, and its sections. `is_complaint` follows the kind. The follow-up letter is never stored as its own visit. `inspection_type` on `wa_report_reviews` allows `complaint`. A PDF that returns the DSHS 404 page (licenses 755875 and 758587) can only be marked skip. License 755641 uses the working `64892 - ec.pdf` file under the same RCSForms prefix. The agent reading is prefill only (`agent_prefill` and `agent_prefill_note`). Migration `0090_wa_report_reviews.sql` is not applied.

Asis (license 754652, full report 2023-10-05) is still stored at 12 in the citation-count entry below. The letter's corrected list has 13 codes, and `388-112A-0200` is one of them. That does not change the stored 12.

**Rejected:** Saving the follow-up letter date as a zero-count visit beside the report it closes. Treating a complaint report as `full`. Substituting an enforcement letter when the inspection PDF 404s.

**Source:** The 55-letter review queue, 2026-12-03. No database write.

---

## 2026-12-03 — Washington review summary, reviewer, and a second look

**Decided:** `wa_report_reviews.summary` is the editable plain-language draft under the PDF. Approving requires that text and `reviewer`. `reviewer_note` stays a separate note. `needs_second_look` is a status, and that row cannot be approved until the status is changed. The draft wording follows `scrapers/summarize_inspections.py` (`SYSTEM_PROMPT_WA`): a few factual sentences that name the visit and what was found. This tool's wording check has no window exception, and it strips the home's own name first. Asis stays at the stored count of 12. The review screen says the letter lists 13, including `388-112A-0200`.

**Rejected:** A summary that adds memory care, dementia, or Alzheimer. Treating "Best Choice" or "Best Select" as the banned word "best".

**Source:** Review of the Washington letter queue, 2026-12-03. No database write.

---

## 2026-12-02 — Listing goal

**Decided:** StarlynnCare lists every licensed elder-care facility (assisted living, memory care, residential care, and similar) in the states we cover when its page adds value from state inspection and licensing data. Memory-care status is a label backed by evidence, not a listing requirement. The publish gate in code still reflects the older memory-care rule; changing it is pending Blake's decision. The 2026-12-03 entry "Two peer layers, and the listing gate is no longer pending" is the decision. This sentence is no longer the gate.

**Source:** Owner, 2026-12-02.

---

## 2026-12-03 — The older-inspections footnote names the hidden years

**Decided:** The footnote uses the oldest and newest calendar years of visits dated before the three-year window. One year stays "from 2021". A span says "from 2021 to 2023". Those years come from the light inspection list the profile already loads. When that list is cut off at 500 and hidden visits remain, one `inspection_date` min/max read supplies the span. "is" is for one inspection. A count of 0 renders nothing.

**Rejected:** Naming only the oldest year of every loaded visit, including visits already shown. A second pass over homes. A new column.

**Source:** The footnote "24 older inspections from 2021 are not shown above" on a home whose hidden visits continue through 2023. No database write.

---

## 2026-12-03 — The older-visit count is the loaded list, and the cap is not a client export

**Decided:** The "Show N older visits" control counts `olderVisitCount`: the exact number of visits loaded for that list, minus the visits already rendered. A missing or non-finite head count or rendered count uses the loaded visits that are not shown. The result is an integer at or above 0. Zero hides the control. `PROFILE_VISIBLE_VISITS` is read from `citationWindow.ts`. Window visits the profile did not load stay on the full-record link (`olderWindowVisits`).

**Rejected:** Importing `VISIBLE_VISITS` from `OlderVisits.tsx`. That file is a client component, so the server received a value that is not 25. Subtracting it was NaN, and `slice` treated it as 0, which hid every visit behind the control. Also rejected: adding `olderWindowVisits` into this count. Those rows are not in the list the button opens.

**Source:** Production facility pages, including Lebanon Veterans Home, rendered "Show NaN older visits". No database write.

---

## 2026-12-03 — The older-inspections footnote uses "is" for one, and the full record repeats it

**Decided:** The sentence is "1 older inspection from {year} is not shown above." For more than one it stays "are". A count of 0 renders nothing. `/inspections` uses the same `FullHistoryWaitlist` and the counts the profile already loaded. The year is still the single oldest year.

**Rejected:** A new sentence on the full-record page. A year range. Another inspection query.

**Source:** The footnote on facility pages. No database write.

---

## 2026-12-03 — A peer percentile is null when the group has no spread

**Decided:** In the draft `facility_snapshot` (0088, not applied), each of severity, repeat, frequency, and trajectory is null when fewer than two peers have a value or every peer with a value is tied. Otherwise the figure stays `(1 - percent_rank()) * 100`. Frequency is ordered only among peers that have a value. The composite is the plain average of the non-null severity, repeat, and frequency figures, and there is no grade without a severity figure. On the page, a null figure says "No peer comparison". A null grade or composite does not print a letter.

**Rejected:** Mid-rank. Treating a tie as 100. Printing a letter when the composite is missing.

**Source:** Blake approved the narrow tie fix for PR 284. Draft `0088_tiefix_narrow_draft.sql`.

---

## 2026-12-03 — A survey header is not a citation on the page

**Decided:** Displayed citation counts skip `^[A-Z]0000$`, `C0010`, and `M9999` after trim and uppercase. A null or empty code still counts. The check is `isCountableCitation` in `src/lib/facility/countableCitation.ts`. Head counts use the matching PostgREST `or` filter in that file, because `NOT IN` drops nulls. Listing and sitemap eligibility stay on the raw rows (`regionsHubCount.ts` passes raw presence into `facilityListedInSitemap`; `stateCityCounts.ts` still means "has any row"). `0088_snapshot_exclude_header_rows.sql` is a draft and is not applied.

**Rejected:** Deleting the rows. Counting `00000` as a header (`like '_0000'` matches it; the helper does not). Changing who is listed or which `/inspections` page is in the sitemap.

**Source:** `/cursor/stores/bot/reviews/site_deficiency_count_code_check_20261202.md`. Read-only SQL on project `fwvrupjgwvvzqiutwwdg`. Lebanon Veterans Home holds 103 rows and 64 countable citations.

---

## 2026-11-30 — The photo caption uses the same visit label

**Decided:** The desktop photo caption on a facility page uses `lastInspectionKindNote`. A complaint-only visit stays "(complaint)". A visit whose official type names another kind uses that full label, lowercased, in the parentheses.

**Rejected:** Leaving "(complaint)" on a combined visit because the complaint flag is true.

**Source:** Preview of the Yuma Senior Living page after the visit-label change. The summary and the tour were already split. The caption still said "(complaint)".

---

## 2026-11-30 — A visit with two official types shows both

**Decided:** The inspection list reads the official type already stored on the row. Arizona `raw_data.inspection_type_raw` "Complaint;Compliance (Annual)" is labeled "Complaint and Compliance (Annual)". Missouri `survey_category`, Illinois `survey_subtype`, a Colorado or CMS type that already says combined, a survey/health/general inspection flagged as a complaint, and an Oregon comma-separated type list are treated the same way. The summary and the tour question count a complaint-only visit separately from a visit that is a complaint and another kind. Citation counts stay. Nothing is written back to `inspections`. Washington's headline still counts `is_complaint` as a complaint investigation.

**Rejected:** Rewriting `inspection_type` or `is_complaint`. The Arizona unique key includes `inspection_type`, and the first matching word in the importer is what made these rows "complaint". A Yuma-only sentence. Calling a single stored type such as Oregon "Kitchen" or "Re-Licensure" anything other than the annual label.

**Source:** Mike Kennedy, Yuma Senior Living, license AL10505C, 2026-11-30. Read-only SQL on project fwvrupjgwvvzqiutwwdg: 1,501 Arizona "Complaint;Compliance (Annual)" rows, 1,768 Missouri complaint-plus-licensure rows, 212 Illinois semicolon subtypes, 620 Oregon comma lists, and Colorado/CMS surveys whose type is not the word complaint.

---

## 2026-11-28 — Cited FAQ, title hook, and the county rail

**Decided:** The “Has this home been cited?” FAQ and its JSON-LD use `citationRecordPhrase`: “&lt;N&gt; citations in the last 3 years”, plus “Last citation &lt;Mon D, YYYY&gt;” when an older row exists, or “No citations in the &lt;agency&gt; records we hold since &lt;date&gt;”. The title and og:title hook says “no citations in 3 yrs”, and a Texas Type A/B/C license is “Licensed Assisted Living”, not “— TYPE B”. “Inspection reports for this home have not been parsed yet” is shown only when the visits on the page have no narrative. An older visit outside the three-year list says the visits we hold are older than the last 3 years. The county “fewest weighted citations” rail is removed, including its rank badges.

**Rejected:** Computing that rail across every home in the county. The weighted figure comes only from `facility_snapshot`, and one call per home on every county page is not build-safe. A head count is a different number. Also rejected: “No inspection records yet indexed” next to a visit we already hold, and an unqualified “no citations” title for a home with an older citation.

**Source:** Re-review `/cursor/stores/bot/reviews/pr281_review_20261127.md`. No database write. No schema, RPC, index, migration, or workflow change.

---

## 2026-11-28 — "None on record" and "Top N%" are not facility or hub copy

**Decided:** A missing inspection date says "No inspection date in the records we hold." A missing listing field on the confirm page says "Not in the state file we hold." County and homepage comparisons print weighted citations per bed against the peer median, with the agency and the 36-month window, or they print nothing. Equal values share one position. `rankPhrase.ts` is deleted because nothing calls it.

**Rejected:** Leaving "None on record" on state stats, outreach facts, or Pennsylvania county labels. Leaving "Top N%" and percentile bars on the homepage card, county rail, carousel, or mobile hubs.

**Source:** Follow-up on the facility-page copy change. No database write. Outreach sending code is unchanged.

---

## 2026-11-28 — Facility citation copy uses deficiency rows and names the window

**Decided:** A facility page says "<N> citations in the last 3 years". When a deficiency row is older than that window, it adds "Last citation <Mon D, YYYY>" from the newest cited inspection in the bounded list. When the rows we hold have no citation, it says "No citations in the <agency> records we hold since <earliest inspection we hold>". "licensed memory care home" is printed only when `memoryCareBasis().recorded` is true. Stored tour questions that contain a date, a digit, a number word, or a zero/none claim are dropped at render and replaced from the live profile. Peer copy is the weighted-citations-per-bed value against the peer median, with the agency and the 36-month window. The percentile math is unchanged and is not printed on these surfaces. Texas still does not say "0 citations" or "clean record" when nothing was published.

**Rejected:** Calling a window of zero "no citations on record" or "None on record". Using `inspections.total_deficiency_count` for that sentence. An unbounded fetch, or a `facilities!inner` embed with ORDER BY and LIMIT, to find the older citation. Printing "does not offer memory care" when the basis is missing.

**Source:** `/cursor/stores/bot/reviews/page-copy-accuracy-diagnosis-2026-11-27.md`. Sunrise at Yorba Linda, license 306002568, Type B 87465(a)(9) on 2022-10-18. No database write.

---

## 2026-11-28 — Paged reads sort by id, and a Pennsylvania nursing home is facility_type "Nursing Home"

**Decided:** The three paged reads in `loadStateMemoryCareStats` order by `id` before `.range()`, so a page of 1,000 cannot skip or repeat the next row. California's "tagged Type A" FAQ and JSON-LD sentence uses the same Type A head count as the headline. Pennsylvania nursing homes are the rows whose `facility_type` is `Nursing Home` (73 publishable rows also have `wa_facility_type` `NH`). Personal care leaves `facility_type` null. The CMS directory insert writes both values; the profile config follows `facility_type`.

**Rejected:** Treating a severity index of 0.0 as "clean record." The May 11, 2026 cost study scored Sunrise at Yorba Linda at 0.0, and the current CDSS record has a Type B citation from an October 18, 2022 visit.

**Source:** Re-review `/cursor/stores/bot/reviews/pr277_rereview_20261127.md`. Read-only SQL on `fwvrupjgwvvzqiutwwdg`. No database write.

---

## 2026-11-28 — State walks and profile headlines are counted, not joined

**Decided:** `loadStateMemoryCareStats` and `loadCaResearchCorpus` keep one promise per process for the day. A null result is dropped so the next call tries again. The newest inspection date is the max `inspection_date` already read while counting homes with an inspection. Window counts and the California research corpus use published facility ids in chunks and `count: "exact", head: true`. A profile renders the newest 25 visits. The headline, the last-citation date, and the 90-day severe line use those exact counts, and the severe line can read one later page when the newest 25 have no deficiency row. The full record page loads the window 100 visits at a time. No schema, index, or RPC was added.

**Rejected:** Raising the anon `statement_timeout`, adding an index, or adding a `state_memory_care_stats` RPC. Those were diagnosis only. Caching a failed walk. Computing the headline from the 25 rendered rows. Embedding `facilities!inner` or `inspections!inner`, which PostgREST plans as a lateral join and which timed out under the 3-second anon cap.

**Source:** `/cursor/stores/bot/reviews/build-timeout-diagnosis-2026-11-27.md`. Preview of main, not this branch, failed static generation. Read-only. No database write.

---

## 2026-11-28 — A Washington inspection is not a complaint, and a California citation is a row

**Decided:** On a Washington profile, "Last inspection" is the newest non-complaint inspection row, or the newest posted PDF only when `doc_type` is `inspection`. A complaint investigation is its own line. The page does not use `facilities.last_inspection_date` for that headline, because the column can hold a complaint month. `wa_latest_posted_report` still returns one PDF. When that PDF is an investigation, an older inspection month in `wa_pdf_inventory` stays hidden until the function can take a document type. California headline counts are the Type A and Type B deficiency rows whose parent visit is in the three-year window. A substantiated complaint with no rows is not added. The window phrase is always shown for California. Inspections and their deficiencies are paged. A phone is shown only when it has 10 digits, or 11 with a leading 1. Otherwise the cell says "Not on file" and links the regulator record. Oregon license links go to `/Providers/Details/{license}`. A compliance-banner link uses the state's short regulator name (CDSS in California, DSHS in Washington). No phone numbers and no Oakmont banner row were written.

**Rejected:** Scraping phones or the CDSS TSO block during render. Writing the 82 Oregon phones or the Oakmont flag in this change. Calling a complaint the last inspection. Keeping the 50-inspection cap. Labeling every banner link "DSHS".

**Source:** Read-only SQL on project `fwvrupjgwvvzqiutwwdg`, 2026-11-28. CDSS facility `345002797` still returned `ActionType` "Revocation Action Pending" with `CaseClosed` false and `STATUS` "Licensed".

A facility page does not link to a lead-gen directory (`senioradvisor.com`, `caring.com`, `aplaceformom.com`, `seniorly.com`, and the same kind of host). That URL is not the home's website. A listed price may still name the directory, without a link, and the cost card does not print a "Source" label when that name is not a link.

Severity sentences use the regulator's own terms, and only when that profile's rows carry the scale. California Type A, Illinois Type 1, Oregon Level 4, Colorado Level E, Minnesota Level 3 or 4 (SS G–L), Utah High or Extreme, Washington assisted living Type A, Missouri Class I, and a CMS J–L grid (Washington, Colorado, and Pennsylvania nursing homes). Pennsylvania personal care, Arizona, and Texas do not get the sentence. "None are tagged …" is printed only when every citation in the window has a scale value. This corrects the same-day sentence that left Minnesota, Utah, Washington assisted living, and Missouri off the scale. The twelve Minnesota homes that lost the line had SS G or SS I, so Level 3 stays on that line with Level 4.

---

## 2026-11-27 — Colorado stores the event key, and a document URL still counts

**Decided:** This corrects the same-day visit-id entry below. `inspections.source_event_id` for Colorado is `raw_data.co_event_key` (for example `23033N|035H13|AL18`), not `co_event_id`. One visit is split by rule set, so `co_event_id` is on two or three rows and the unique index `(source_agency, source_event_id)` rejects it. The backfill writes the key only where `source_event_id` is null, and it stops if that write would duplicate the pair. Illinois and Colorado also qualify on a date, a citation count (zero allowed), and an http(s) source URL, so the Colorado CMS nursing home with a link still passes. A visit id with no URL still passes for those two states. Every other state still needs the URL.

**Rejected:** Copying `co_event_id` into `source_event_id`. Treating a URL as insufficient for Illinois or Colorado.

**Source:** Applying PR 274, commit `ea7436b`. 318 Colorado event ids are on 646 rows. No database write in this correction.

---

## 2026-11-27 — Previous operator's inspections stay on the new home's page, under the old name

**Decided:** When a closed license and a new license share an address, the new profile lists the old inspections at the bottom under the heading "Inspection records of previous facilities at this address". The link is text in `facilities.license_status_detail`: the closed row says `StarlynnCare row {successor uuid}`, and the new row says `previous StarlynnCare row(s): {old uuid}`. A small parser reads that. A structured column would be better; this change does not add one. The new home's InspectionSummary, citation-hook title, quality-gate inspection check, and LocalBusiness use only its own inspections. A closed page keeps the Closed chip and, when the successor is publishable, links "Now operating at this address: {name}". No redirect.

**Publishable:** `recompute_publishable.py` leaves a CLOSED row that names a successor at its current `publishable` and logs it. That is on top of the Directed Care rule: losing Directed Care still does not unpublish a licensed Arizona home, and a CLOSED row with no successor note still comes down. Other states are unchanged unless a row carries that same note.

**This narrows** the same-day sentence that every closed license comes down. It does not change the California two-view unpublish.

**Rejected:** Merging the old inspections onto the new row. Counting them toward the new home's inspection requirement. Putting them in the successor's JSON-LD. Redirecting the closed URL. Depending on the operator's map CSV.

**Source:** Blake, 2026-11-27. Arizona Care Check notes on project fwvrupjgwvvzqiutwwdg: 47 CLOSED rows and 46 successor rows.

---

## 2026-11-27 — Illinois and Colorado visit ids, and one Washington citation count

**Decided:** Illinois and Colorado inspections qualify for the gate without a document URL when they have a date, a citation count (zero allowed), and a visit id in `source_event_id`. Illinois already stores the FOIA visit id there. Colorado's id is `raw_data.co_event_id` (for example `M5T211`); the backfill copies it into `source_event_id` and still does not invent a tableau URL. Every other state still needs a date and an http(s) URL. `GATE_ENFORCED` stays false.

Washington's citation count is the number of distinct cited WAC requirements, one citation row per code. A second "This requirement was not met" line inside one rule, or the same rule restated later in the letter, is still one. Asis (license 754652, 2023-10-05) stays 12. Blue Orchid (license 757030, 2025-05-20) is 13, not the 15 lines the parser used to emit. A stored count with no citation rows is left alone.

**Rejected:** Requiring a source URL for Illinois or Colorado. Counting every not-met line. Setting a Washington count to zero because the citation rows were never stored. Turning the gate on.

**Source:** Read-only SQL on project `fwvrupjgwvvzqiutwwdg` after the PA, UT, and WA writes. Live pages failing the date + URL + count test: WA 478 of 1,131, IL 300, CO 70, AZ 2. PA 429 and UT 118 pass. A previous operator's inspections, from the entry above, still do not satisfy this home.

---

## 2026-11-27 — Inspection gate fields for WA, IL, UT, CO, and PA

**Decided:** A stored inspection can carry a date, a source URL, and a citation count only when each value comes from the regulator's file. Zero is a real count. A blank or unreadable file stays null.

Washington adult family homes: the forms page `https://fortress.wa.gov/dshs/adsaapps/lookup/AFHForms.aspx?Lic=` links to the PDF. The citation count below was first described as the number of WAC blocks that say "This requirement was not met". That description is superseded the same day by the entry above: the count is the number of distinct WAC codes. A consultation letter that says the WAC was not cited is zero. A scan with no text layer is not zero. The license on the report must match the roster after stripping leading zeros (`0000754592` and `754592`). The stored URL is the PDF. The day is the "completed an inspection on" date, then the licensee line, then "During a visit on". Month-only dates stay the first of `posted_month`, which the profile already prints as a month.

Illinois: guest `FacilitySearchLookupHomePage.getFaciliyResult` and `LLCS_LicensePageUnauth.getLicenseResult` return the roster and `licId`. They do not return a survey PDF. The FOIA `tags` cell is the citation count. "none", "No Violations", and "NONE" are zero. A blank cell is unknown. A "no violations" line does not erase a 295 line in the same cell. `source_url` stays empty. The 30 rows already set to `https://llcs.dph.illinois.gov/s/?language=en_US#license=` are the lookup shell, which `il_llcs_documents.py` already refuses. This does not change the 2026-11 roster decision. Gate proposal, implemented the same day (see the entry above): accept a visit when it has a date, a count, and the FOIA visit id in `source_event_id`.

Utah: `license_number` is empty. The join is ArcGIS `external_id` `F23-106488` to `GET https://cclapi.dlbc.utah.gov/api/public/facilities/106488`. The public page is `https://ccl.utah.gov/facility/106488`. Dates and `findings[]` counts were already stored. The insert had been writing an empty `source_url`.

Colorado: the May 18, 2026 HFQ workbooks identify an event (`raw_data.co_event_id`, for example `M5T211`, key `23T231|M5T211|complaint`) and already store the date and the citation count. CDPHE's public lookup is the Health Facility Search tableau, one search for every home, not an address for that event. Do not stamp it onto the row. Gate proposal, implemented the same day (see the entry above): accept a `CO-CDPHE` row when the date, the count, and `co_event_id` are present. This does not turn on weekly Colorado inspection alerts.

Pennsylvania: the 73 live pages missing a count are nursing homes. They have `cms_ccn` and no DHS license id. The count is the number of F-tag rows already stored. The URL is the existing `data.cms.gov` dataset link (`r5ix-sfxw`). The personal-care portal is not their source.

**Rejected:** Inventing an Illinois or Colorado document URL. Storing zero for a Washington scan or a blank Illinois cell. Matching Utah on `license_number`. Matching the Pennsylvania nursing homes on a DHS license. Editing the Sunday workflow or the publish gate in this change.

**Source:** Read-only SQL on project `fwvrupjgwvvzqiutwwdg`, 2026-11-27. Live pages failing the date + URL + count test: WA 613, IL 300, UT 98, CO 70, PA 73. 5,638 live pages, 1,154 failing.

---

## 2026-11-27 — Arizona Directed Care is the license level, not the state

**Decided:** A home is Directed Care only when `az_license_level` trims to `Directed Care`. `azDirectedCareLicense` in `src/lib/facility/azDirectedCare.ts` is that check. `headlineLabel` and `memoryCareBasis` both call it. Personal Care and Supervisory Care use `listLicenseLabel` (`Personal Care Home` / `Personal Care`). Those labels do not add the words Memory Care. City-hub grouping for Arizona follows the chip, then the level, and does not use `serves_memory_care` once either is present. The no-inspection title is `Directed Care Home` only for that level. `GATE_ENFORCED` stays false.

**Publishable:** Losing Directed Care does not unpublish an Arizona home. `recompute_publishable.py` keeps `publishable = true` for AZ the same way it already does for WA, logs those rows, and still unpublishes CLOSED, `reviewed_reject`, and a stale inspection. Other states are unchanged. Dry-run lists rows whose flag would change.

**ADHS map:** Layer 12 is as of 2025-02-03. The ingest does not overwrite license number, expiration, status, or the Directed Care fields when `license_status_source` is AZ Care Check or `license_status_checked_at` is after that date. A CLOSED row is not written. A null map expiration does not wipe a stored date. The license-status trigger in migration 0082 stays.

**This supersedes** the sentence in the no-inspection title entry that every Arizona home with no inspections is `Directed Care Home`, and the blanket Arizona return that used to live in `memoryCareBasis`.

**Rejected:** Copying the headline sentence out of `gate.ts`. Importing `gate.ts` from `memoryCareBasis` (that file already imports the basis). Treating `az_mc_subclass` or `serves_memory_care` as Directed Care. Unpublishing the 17 Personal Care homes because the flag dropped. Letting the Feb 2025 map rewrite the 2026-11-27 Care Check corrections.

**Label count:** 17 publishable Arizona homes move off Directed Care. Other states: 0. Read-only count on 2026-11-27, project fwvrupjgwvvzqiutwwdg: 1,889 publishable AZ, 1,872 Directed Care, 17 not.

**Source:** AZ Care Check corrections on 2026-11-27 (102 rows: 51 license numbers, 34 CLOSED, 17 Personal Care).

---

## 2026-11 — Texas inspections come from TULIP guest Aura, matched by license

**Decided:** The live fetch is `scrapers/tx_inspections_backfill.py`. It is a dry-run unless `--apply`. It reads licensed `serves_memory_care` Texas homes and matches `RS_LTCProviderController.searchAccounts` on `LIcense_Number__c`, never on the Salesforce Account Id. `retrieveInspectionsInfo` is the survey (`yesData` + `mostRecentExitDate` is one zero-citation comprehensive visit; `noData` stores nothing). `retrieveRSEventForEnfAction` is the citation HHSC still publishes (`action`, `imposedDate`, `regulationCited`, `stateValCited`). `inspection_type` for a penalty stays the portal's `action`. The script does not run `recompute_publishable.py`. The Sunday workflow is unchanged until Blake says to point it at this script.

**Rejected:** Treating `alf-violations-data.pdf` or data.texas.gov CCL (child care) as the ALF inspection file. Keeping the May 2026 account id `001cv00000RpEjOAAV` as the join key. Calling the weekly job fixed because a local `.firecrawl/tulip*` folder is absent.

**Source:** Read-only SQL 2026-11-27 (547 memory-care homes, 1 with inspections, newest stored date 2023-02-16). Live Aura capture the same day. `docs/TX_DATA_SOURCES.md`.

---

## 2026-11-27 — Quality gate is report-only until GATE_ENFORCED

**Decided:** `src/lib/quality/gate.ts` is the only module that maps a raw license status to LICENSED / PROBATION / CLOSED / PENDING / OTHER, picks the approved headline sentence, and decides whether a home may be indexed. The city-hub listing predicates (`facilityListedOnHub`, `cityHubPageExists`, `facilityMarkedNoindex`, `listingHubMarkedNoindex`) live there too. `src/lib/seo/indexability.ts` re-exports them and does not decide. `GATE_ENFORCED` is false. While it is false, a publishable home is listed, a hub exists when at least one home is listed, and profile robots stay exactly as they are today. Profile robots, the sitemap, city-hub memory-care grouping, JSON-LD, and `EvidenceLabel` call the gate and then keep today's result. The profile `<title>` stays `buildFacilityTitle`: the citation hook, and `Licensed {license type}` from `listLicenseLabel` when there is no inspection outside Arizona and Washington. The gate does not write that title and does not add the words Memory Care. `mc_program_confirmed`, a directory listing, a name, or a chain never produce a headline. That is narrower than the live Washington display tier, which still treats an operator page as memory care. California has no §1569.627 disclosure column, so that Tier A sentence is not returned. Arizona has no separate memory-care designation: ADHS treats memory care as directed care, so `AZ_MC_SOURCE_AVAILABLE` stays false and those homes are Tier B.

**Sync clock:** `scrape_runs.completed_at` where `status = 'success'`, else `states.last_successful_scrape`. If both are missing, the 30-day freshness check passes and the report says so. `states.last_successful_scrape` is null for every live state except CA, CO, and FL, and CA's column lags `scrape_runs`.

**Rejected:** Turning the flag on in this change. Taking a live home off its city hub. Replacing the citation-hook title. Using "Memory Care" as a license fallback. Inventing a California disclosure column. Using `memory_care_disclosure_filed` as that disclosure. Treating Arizona Directed Care as a separate memory-care authorization. Editing `.github/workflows/validate.yml` (the new test is `npm run test:quality-gate`).

**This does not change** the title decisions below, or the city-hub listing decision. Small homes stay in their section. The flag does not remove them.

**Source:** Blake, wave 0 tasks 0.1 and 0.2. `scripts/gate_report.ts`.

---

## 2026-11-27 — No-inspection titles name the license, not memory care

**Decided:** When a profile has no inspections and it is not Arizona or a Washington non-memory-care home, the title is `{Name}, {City} — Licensed {license type}`. The type comes from `listLicenseLabel` (the chip already on city lists): Assisted Living, Residential Care Facility, Residential Care Facility for the Elderly, Personal Care, and the other chips that function already returns. The title does not add the words Memory Care. If those words are in the home's name, they stay because they are the name.

Arizona with no inspections stays `Directed Care Home`. Washington homes that are not memory care keep `Adult Family Home` or `Assisted Living`, plus `, Accepts Dementia` or `, Dementia Credential`.

**This supersedes** the sentence in the citation-hook entry that left the zero-inspection fallback as `Licensed Memory Care`.

**Source:** Blake, on PR 267, 2026-11-27.

---

## 2026-11-27 — Facility profile title is the citation hook again

**Decided:** The facility profile `<title>` is the citation hook from just before PR 265: `{Name}, {City} — {N} citations, inspected {Mon YYYY}`, with the same 70-character fallbacks and the same Washington suffix (`Adult Family Home` / `Assisted Living`, plus `, Accepts Dementia` or `, Dementia Credential` on the zero-inspection fallback). The year is the last inspection year. The name passed in is still the display name the page already used.

**This supersedes** the same-day inspection-record title (`Inspection Record & Citations ({Year})`) for the title only. The H1, the licensed-as line, the inspection summary, the evidence label, the FAQ, the JSON-LD identifier, nearby facilities, and the “Reviews & inspection record” heading stay as PR 265 shipped them.

**Source:** Blake, after merging PR 265.

---

## 2026-11-27 — City hubs list every publishable home, including small homes

**Decided:** A city hub lists every publishable home in that city, each in exactly one section. Homes of 6 beds or fewer go in a "Small homes" section (deck: licensed homes with 6 or fewer residents; first 24, then "Show all N"), unless a Washington tier chip already placed them in "Confirmed to accept residents with dementia" or "Homes with a dementia credential". Those stay in that section and keep the chip. Arizona homes of 7–10 beds are not called small homes; they join memory care or other licensed facilities. The headline, the state-hub city card, nearby-city counts, and the homepage city count all quote that listed set. A city hub exists only when that set has at least one home (`cityHubPageExists`). The state hub and the sitemap do not link a city below that bar. Pennsylvania still collapses same-name rows at the same ZIP before the number is quoted.

**Why:** 604 live Washington adult family homes and 369 live Arizona homes were publishable and on no hub. Mesa's page said 145 because the old listed set dropped 24 homes of 10 beds or fewer with no citations; the other 145 included 59 homes of 6 beds or fewer that already had an inspection. The Arizona state-hub card said 150 because the city query was not paged and PostgREST returned 1,000 of 1,923 rows.

**Rejected:** Putting 7–10 bed homes in the "6 or fewer" section. Rendering every non-small card (Tucson has 236). Changing `publishable`, `serves_memory_care`, or the dementia tier definition. Changing H1 wording. Moving a confirmed-accepts or credential home into Small homes.

**This supersedes** the 2026-11 "City hub listed set" entry below, which kept Arizona homes of 10 beds or fewer with no citations, and homes of 6 beds or fewer with no inspection, off the hub. It also supersedes the sitemap entry's line that hubs still require an inspection so Mesa stays at 145. It does not change the three Washington display labels.

**Source:** Blake, task 8, 2026-11-27. `facilityListedOnHub` in `src/lib/seo/indexability.ts`.

---

## 2026-11-27 — Facility profile title is the inspection-record template again

**Decided:** A facility profile title is `{Marketing Name}, {City}: Inspection Record & Citations ({Year})`, 70 characters or fewer. Year is the build or request year. When the line is too long, drop ` & Citations`, then ` (Year)`, then `Inspection Record`, leaving `{Name}, {City}`. Marketing name is `content.marketing_name` or `facilities.marketing_name` when one is stored, otherwise the formatted legal name. The H1 is that same name. Washington tier 2 still appends `, Accepts Dementia` or `, Dementia Credential` only when the chosen title still fits. The template does not add the words Memory Care.

**This supersedes** the same-day citation-hook title (`{Name}, {City} — {N} citations, inspected {Mon YYYY}`) and the older rule that the year in this title was the last inspection year. Hub titles, the reports title, `serves_memory_care`, and the tier definitions are unchanged. The reason for the earlier hook (name queries landing on `/inspections`) is still worth watching after this ships.

**Source:** Blake, task 13, 2026-11-27.

---

## 2026-11-27 — Three Washington display labels

**Decided:** Washington pages use three display levels, highest first. This does not change `serves_memory_care`, `publishable`, the sitemap, or `recompute_publishable.py`.

1. Memory care, unchanged.
2. Confirmed acceptance, no secured unit. Badge and chip: "Confirmed: accepts residents with dementia". Hub section: "Confirmed to accept residents with dementia (no secured unit)". Basis and FAQ stay the phone-call sentences. JSON-LD `Dementia care`: "Confirmed: accepts residents with dementia (no secured unit)". Title suffix: ", Accepts Dementia" when it fits.
3. Dementia credential, the adult family home specialty only. Badge and chip: "Dementia credential". Hub section: "Homes with a dementia credential (no secured unit)". The basis line stays the staff-training sentence. FAQ: "Does {name} have a dementia credential?" JSON-LD `Dementia care`: "Dementia credential (staff training; no secured unit)". Title suffix: ", Dementia Credential" when it fits. A credential page does not say the home accepts residents with dementia.

On a city hub the confirmed section is above the credential section. Both sit below memory care and above "Other licensed facilities".

**This supersedes** the same-day labels that called the specialty "Accepts residents with dementia".

**Source:** Blake, 2026-11-27, 9:53 AM PT.

---

## 2026-11-27 — Washington tier 2b can be stored

**Decided:** Migration `0087_mc_designation_accepts_dementia.sql` widens `facilities_mc_designation_type_check` so the column may be `accepts_dementia_no_secured_unit` as well as null, `Secure Dementia Care Unit`, and `Special Care`. The new value is display tier 2b. It is not memory care, not a secured unit, and not a `serves_memory_care` signal. Do not apply this migration from an agent session. Blake applies it after merge. Do not write the value onto Amber Hills or any other row from the app.

A Washington home that is not already memory care is tier 2b only when that value is set and `mc_program_quote` or `mc_review_notes` is non-empty.

- `mc_designation_type`: `accepts_dementia_no_secured_unit`
- `mc_program_quote`: the home's words, with the call date. Example: `We don't have a dementia unit. We're not a locked facility. We do have dementia residents. (2026-11-27)`
- `mc_review_notes`: the source. A phone call with the date and the staff member's first name, or the operator page URL for that address.

Pennsylvania readers keep using only `Secure Dementia Care Unit` and `Special Care`. `recompute_publishable.py` was not changed. Its `mc_designation_type IS NOT NULL` branch is `state_code = 'PA'` only, so a Washington 2b row does not flip `serves_memory_care`.

**This supersedes** the same-day sentence that said 2b could not be stored.

**Source:** Blake, 2026-11-27, after PR 263. Amber Hills Assisted Living, Prosser, license 0000002616.

---

## 2026-11-27 — Two display tiers for Washington dementia

**Decided:** Families are looking for a home that will take a relative who has dementia. A secured unit and a home that accepts those residents are different facts, so Washington pages use two display tiers. This does not change `serves_memory_care`, `publishable`, the sitemap, or `recompute_publishable.py`.

1. Memory care, unchanged from the same-day specialty decision: an assisted living facility with Memory Care Certified, a Specialized Dementia Care contract, or `mc_program_confirmed` plus `mc_program_source_url`; an adult family home only from that operator page.
2. "Accepts residents with dementia (no secured unit)" when the home is not tier 1 and it is an adult family home with `wa_dementia_specialty` true. Badge: "Accepts residents with dementia". Never call this memory care.

**Why:** Blake, 2026-11-27. Amber Hills Assisted Living in Prosser (license 0000002616) told him they have no dementia unit and are not a locked facility, but they do have residents with dementia. Homes like that should be findable as a second, honest tier. The adult family home specialty is the same kind of fact: staff are trained, and there is no secured unit.

**2b, not shipped:** The intended convention for a phone call or operator page that says the home accepts residents with dementia and has no secured unit is `mc_designation_type = 'accepts_dementia_no_secured_unit'` plus a non-empty `mc_program_quote` or `mc_review_notes` that records the source. Do not write that value. Migration 0044 checks the column to null, `Secure Dementia Care Unit`, or `Special Care` only. A migration is required before 2b can be stored. No row was updated in this change, including Amber Hills.

**This supersedes** the same-day sentence that said the specialty is not a badge, chip, or FAQ. It is still not memory care, and it is still not an eligibility signal.

**Source:** Blake, 2026-11-27. `dementiaAcceptanceTier` in `src/lib/facility/memoryCareBasis.ts`.

---

## 2026-11-27 — WA dementia specialty is raw DSHS data, not memory care

**Decided:** `facilities.wa_dementia_specialty` stays on the row as the ArcGIS `Speciality` / `SpecialityCode=SPDE` value. It is not a badge, chip, FAQ, JSON-LD claim, content-prompt fact, or `serves_memory_care` signal. It is a staff-training credential (RCW 70.128.230(5), WAC 388-112A-0490) held by about 98.5% of operating adult family homes.

A Washington home counts as memory care only when:
- Assisted living: `wa_memory_care_certified`, or a Specialized Dementia Care contract (`wa_dementia_care_contract` / `wa_earc_sdc_contracted` / `wa_contract_types`), or `mc_program_confirmed` with `mc_program_source_url` (the operator's own page for that address).
- Adult family home: only `mc_program_confirmed` with `mc_program_source_url`. DSHS does not certify AFHs for memory care.

Published AFHs that were listed from the specialty stay listed. Do not flip `serves_memory_care` off for that October 2026 batch, and do not unpublish them. The page says DSHS does not certify adult family homes for memory care and StarlynnCare has not confirmed a program at the address.

**Rejected:** Treating the specialty as one of three OR signals. Reverting the column to null (Sunday's geo ingest would stamp it again). A neutral "state records" line at 98.5% prevalence.

**This supersedes** the 2026-05 "OR of three signals" entry and the 2026-11 city-hub line that labeled an AFH from the specialty.

**Source:** Owner, 2026-11-27. `src/lib/facility/memoryCareBasis.ts`, `scrapers/recompute_publishable.py`.

---

## 2026-11 — Summary refetch must overwrite; last-inspection date is one value

**Decided:** `summarize_inspections.py --refetch` overwrites `narrative_summary` for the selected rows. The write used to keep `AND narrative_summary IS NULL`, so a 99-inspection refetch saved nothing. Do not generate a summary when source text is empty. A post-check refuses a summary that claims no deficiencies / in compliance / unspecified findings when the inspection has deficiency rows or the source cites a rule (Fields 2669 June 2025, Avamere 2460 May 2025). Count existing mismatches with `scripts/count_summary_deficiency_mismatches.py` (read-only).

On a facility page, intro, header, quick facts, meta, and FAQ use `latestVisit` (inspection rows plus WA PDF month from `wa_latest_posted_report`). Month-only dates use `formatRecordDate(..., "month")` ("June 2026"), not `shortMonthYear` of an older inspections row.

**Rejected:** Leaving `--refetch` as a no-op write. Letting intro keep `inspections[0]` while the header uses the PDF month.

**Source:** Manual refetch run 45949879362; Ciel Kennewick 2448 / South Hill Village 2480.

---

## 2026-11 — Manual summary refetch is dispatch-only and ID-gated

**Decided:** Re-running `summarize_inspections.py --refetch` for named homes is a `workflow_dispatch` job (`.github/workflows/refetch-inspection-summaries.yml`). No schedule, no push/PR trigger. `facility_ids` is required; an empty list fails before the script runs, because `--refetch` without `--facility-id` would rewrite the whole state. Secrets are the same as weekly ingest (`DATABASE_URL`, `ANTHROPIC_API_KEY`).

**Rejected:** Scheduling it. Letting a blank ID list fall through to a statewide refetch.

**Source:** Owner, after PR #256.

---

## 2026-11 — WA display: licensed city, PDF dates, name is not MC evidence, successor licenses

**Decided:** Washington facility pages print the DSHS licensed/mailing city in the address line and JSON-LD `PostalAddress.addressLocality`. Census neighborhood (Parkland, Fairwood, South Hill) stays on the URL/`city_slug` and as a secondary chip. This is an exception to the 2026-05 “URL, body, and JSON-LD city must agree” line: families need the licensed city; Search Console URLs stay on the Census slug. Two Census Fairwoods (King 98058 vs Spokane 99218) list on their DSHS city hub; URLs keep `city_slug=fairwood`.

Last inspection on a WA profile is `max(inspections.inspection_date)` plus, when that table is empty, `wa_latest_posted_report` (migration 0085) so a PDF in `wa_pdf_inventory` is not shown as “—”. Month-only DSHS dates (`raw_data.washington` + day 01, or `posted_month`) print as “April 2026”, not “April 1, 2026”.

A facility name containing “Memory Care” is never memory-care evidence. `recompute_publishable.py` excludes `mc_signal_explicit_name` for WA. When `serves_memory_care` is false the profile must not say “basis not yet recorded”, ask “Does … provide memory care?”, or rank the home among “Washington memory care facilities”. WA publishable may stay true for a home already listed after DSHS shows no dementia flag; new inserts still start unpublished.

Inspection summaries must not mention a Specialized Dementia Care contract the home does not hold. The WA summarizer prompt now takes a yes/no contract field; a post-check strips leftover SDC sentences. Existing bad summaries: `inspections.narrative_summary ILIKE '%Specialized Dementia Care%' OR ILIKE '%SDC contract%'` joined to facilities where `wa_dementia_care_contract` is not true and `wa_contract_types` has no dementia/SDC label (Fields Spokane Valley 2669 is the example). Re-run `summarize_inspections.py --state WA --refetch --facility-id …` after this lands; do not rewrite rows from the app.

When DSHS reissues a license for the same campus (same street/phone/beds), `wa_geo_directory_ingest.py` flags the new number onto `wa_license_successor_flags` (0086), `scrapers/out/wa_license_successor_review.jsonl`, and `mc_review_notes` on the old row. It does not insert a duplicate and does not delete or merge existing rows (licenses 2799/2800/2801 vs 2037/1947/2141). If a live row is later renumbered in place (slug still ends with 2141/2037/1947, `license_number` is 2801/2799/2800), the profile keeps that URL and adds a **Previous license** DSHS Forms link so families can still open reports filed under the old number. The current license remains the State record / LIC# target.

CMS A–L grids render only when `scopeSeverityScale` is set (`cms` / `cdphe`). Operator `facilities.website` renders in the hero. AFH dementia specialty is ArcGIS `Speciality` / `SpecialityCode=SPDE`, not the ASP.NET specialty stamp. That column is raw DSHS data only. It is not memory-care evidence. See the 2026-11-27 entry.

**Rejected:** Changing slugs or routes. Treating a name as a WA memory-care signal. Auto-merging successor licenses. Applying 0084 from an agent session. Showing “no DSHS reports posted” when a PDF month exists.

**Source:** Town-by-town WA DSHS audit, 2026-11-27.

---

## 2026-11 — Sunday scan: sparse PA/UT blocks warn; WA is incremental

**Decided:** Pennsylvania and Utah still retry a blocked page or a 500 (three backoffs, PA retries the blocked set once more). The Sunday job fails only when the source is substantially broken: nothing stored, or more than 20% of attempted pages/API calls stayed failed. A handful of GitHub-runner 403s or one Utah 500 is a warning on the admin email, not a red matrix cell. Family alerts can go out for the homes that did ingest.

Washington weekly no longer re-geocodes the whole roster, no longer re-summarizes every inspection (`--rescore` / `--refetch`), and skips compliance re-reads when this scan added no new PDF for a home that already has a flag. AFH forms pages run 4 workers at 0.4s delay. Physical city geocodes only facilities created in the last 14 days.

Per-state `timeout-minutes` cap each matrix job so a hang cannot burn six hours. `workflow_dispatch` `state` accepts a comma list; `sample` limits WA for proof runs.

**Why:** Four straight Sundays (Nov 1–22) went red because 7/363 PA pages 403'd and 1/119 UT API calls failed after one retry, while the rest of those scrapes stored data. WA succeeded in 5.5–6 hours: 6,429 AFHs at 1 req/s (~2h25m), Census geocoding every WA home (~38m, cache not on the runner), compliance re-download of 1,040 homes (~55m), and Claude `--refetch` of 3,335 inspections (~85m) after 58 new PDFs.

**This updates** the 2026-10 quality-gates line that said a Pennsylvania 403 or Utah 500 after one retry fails the scan. Fail-loud stays for a downed portal.

**Rejected:** Treating those 403/500s as a changed URL. Fetching FacilityReports from GitHub. Raising `max-parallel` (Supabase pool_size=15). Caching `.firecrawl/wa-pdfs` on Actions (size unknown, compliance skip is enough).

**Source:** Runs `41316847867`, `42490606983`, `43727623295`, `45039897772`.

---

## 2026-11 — CA FacilityReports stay pending until the PDF is stored

**Decided:** The Mac watch (`com.starlynncare.ca-watch`) still uses the statewide CDSS file as the change detector, but a matching bulk fingerprint is not enough to skip `FacilityReports`. A home stays in the deep queue, and its snapshot stays `pending`, while any bulk **Last Visit Date** / **All Visit Dates** is newer than both stored inspection dates and `REPORTARRAY` dates. Skip a listed Lotus id only when an `inspections` row exists (`report_key` in `raw_data`, or date + type + `complaint_id`). The snapshot inventory stores only ingested keys plus explicit `no_document` 404s. Same-day complaints get `source_event_id` = Lotus id, and migration `0084_inspections_unkeyed_complaint.sql` widens `inspections_facility_date_type_agency_unkeyed` with `complaint_id`. GitHub Actions must not fetch `FacilityReports`; TLS failures are errors, not “no new reports.”

**Why:** 317 posted reports across 211 published CA homes were missing. CDSS often writes the visit date on the bulk file before the PDF is on the index, and the watch then marked the home fully reconciled. A later-posted PDF never ran. Index keys were also written onto the snapshot before the row existed, so the pending path logged “index has no new report id” and never retried. Two complaints on the same day hit the unkeyed unique index. GitHub TLS/timeouts looked like a quiet week.

**Rejected:** Treating a bulk fingerprint match as “no new reports.” Skipping by snapshot `previous_keys` without an inspections row. Fetching `FacilityReports` from GitHub Actions (`cdss-weekly-ingest.yml` / Orange County watch). Applying migration 0084 from an agent session.

**This updates** the 2026-10 “bulk-first report reconciliation” entry: fingerprint change is no longer the only deep-check trigger.

**Source:** Hand backfill 2026-11-26; `scrapers/ccld_citations_ingest.py`; `scripts/test_ccld_citations_ingest.py`; `supabase/migrations/0084_inspections_unkeyed_complaint.sql`.

---

## 2026-11 — City hub is canonical over /facilities; profile titles use citation hooks; Venmo gone

**Decided:** Unfiltered `/{state}/{city}/facilities` **308-redirects to the city hub**. Search Console (28 days ending 2026-11-24) showed both URLs returning 200 and splitting impressions (San Diego browse 379 vs hub 43; Chicago 347 vs 8; LA 234 vs 0). The hub already lists every home A to Z (`#all-homes`). Filtered browse (`?q=`, `?page=2`, `?homes=small`) stays live, noindex, self-canonical, so search/pagination remain usable. Hub "Browse all N facilities" jumps to `#all-homes`; a search form on the hub posts to `/facilities?q=`. State-wide `/{state}/facilities` is unchanged.

**Facility titles:** `{Name}, {City} — {N} citations, inspected {Mon YYYY}` so name searches click. This **replaces** the 2026-11 `{Name}, {City}: Inspection Record & Citations ({Year})` pattern, which tied the profile to its `/inspections` subpage (name queries were landing on reports). Reports titles are now `{Name}, {City}: Full {ST} inspection reports`. Sourced `content.marketing_name` / `name_aliases` appear in the title (display name), H1 "also known as / also listed as", and photo alt. Never invent aliases.

**Venmo:** The post-email `SupportAsk` donation UI, QR, and `support_click` event are removed. No donation code in `src/` or `public/`.

**Rejected:** Canonical-only (Google was already ignoring the browse-to-hub canonical). Redirecting filtered `/facilities` URLs. Canonicalizing `/inspections` onto the profile (those pages earn 2.75% CTR). Applying marketing-name columns.

**Source:** GSC 2026-10-28–2026-11-24; engagement PR. `src/lib/seo/cityBrowse.ts`, `src/lib/seo/meta.ts`.

---

## 2026-11 — City hub listed set includes large homes with no inspections; state-aware findings copy

**Decided:** The city-hub listed set (`facilityListedOnHub` / `homesForCityIndex`) is the only count a city page may quote (headline, stats, A–Z, ItemList `numberOfItems`, nearby-hub counts). Arizona homes of 10 beds or fewer with no citations stay off it. Homes of 6 beds or fewer with no inspection row stay off it (Washington AFHs). A newly licensed home with **no inspections yet and more than 6 beds** is listed, with a "no inspections on file yet" card/A–Z state — Vista del Sol in San Diego (150 beds, license 374605041). **This contradicts the 2026-11 sitemap entry below**, which said city hubs still require an inspection on file so Mesa does not jump from 145 to 169. Mesa is unchanged because the Arizona small-no-citation rule still applies. Do not merge a closed prior license at the same address into the new row; show it as "previous license at this address" on the profile.

**State-aware boilerplate:** Findings source/note, FAQ `getStateStrings`, list-section headings, and "serious" stats are keyed by state. California Type-A/Type-B and CDSS language is CA-only. Minnesota = MDH ch. 144G, substantiated findings / correction orders; ALDC vs AL is labeled, and only `mn_dementia_care_licensed` counts as licensed memory care. Missouri = DHSS 19 CSR 30, Class I/II/III; stored severity numbers are inverted and are not used as "serious" (Class I only, from `class`). Oregon = DHS LTC Licensing, Memory Care Endorsement, RCF/ALF/NF from `license_type`; citations have no class/severity so the page must not print "serious citations = 0". A 12-month citation trend needs at least 8 inspections in the window (`TREND_MIN_INSPECTIONS_12M`); Kansas City had 5 (newest 2026-03-10) and a 135 → 100 → 17 "Improving" line that was an ingest gap.

**Display:** Prefer `license_type` / `mo_level_of_care` over California-shaped `care_category` for list chips. Format inverted/trailing articles at display (`GARDENS AT BARRY ROAD, THE`, `Madison Senior Living the`). Use `marketing_name` from `content` when set. Last-updated on a city hub is `max(newest listed inspection, facilities.updated_at)`. Skip published `hub_content` bodies on city hubs — those HTML rows hardcode counts that drift.

**Rejected:** Merging Vista del Sol with Stellar Care. Publishing Gardens at Barry Road / St Andrews Memory Care / Morningstar Memory Care from the app. Backfilling county. Deduping Marquis Centennial. Writing a Missouri severity mapping. Hand-typing spec statistics into copy.

**Source:** City specs for San Diego, St. Paul, Kansas City, Portland; Blake review 2026-11-26. `src/lib/seo/indexability.ts`, `src/lib/city-hub/findings.ts`, `src/lib/city-hub/licenseLabel.ts`.

---

## 2026-11 — Sitemap is every publishable profile; IJ is CMS-only; CA 87705 is a memory-care basis

**Decided:** The facility sitemap is every `publishable` profile. An inner join on inspections had dropped 613 Washington adult family homes with no inspection row, and the Arizona small-home filter had dropped 369 Directed Care homes with no citations. City hubs still use `facilityListedOnHub` (inspection on file; Arizona ≤10 beds with no citations stay off the lede) so Mesa does not jump from 145 to 169. Pages are not noindexed for thinness. Hub copy continues to quote the listed count, not the sitemap count.

**Immediate Jeopardy:** Display reserves that phrase for CMS J/K/L (or an F-tag with the stored flag). California Type A/B, Pennsylvania 55 Pa Code (including substantiated abuse stored as IJ), and Arizona A.A.C. findings use the state's own words. The extra "Immediate jeopardy" span on every `immediate_jeopardy=true` row is gone.

**Memory-care basis:** `ca_memory_care_designation_basis` is still not a live column. The mapper now also reads 87705/87706 on deficiency code/text (56 publishable CA homes had the citation on a deficiency but no disclosure-source string; 3 of those in Sacramento) and, for California only, `memory_care_disclosure_filed`. A Caring.com/APFM listing or a name match is still not a state file. Sixteen Sacramento publishable homes remain unrecorded because they have `serves_memory_care` from directory signals and no CDSS 87705 or disclosure.

**License status:** The hero prints the regulator string, including Probationary license and Closed, when that column is on the row. All currently publishable rows are `LICENSED`. Display only; no migration.

**Rejected:** Applying a migration. Treating `serves_memory_care` as a CDSS basis. Rewriting stored PA deficiency rows.

**Source:** Display audit, 2026-11-26. `src/lib/sitemap/buildSitemapEntries.ts`, `src/lib/states/cmsImmediateJeopardy.ts`, `src/lib/facility/memoryCareBasis.ts`, `src/lib/facility/licenseStatus.ts`.

---

## 2026-11 — Confirm form for outreach: listing facts, pending Level 2, signed token

**Decided:** `/{state}/{city}/{home}/confirm` is the form we email every home. The top of the form is “What we show today”: licensed name, marketing name, street/city/ZIP, displayed phone (`phone_override ?? phone`), website, beds, license number, and the memory-care label, each with Correct / Needs a fix plus a correction field, and an “Everything above is correct” shortcut. Existing questions (memory care yes/no, wandering, price, Medicaid, overnight staff, move-out), consent, honeypot and rate limit stay. Extra memory-care questions — secured/locked area at this address, program name, link to the home’s own page — store on the pending `facility_direct_responses` row (`mc_secured`, `mc_program_name`, `mc_program_url`). They never write `facilities.mc_program_confirmed`. A person reviews them before Level 2.

Outreach emails use a signed per-facility token (`?t=`), minted by `scripts/generate_home_outreach_links.ts` with `HOME_OUTREACH_SECRET`. The row records `outreach_token_valid` and `email_domain_matches` (work email vs facility website host) for reviewer trust. Status stays `pending`. Profile “Is this listing wrong?” area links to `/confirm` as “Manage or confirm this listing” for operators.

**Rejected:** Auto-publishing Level 2 from the form. Unique-per-send tokens stored in the database (HMAC of facility id is unique per home and does not need a table). Applying migration 0079 in this change.

**Source:** Operator outreach brief, 2026-11-26.

---

## 2026-11 — City hub template, Directed Care vs memory care, PA IJ display

**Decided:** City hubs share one template (`src/lib/city-hub/*` + the `[state]/[city]` page). Title, H1, meta, answer box, glance stats, FAQ, and JSON-LD all quote the **listed** count (`homesForCityIndex` / sitemap), never publishable. Nearby-city links show that same listed count.

**Arizona:** published homes are Directed Care. HB2764 (Laws 2024, Ch. 100 / A.R.S. § 36-405.03) told ADHS to write memory-care standards for Directed Care homes; it did not create a separate Memory Care subclass. A.A.C. R9-10-816 (eff. June 30, 2025) attaches those duties. Two-level badge (Blake, 2026-11-26): Level 1 on every Directed Care home — “State-authorized for memory care: licensed for Directed Care (A.A.C. R9-10-816).” Level 2 only when `mc_program_confirmed` is true (migration 0078, not applied in this change) — “Memory care program confirmed,” from the operator’s own page for that address or a recorded phone confirmation. Level 2 does not change publishable / listed / sitemap. `az_mc_subclass` is an unused column, not a license type. `memoryCareBasis.kind` is `memory-care` for AZ Directed Care, WA Memory Care Certified or a Specialized Dementia Care contract or an operator page for that address, OR endorsement, CA dementia-care plan, … The WA AFH dementia specialty is not a basis.

**Washington:** an assisted living facility is memory care when DSHS lists Memory Care Certified status or a Specialized Dementia Care contract, or the operator's own page for that address describes a program. An adult family home counts only from that operator page. The dementia specialty is raw DSHS training data and never a label. Other listed homes stay visible with neutral wording. Do not unpublish from the app.

**PA Immediate Jeopardy:** 55 Pa Code Ch 2600/2800 does not use CMS IJ. The PDF prompt offered IJ as a bucket, so abuse/neglect rows were stored with that label. Display remaps 55 Pa Code IJ to “Substantiated Abuse” or “Serious finding”; “Immediate Jeopardy (CMS)” prints only on an F-tag.

**Pittsburgh municipalities:** Mt. Lebanon (ZIP 15228 / name) and Bethel Park (name or ZIP 15102) are shown on their own city hubs at display time. Duplicate legal names collapse to the richer listed row. No DB writes.

**Rejected:** Five one-off city pages. Hardcoded Mesa 169 / Tacoma 39. Inventing “Class Act” / “Legacy House of Mesa” aliases. Treating Directed Care as if it were not authorized for memory care services. Inventing an HB2764 Memory Care subclass that facilities apply for separately.

**Source:** City specs for Mesa, Chandler, Tucson, Tacoma, Pittsburgh; accuracy overrides 2026-11-26.

---

## 2026-11 — Live research counts, derived last inspection, display-layer county

**Decided:** California research pages that state how many homes or deficiencies we publish now load those numbers from the database (`loadCaResearchCorpus`). The May 2026 papers (cost vs quality, geographic equity, seasonality, repeat-citations) stay dated as a frozen 484-home study and are not rewritten as if they were rerun. `/data` state counts walk facility IDs in chunks; one nested PostgREST failure no longer blanks the table.

**Last inspection:** `facilities.last_inspection_date` is stale except MN. Public pages, lookup, the facilities API, and CSV export derive `max(inspection_date)` from inspection rows and drop future-dated visits (WA Aegis Living Kirkland, stored as 2026-12-01). No column backfill in this change.

**Oregon:** the site reads `mce_endorsed`, never `or_memory_care_endorsed`.

**PA county:** display uses `county ?? wa_county` and maps `Northumberlnd` → Northumberland. Copying `wa_county` into `county` for 73 PA homes is a migration for Blake, not a site write.

**Citation copy:** a profile count is the last 3 years plus the regulator; a list/hub count is all years on file plus the regulator.

**Rejected:** Writing last-inspection dates or PA counties from the Next app. Treating 716 as the N for r = 0.27.

**Source:** Read-only data audit, 2026-11-26.

---

## 2026-11 — One coverage object, listed city counts, inspection-record titles, DBA hook unfilled

**Decided:** `classifyCoverage()` in `src/lib/coverage.ts` is the only live-vs-pilot split. A state is live at 100+ publishable homes, otherwise pilot. Homepage hero, FAQ, stats label, and JSON-LD description all read it. Texas stays on the states grid as a pilot.

**City counts:** A city page's stated count is `homesForCityIndex` (the same set as the A–Z list and the facility sitemap), not every publishable row. Mesa was 169 publishable / 145 listed because Arizona homes of 10 beds or fewer with no citations are noindex. Homepage top-city counts use that listed rule too. The national facility total stays publishable (the indexed set). Inspection card counts every parsed report, including unpublished homes.

**Titles:** Facility `<title>` and the 40–60 word hero answer use `{Name}, {City}: Inspection Record & Citations ({Year})` with the last inspection year. This conflicts with the 2026-11 rule that every profile title said "Costs". Costs stay on the page and in the description. H1 is legal name + city; a sourced marketing name is "Also known as".

**DBA / marketing names:** Do not invent aliases. `facilities.content.marketing_name` / `name_aliases` is the deploy-safe read. Migration `0079_facility_marketing_names.sql` (renumbered from a duplicate 0077) adds real columns — **do not apply until Blake approves**. "Legacy House of Mesa" is not stored; the legal name is Legacy Retirement Residence.

**Rejected:** Hardcoding 11 states in the FAQ. Counting publishable homes in the city lede. Putting every regulator acronym in the first stat card.

**Source:** Accuracy / SEO hardening, 2026-11-26.

---


## 2026-11 — Homes answer through /confirm; answers wait for review, and photo permission is its own tick

**Decided:** `/{state}/{city}/{home}/confirm` (noindex, nofollow, linked from each profile as "Run this home?") asks the six questions: memory care, wanders or becomes agitated, private-pay range, Medicaid, staff awake overnight with the resident count, and what would lead the home to ask a resident to move out (six tick boxes plus a 400-character note). It posts to `/api/home-response`, which stores a `facility_direct_responses` row as `status = 'pending'` (migrations 0077 and 0078). The public RPC returns only `published` rows, so nothing shows until someone has checked that the sender's address matches the home's own website and sets `status = 'published'` (SQL for now; the admin alert email from `recordSubmission` type `home_response` is the prompt). Two separate boxes: "authorized to answer, show these answers" (required) and "use photos, logo and a short description from the home's own site and social pages, credited" (optional), plus an optional photo-gallery link. `consent_version` records which wording was shown (`HOME_CONSENT_VERSION` in `src/lib/facility/homeResponse.ts`); change the wording, bump the version. Openings are not on the form.

**Why:** The two added questions are things the inspection record cannot say, and each home's answer to the move-out question is different, which gives that profile text no other profile has. Email and phone reach only some homes (2,723 of 5,571 are 10 beds or fewer, and 1 of 20 small homes tested had a website), so the form is the one place any channel can send a home.

**Not yet:** `photo_permission` and `photo_link` are recorded and nothing uses them. Photos still come from the existing sources and the `mailto:` "operator? submit a photo" link. A person decides which photos to use, from the home's own pages, when the box is ticked. The consent wording has not had a lawyer's review.

**Rejected:** Publishing on submit (anyone could change another home's profile). Uploading photos through the form (needs storage, size limits and image checks for a pilot of 50). Showing the respondent's name or email.

---

## 2026-11 — A home's direct answers are stored apart and shown as "Home-confirmed", never as checked fact

**Decided:** What a home tells us by email or phone goes in `facility_direct_responses` (migration 0076), one row per response: memory care yes/no, wanders or agitated (yes, yes after assessment, no), private-pay low and high, Medicaid yes/no and program, an `openings_note`, and a free `note` for how it was checked. The table is closed to the public API; the profile reads one row through `facility_home_response()`, which returns only the printed columns. `FacilityHomeReported` renders nothing until a home has answered. When it has, a "Home-confirmed · {date}" chip and a card say the answers came from the home by email or phone and that neither the state nor StarlynnCare checked them. Openings are stored and never printed. These answers do not change `serves_memory_care`, `care_category`, the cost bands or the schema.org output. First row: Casa Del Rey (AL12182H), reply of 2026-11-24 (date is the screenshot date; correct it if the email was sent earlier). The cost section no longer says "No price is listed for this home" outright; it says none is listed in the directories we read, so it cannot contradict the card above it.

**Why:** The calling and email pilot will produce the same four answers for many homes. A shared table lets both channels fill the same card. "Confirmed" with a check mark reads as StarlynnCare verified it, so the chip names the home as the source and the card says it was not checked.

**Rejected:** Writing the answers into `facilities` (state refreshes would overwrite them, and they are not regulator data). Printing the vacancy. Mixing the home's price range into the Genworth or Caring.com band. Letting a home's "yes" to memory care change how we classify or rank it.

**Open:** No admin screen; rows are inserted by SQL. Rows from other homes' replies need the same check as Casa Del Rey: sender domain matches the home's own site.

## 2026-11 — A phone number a home gave us lives in `phone_override`, which no ingest writes

**Decided:** `facilities.phone_override` (migration 0075, with `phone_override_note`) is shown instead of `facilities.phone`. `fetchFacility` in `loadFacilityProfile.ts` swaps it in, so the hero, quick facts, call links and the schema `telephone` all follow. Set it only when the operator wrote to us and the number matches the home's own website; record who, when and how it was checked in `phone_override_note`. First use: Casa Del Rey (AL12182H, Peoria AZ), `(602) 881-4039`, 2026-11-22. ADHS still lists `(623)266-4936`.

**Why:** `scrapers/az_adhs_directory_ingest.py` rewrites `phone` from the ADHS directory on every run (`phone = EXCLUDED.phone`), and the ADHS layer for this home carries a 2025-02 run date. A correction typed into `phone` is lost on the next refresh.

**Rejected:** Editing `phone` in place. Publishing the second number in the email, `(623) 266-4934`: it is one digit from the ADHS number and is not on the home's site. Overriding `website` in the same change (not asked for; the home's site is `casadelreyaz.com` if we want it later).

**Open:** Other states' ingests write `phone` the same way; the override works for any state. There is no admin screen: set it with SQL and write the note.

---

## 2026-11 — Full-report pages link to the profile and its neighbours; city pages list the newest cited visits

**Decided:** `/{state}/{city}/{home}/inspections` ends with a card that opens the profile and the same 12-nearest "Other memory care options nearby" rail the profile uses (`RelatedFacilities`). A city page (not a county page) shows `RecentInspectionReports`: up to 8 homes ordered by the date of their newest visit that cited something in the last three years, each with the finding count at that visit, a link to the profile and a link to the full report. It is computed from the inspection and deficiency rows the page already loads, with the same three-year test as `facilities_with_recent_findings`, so it lists exactly the homes whose `/inspections` page is in the sitemap (checked on Aurora, CO: 4 homes in the block, 4 `/inspections` URLs in the sitemap, Chelsea Place excluded).

**Why:** The URL Inspection sample on 2026-11-22 showed 650 of 650 `/inspections` pages indexed and only 36% of profiles. An indexed page that links to unindexed profiles is the cheapest way to hand Google a route to them; a page that already has impressions should not be a dead end.

**Rejected:** A new RPC for the city block (the data is already on the page). Listing every cited home (the A-to-Z index below it already links every home). Showing the block on county pages.

**Check:** Re-run the sample about 2026-11-29 and compare profile indexing for homes whose neighbours' `/inspections` pages link to them.

---

## 2026-11 — Facility sitemaps are split by state, and a template change sets a floor on `lastmod`

**Decided:** `/sitemap.xml` lists one facility file per state, `/sitemap-facilities-{state}.xml`, served by `src/app/sitemap-facilities/[state]/route.ts` through a rewrite in `next.config.ts`. Search Console's sitemap filter then shows indexed and not-indexed counts per state, under the 1,000-row export cap. `/sitemap-facilities.xml` still works but is no longer in the index. A profile or `/inspections` URL gets `lastmod` of its own `updated_at` or 2026-11-17 (the profile redesign), whichever is later. A city or county hub uses 2026-11-19 (other-city block). The dates are in `TEMPLATE_CHANGED` in `buildSitemapEntries.ts`; add one only when a template change shows on every page of that type.

**Why:** URL Inspection API on 1,922 URLs (2026-11-22, service account `btj212@starlynncare.iam.gserviceaccount.com`): all 650 `/inspections` pages indexed; profiles 36% indexed, 43% crawled and declined; 325 of about 330 profiles last crawled before October were declined, and 305 of about 355 crawled in October or November were indexed. Rows last ingested in spring still printed the redesigned page, but their sitemap date said June, so Google had no reason to come back.

**Not contradicted:** the 2026-10 rule that `lastmod` is a real content date, never the generation day. Release dates are real content dates. Do not raise a floor to today to force a crawl.

**Rejected:** Stamping every URL with the build date. One mixed file per state (would pass 50,000 URLs only if the state were far larger, but loses the per-type view). Re-submitting the old file name.

**Check again:** Rerun the URL Inspection sample about 2026-11-29. If profiles that were re-crawled after the floor are still declined, the next lever is unique content per home, not dates. The key is at `~/.config/starlynncare/gsc-key.json`, outside the repo. Missouri rows have `updated_at` of 2026-11-22 for 490 of 492 homes; find out what touched them.

---

## 2026-11 — Every guide offers a next step; analytics runs on the production host only

**Decided:** `GuideFacilityModule` sits under the byline on the 38 guide pages (not the profiles). State guides in a state with a how-to-check page get the lookup box; other state guides link to `/{state}/facilities`; national guides show a state picker. Reason: 88% of guide visitors (450 of 513) left without opening a home.

**Analytics found while doing this:** the live instrument is Microsoft Clarity (`clarityEvents.ts`). The `gtag` helpers in `gtagEvents.ts` fire into nothing because no gtag script is loaded, so the plan's "add events through `gtagEvents.ts`" was changed to Clarity. New Clarity events: `checklist_submit`, `inspection_alert_signup`, `contract_tool_start`; `shortlist_add` already existed. The Ahrefs analytics script loaded on every host and on `/admin` (about 31% of its pageviews); it now loads only on `www.starlynncare.com` and never under `/admin`, and Clarity skips `/admin` too.

**Rejected:** loading gtag now (a second tracker with no owner); changing the Vercel firewall from code (dashboard change, handed to Blake as a checklist).
---

## 2026-11 — One rank phrase; stored tour-question counts are replaced with live ones

**Decided:** `peerRankPhrase` (`src/lib/seo/rankPhrase.ts`) is the only place that turns a composite percentile into "top N%" or "bottom N%". A home at the 38th percentile is "bottom 38%" everywhere (mobile badge, FAQ, JSON-LD, snippet), never "Top 62%". A sub-metric claim always names its metric ("bottom 6% on citation frequency"). Alamo Care Home showed "bottom 6%", "Top 62%" and "bottom 38%" at once; the "Top 62%" badge was the bug.

**Also:** stored AI tour questions carried the citation count from generation time ("has 6 serious citations"), while the page showed 8 Type A. 640 of 1,440 homes with stored questions embed a count. `freshenTourQuestions` swaps in the live serious or deficiency count at render and drops the question when the live count is zero. The stored text in `facilities.content` is untouched.

**Labelled, not changed:** Aurora's "5.2 citations/facility" is the 36-month average from `region_hub_stats`; the home cards count all citations on file. The row now says "last 36 months" and says the cards count all citations on file.

**Rejected:** rewriting `facilities.content.tour_questions` in the database (would drift again at the next ingest).

Source: DataForSEO / Ahrefs brief, 2026-11-18. Checked 31 live profiles across 10 states: 0 rank or count mismatches after the change.
---

## 2026-11 — City browse pages canonical to the city page; other-city links on every city page

**Decided:** `/{state}/{city}/facilities` (unfiltered) names `/{state}/{city}` as canonical and is not in the sitemap; the city page already lists every home A to Z, so the browse page was a duplicate (148 pages, 5,759 impressions, 2 clicks). The page stays for visitors and for the nav "Browse facilities" CTA; filtered and paged views stay `noindex,follow` under their own URL. Cities outside a seeded county (Colorado, Arizona, most states) now link to the state's 12 largest other cities (`loadStateCityCounts`, one-hour in-memory cache; Arizona homes of 10 beds or fewer are skipped because they are noindex without citations).

**Fixed alongside:** the Medi-Cal guide linked `/california/san-francisco-county` (real hub is `/california/san-francisco`) and two hubs with no published homes (San Bernardino, Fresno), all 404. Those two links were removed, not redirected; add them back when homes are published there.

**Rejected:** noindex on the browse pages (loses the page as a search surface); redirecting them to the city page (breaks the CTA and search box).

Source: DataForSEO / Ahrefs brief, 2026-11-18.

---

## 2026-11 — Listed prices are published as bands, from Caring.com and SeniorAdvisor

**Decided:** Homes show a price band from prices listed by Caring.com and SeniorAdvisor, read by `scrapers/cost_fetch.py` with plain HTTP (robots.txt checked, one request every 2.5 s, address and house number confirmed on each page). A band is at least $1,000 wide, sits on a $500 grid, and never has a read figure as an edge, so no site's exact number is printed. It is deterministic: the same input gives the same band. Memory care and assisted living are never mixed. A price counts as memory care only when the page labels it so. A home with only an assisted living price says so and says memory care is usually higher. A home with no price shows the state range with its Genworth source. A city range appears when 5 or more homes list a memory care price (the middle half of them), else the state range. Every profile title says "Costs".

**Rejected:** Showing the price moved by a random amount within $1,000. A shifted number shown as a home's price is invented data on a page families use to decide. The band keeps the "not the exact figure" goal and stays true. Reading A Place for Mom for now (on hold, Blake 2026-11-16): its real prices are hidden in the page behind a lead form, and its compare table also carries neighbouring homes' prices. Seniorly is now CareScout with about 1,200 provider pages, so it is not read. Using Firecrawl's model extract: it took a neighbour's price from the compare table and hit the rate limit on 18 of 20 homes.

**Reverses:** "Generic competitor-derived ranges = fluff = do not publish" (the cost data plane gate). Source: Blake's instruction on 2026-11-16 to take simple price data points from A Place for Mom and other sites, with Genworth as the backstop.

**Source:** `pilot_pricing_sources` rows with `raw_extract.care_basis` (read through `facility_costs`, migration 0074). Older Firecrawl pilot rows stay out.
---

## 2026-11 — The seven how-to-check pages are search pages named for what people type

**Decided:** Each how-to-check page opens with a search box (`FacilityLookupBox`) that calls `/api/facilities/{state}/lookup`, then links to the home's StarlynnCare profile and the state's own record. The box says it searches the memory care homes we publish, and links to the state site for any other home. Titles use the searched words: Pennsylvania "personal care home inspection reports", Oregon "assisted living license lookup", Illinois "IDPH assisted living lookup", and similar for the other four. URLs do not change. Illinois says it holds assisted living establishments only (all 338 rows are license type ALE) and sends nursing home checks to IDPH.

**Rejected:** Titles that promise every assisted living home in the state, because the box covers only published homes. A new URL per page, since these rank 13 to 20 today. Showing "no inspection date" when `last_inspection_date` is empty, because that column is empty for most homes that do have inspections.

**Note:** Article approval is keyed by path, so a retitle shows without a new approval. The seven pages were approved before the retitle.
---

## 2026-11 — A home's profile shows summaries; the full citation text lives on its own page

**Decided:** `/{state}/{city}/{home}/inspections` prints every visit of the last three years with the citation text in the inspector's words. The profile prints one plain-language summary per visit and links to that visit on the new page (`#inspection-{id}`). Jurgens Park fell from 37,866 words to 1,567 on the profile, so the title and the page now describe the same short page. The new page is noindex when the home is noindex or no visit has finding text, and it is in the sitemap only for homes with a finding in the last three years (`facilities_with_recent_findings`, migration 0073). Shared pieces are in `src/components/facility/profile/inspectionBlocks.tsx`.

**Rejected:** Keeping the text on the profile behind `<details>` (still in the HTML, still counted as one 39,000-word page). Listing the page for every home (thin pages for homes with nothing cited).

**Note:** The new page for a home with many findings is still long (Jurgens Park about 37,000 words). That is the record itself, and it is where the long page belongs.
---

## 2026-11 — Every city page lists every home, and related homes are the nearest ones

**Decided:** A city page lists every home in the sitemap, A to Z, under the first 24 cards. A county page still links to its cities. The related rail on a facility profile is the 12 nearest homes in the same city, and the nearby-city rail is the 8 nearest in the county. Both come from `related_facilities` (migration 0072), which returns only homes that have an inspection and are not Arizona homes of 10 or fewer beds with no citations. That is the same rule as `src/lib/seo/indexability.ts`; change both together. A home with no coordinates gets its city's homes by name.

**Rejected:** Ordering related homes by `last_inspection_date`. The column is empty for 4,392 published homes, so every profile in a city linked to the same 8. Linking noindex homes.

**Source:** Search Console and Ahrefs brief, 2026-11-15: 62 of 4,575 facility pages rank, and the Mesa page linked 31 of its 145 homes. Mesa now links all 145, and each of the 145 is in at least one other home's related rail.

---

## 2026-11 — Arizona plans are the home's words from the plan page

**Decided:** Arizona findings use "The home's plan of correction". The stored text is the public plan page: the temporary solution, the person responsible, the permanent solution, monitoring, and the completion dates. Lookup excerpts include Arizona. A row that is still the label `View` is shorter than 40 characters and is not shown. Some older inspection pages never draw the findings grid, and some rule text no longer matches the stored finding. Those rows stay `View`.

**Rejected:** Showing the label `View`. Re-running `--mode deficiencies`, which deletes the findings. Guessing a match when the rule text differs.

**Reverses:** The Arizona exclusion in "A profile shows a plan of correction only when the stored text is the real follow-up" (2026-11).

**Source:** Care Check `inspection-plan-of-corrections`. The words are the home's.

---

## 2026-11 — Colorado plans are shown with a break before each glued heading

**Decided:** Colorado findings use "The home's plan of correction". `format_plan_text` inserts a blank line before a known heading when the workbook glued it to the previous character, and after it when the next word is glued on. It does not change any word, and a second run does nothing. The sentence "A plan of correction was not required for this citation" is not a plan and is not shown. Lookup excerpts include Colorado.

**Rejected:** Leaving the cell as one line. Inserting a break before every "Monitoring", including the sentence "Monitoring will continue." Adding spaces inside words.

**Reverses:** The Colorado exclusion in "A profile shows a plan of correction only when the stored text is the real follow-up" (2026-11). The cause was the workbook cell, not `join_parts`.

**Source:** The 221 published plans. Glued headings include Plan of Correction, Corrective Action, Cross-reference, Monitoring, Identification of, Completion Date, Compliance Date, Date Survey Completed, and Addendum.
---

## 2026-11 — A severity rank is shown only when the state records a severity

**Decided:** `facility_snapshot` sets the severity percentile to null, and with it the letter grade, when half or more of the peer group's findings in 36 months have no severity, no class, and no immediate-jeopardy flag. `severity_measured` is false. The profile says the state does not record a severity, and it hides the scope-and-severity grid. Oregon is entirely in that group, so its cached grades are cleared. Illinois, and Colorado assisted living, are in it too. Their cached grades were already blank. A peer group with no findings stays measured. The trajectory chart still counts findings.

**Rejected:** Turning the rank off for Oregon only. Relabeling the Oregon bar as citations per bed and keeping a letter. Treating a missing severity as severity 1.

**Source:** Counts on 2026-11-07. Oregon had 1,975 of 1,975 findings uncoded. Illinois had 1,688 of 1,921. Colorado assisted living had 353 of 528. Washington stayed under half in every care setting.
---

## 2026-11 — Every scan emails the operator what it checked

**Decided:** After each California morning crawl, and after each state in the Sunday GitHub scan, one note goes to `ADMIN_ALERT_EMAIL`. It says whether the scan finished, how the inspection and citation counts moved, which watched homes were opened, which homes gained an inspection or a citation, and how many family notes were sent. A partial scan still sends this note. A job that writes no scan row still sends this note. A weekday says family notes are waiting for Sunday. A failed data check says no family mail went out. The same Loops admin template is used. No new template. Ned is not the recipient. On the Mac, a short placeholder in `.env.local` is ignored. The real Loops key and template id are read from Keychain services `starlynncare-loops-api-key` and `starlynncare-loops-admin-alert-id`, account `starlynncare`. GitHub already has those values as actions secrets.

**Rejected:** Emailing families from the morning crawl. A second failure-only email on top of this report. Putting family addresses in the operator note. Republishing the Loops template.

**Flag:** This does not change "the morning crawl itself still does not email" in the 2026-11 per-home watch entry. That sentence is about families. The operator note is new, and it is why a partial California morning is no longer only a line in a local log.

**Source:** Blake, 2026-11-07. The California launchd job had been exiting 1 with the result only in `~/Library/Logs/StarlynnCare/ca-watch.log`.

---

## 2026-11 — Each watched home is checked, and that home's note does not wait for the rest of the state

**Decided:** California opens the report index for every home a signed-up person is watching, even when the statewide file matches, and those homes go first. A watched home whose own record gained an inspection, including a visit with no new citation, or gained a citation, is emailed on Sunday after the data check. A partial statewide scan can send that note. A +0 inspections / +0 citations fingerprint change does not. Area watches still wait for a completed scan. A failed or running scan sends nothing. The same scan is not sent twice. The morning crawl itself still does not email. There is no one-recipient proof. `--send` sends to every matching watcher. `--recipient-only` is an optional manual limiter. An unread watched home whose statewide row did not change is carried over, so one dark index does not fail the state. An unread home whose row changed today still fails the run, and that failure does not block a different home that was read.

**Rejected:** Emailing the moment the morning job finishes. Emailing area watches from a partial scan. Emailing a checksum flicker. Catching up the November 3 partial scan. Republishing the Loops templates.

**Flag:** This reverses two sentences in "2026-10 — California notes wait for a finished scan, then go out on Sunday": the one-recipient proof, and "partial scans stay silent, including partial scans that already recorded visit changes." It also narrows "still does not email from a partial scan" in the 2026-11 batching entry. Sunday, the data check, weekday silence, and "the crawl itself does not email" stay. Other states' Sunday job now does the same for a watched home when their scan is partial and the data check passes. Area mail on those states still requires a finished scan.

**Source:** Blake, 2026-11-07. The people enrolled that day watch six California homes plus homes in Arizona, Illinois, Minnesota, Pennsylvania, and Washington.

---

## 2026-11 — California report checks run in batches, then look again

**Decided:** The morning crawl still uses the statewide file as the change detector and still does not email from a partial scan. Homes that need a report index are checked eight at a time, least recently checked first. If two batches in a row cannot read the index, that wave stops. The run looks again on a fresh connection after 5, 10, 15, and 20 minutes, unless a wait would run past the 90-minute budget. A pending home whose stored statewide row still matches today, and whose index has no new document id, is not a new failure. The snapshot stays pending, and only its checked time moves, so the next morning tries the homes that were missed. An unread home is carried over, not failed, when that stored row still matches, or when it is Maple Manor or Desert Hills and already has a snapshot. A statewide row that changed today, and was not read, still fails the run.

**Rejected:** Treating a different HTTP version, a dropped client header, or the public search page as another source. Those were tried on 2026-11-07. The report index and the report page hung with no bytes on HTTP/1.0, HTTP/1.1, and HTTP/2. The search page returned 503. The statewide file returned 200. Calling the report API the same way for every home after the first batches fail. Failing the whole state because a pending home could not be re-read on a morning when its statewide row did not change.

**Flag:** This narrows the October rule that any unread facility index makes the scan partial, and the same-day rule that any bulk change without a new report id fails the run every morning. The first day of a bulk change still fails. An unread home whose state row has not changed is carried over. Repeating an already stored gap does not fail the run.

**Source:** `scrapers/ccld_citations_ingest.py`. Manual run `1e6a2659-3cbb-49bd-abdf-f19eea185c30` on 2026-11-07 read 22 of 42 homes, then the index went dark again.

---

## 2026-11 — AI assistants may fetch the facility API and look up one home

**Decided:** `robots.txt` allows `/api/facilities/` for GPTBot, ClaudeBot, PerplexityBot, Google-Extended, and CCBot. The longer allow wins over `Disallow: /api/`. Every other crawler still skips `/api/`, and the JSON stays `noindex`. `GET /api/facilities/{state}/lookup?q=` returns up to 5 publishable homes in that state by name or license number. `serious_findings` uses the report's rule: a Type A citation or severity 3 or higher in the last 24 months, and null when half or more of that home's findings have no class and no severity. A measured zero stays zero. A database error is HTTP 500, not an empty match list. Plan excerpts are included only for Pennsylvania, Oregon, Utah, Colorado, and Arizona, and only when the stored text is at least 40 characters. A sentence that says a plan was not required is left out.

**Rejected:** Opening all of `/api/` to every crawler. Letting Google index the JSON. Treating a failed count as "no such home."

**Source:** `llms.txt` already sent assistants to `/api/facilities/{state}` while `robots.txt` blocked `/api/`.

---

## 2026-11 — A profile shows a plan of correction only when the stored text is the real follow-up

**Decided:** On a facility profile, a finding can show the stored `plan_of_correction` when `StateProfileConfig.followUp.label` is set and the trimmed text is at least 40 characters. Pennsylvania and Oregon use "The home's plan of correction". Utah uses "The state's follow-up", because those notes are the licensor's or surveyor's check, not the home's own plan. Pennsylvania also shows "Marked corrected on the DHS report" or "Not marked corrected" from `status`, and a fine chip from `civil_money_penalty`. Illinois shows the fine only. Every other state shows none of this. Colorado and Arizona were added the same day, in the two entries above.

**Rejected:** Showing Illinois `status`. The backfill writes `open` on every row, so it is not a correction flag. Clearing those columns in place. The Arizona and Colorado exclusions in the first draft of this entry were reversed the same day. Arizona's stored text had been the button label `View`, not the plan. The Colorado workbook cell itself has no line breaks, and `join_parts` was not the cause.

**Source:** Counts on 2026-11-07. Pennsylvania had 19,986 plans of at least 40 characters, 16,629 corrected and 665 not corrected, and 279 fines. Oregon had 1,804 plans. Utah had 347 follow-ups. Illinois had 439 fines.

---

## 2026-11 — Facility Watch is free through the records request

**Decided:** Ongoing Facility Watch is free. A records request shows a checked box, “Also email me when the state posts a new inspection of this home.” Leaving it checked sets `alerts_eligible` and a `facility_watch` commitment for that home only. Unchecking keeps the one-time record email. Texas, Missouri, and Colorado do not offer the box, because those scans are not dependable enough to promise an update. A later request never turns an existing watch off. The $9 Premium block is off the facility page. Stripe billing stays for anyone already paying until they cancel. Past records requesters in eligible states are enrolled by `scripts/enroll_records_watchers.py` with `baseline_at` set to now, no welcome email, and no Loops event. Tour-pack rows stay one-time.

**Rejected:** Automatic enrollment with no checkbox. Leaving the October records list out of alerts. Charging $9 a month for the same official-record email. Promising updates in TX, MO, or CO.

**Reverses:** “Premium replaces free per-facility Facility Watch signup” (2026-07) and the “do not auto-enroll the current list” line in “Records offer won the facility-page test” (2026-10). Blake chose the enrollment on 2026-11-07.

**Source:** `src/app/api/watch/route.ts`, `src/components/facility/offer/FacilityOfferProvider.tsx`, `scripts/enroll_records_watchers.py`.

---

## 2026-11 — Inspection summaries say only what the public file supports

**Decided:** A plain-English summary is stored on `inspections.narrative_summary` for every published visit. Illinois FOIA lines are rule numbers, violation classes, and fines. Those summaries name the 77 Ill. Adm. Code 295 section and say the file does not describe what the inspector saw. They are written in code, not by a model. A 295.4060 citation stays a citation of the dementia-program rule. It does not say the home has the Alzheimer's Special Care designation. Other states quote one sentence from the stored finding when that sentence exists, and say whether it is an account or a requirement. A real inspector narrative still goes to `summarize_inspections.py`, with a prompt for that state. Pennsylvania, Arizona, and Missouri do not fall through to the California Title 22 prompt. A visit with no citation text gets one sentence saying so. A model refusal is not a summary.

**Rejected:** Asking a model to "state what was found" from a rule number. Pasting the raw citation as the family's summary. Hiding a stored summary when the source narrative is empty. Calling a facility-reported incident an annual compliance visit.

**Source:** `scrapers/plain_visit_summaries.py` and `scrapers/summarize_inspections.py`. Section titles are the JCAR headings for Part 295.

## 2026-11 — The live LLCS lookup is the Illinois assisted-living roster

**Decided:** The current Assisted Living and Shared Housing list is the public LLCS facility lookup, `https://llcs.dph.illinois.gov/s/facility-lookup?language=en_US`. IDPH's "View the list" button on the assisted-living page opens that portal. The guest Aura API returns the roster, including `LLCS_Alzheimer_s_Special_Care_Program__c` and the license tab's `licId`. A second full pull on 2026-11-01 matched the first on every facility id, program field, and license id: 630 search rows, 502 active, 335 Alzheimer's Special Care Program Yes, 167 No, none blank. Inactive and change-of-ownership rows stay in `il_source_rows` and are not the current designation. New homes use the padded `licId` as `license_number`. The original 33 homes keep the visit id already stored in `license_number` and keep their slugs. Probationary licenses are stored and stay unpublished. A citation of 77 Ill. Adm. Code 295.4060 or 295.1100 does not set the flag. A Place for Mom and Caring.com are advertising corroboration only. This supersedes the 2026-10 sentence that said the public LLCS portal does not return a current roster. The visit-id rule in that entry still stands.

**Rejected:** The 2021 open-data file `8z4a-ix8q` as a license list. Filing a new designation FOIA when the lookup already publishes the field. Treating an Inactive - CHOW row as the current program. Publishing a home because only one directory lists it. Rewriting the original 33 license numbers. Using the June 2026 landscape PDF counts (504 establishments, 327 memory care) as the inventory.

**Measured:** 338 Illinois homes. 335 have the program flag. 300 are published: 297 licensed program-Yes homes with an inspection in 36 months, plus Betty's Garden Memory Care, Gurnee Memory Care, and South Prairie Memory Care by name match. South Prairie's live program field is No, so its page does not claim the designation. 15 probationary Yes homes and 23 licensed Yes homes with no fresh visit stay unpublished. Directory pages matched 137 homes on A Place for Mom and 79 on Caring.com, 68 on both, 0 ambiguous. 67 of the both-directory matches are program Yes. The other is Gurnee Memory Care, already published by name match.

**Source:** `scrapers/il_llcs_live_roster.py`, `scrapers/il_llcs_roster_apply.py`, `scrapers/il_directory_corroboration.py`.

## 2026-10 — Illinois visit ids and Missouri event ids stay separate

**Decided:** The Illinois FOIA column `Name` is the visit id, not a facility license. A visit is attached only when the physical name matches a facility already in the directory. Every other name is quarantined in `il_source_rows`. The public LLCS portal does not return a current roster, and the 2021 open-data file is not used as a license list. The Missouri workbook is one inspection per `EVENT_ID`, even when two events share a facility, a date, and a survey type. `inspections.source_event_id` holds that id. Rows without one keep the old facility/date/type key. A reload must not delete an inspector narrative or replace a ShowMeLTC link. Illinois citation text is the rule that was cited. Illinois and Missouri hubs with no county list browse by city. A historical reload does not send State Watch or Facility Watch mail.

**Rejected:** Creating one Illinois facility per visit id. Publishing an unmatched name. Using the stale open-data file as an Alzheimer's designation. Collapsing same-day Missouri events. Inventing a PDF URL or a monthly rate.

**Measured:** Missouri: 8,907 events, 12,051 findings, and 1,705 narrative summaries, from 17,035 workbook rows. Illinois: 148 dated visits on 33 homes, 206 findings, and 2,061 quarantined visit rows. 30 Illinois homes and 268 Missouri homes stayed published. All 30 Illinois homes have tour questions. 243 Missouri homes do. Photos: 27 of 30 Illinois, 211 of 268 Missouri.

**Source:** `docs/drafts/illinois-missouri-parity-audit.md`. Workbook SHA-256 values are in that audit.

## 2026-10 — The by-state report omits a serious count it cannot measure

**Decided:** `/research/memory-care-serious-citations-by-state` shows a state only when it has at least 25 published homes, an inspection on at least half of them, and fewer than half of its findings in the last 24 months left with no citation class and no severity. The page names each omitted state with the live count behind that cut, and does not print that state's serious total. `/data` still lists every covered state, and a measured zero there stays a zero.

**Rejected:** Dropping those states from `/data`. Printing Texas or Oregon as zero serious citations.

**Source:** Hold note on the report, 2026-10-31. That day's file: Texas had 1 published home of 1,389 on file; Oregon had 1,009 of 1,009 findings uncoded; Illinois had 153 of 190 uncoded; Washington had an inspection for 352 of 1,038 published homes.

## 2026-10 — Colorado assisted living and nursing homes are separate records

**Decided:** The Colorado universe is the CDPHE ArcGIS assisted-living directory. The May 18, 2026 HFQ workbooks are a dated records snapshot, not a live inspection feed. Future-dated complaint rows stay quarantined with their original values. CMS nursing homes are a second care setting, matched only by certification number. A shared name and street is a review note, not a merge. A home is published only with an explicit memory or dementia name, a verified curated chain, or both A Place for Mom and Caring.com, plus an inspection in 36 months. One directory listing stays in review. CDPHE does not publish a facility-level Secure Environment roster, so no page says the state verified memory care. Assisted living uses Level A–E. Nursing homes use CMS letters A–L. A rank needs at least 10 homes in that care setting, so the one published nursing home is not ranked. Street View uploads send the `sb_` service key as both the bearer token and the `apikey` header. Tour-question dates for Colorado include complaint investigations. Family State Watch and paid Facility Watch stay off until a recurring inspection refresh exists. A directory refresh is not an inspection refresh.

**Rejected:** Repairing the 87 future-dated complaint dates. Auto-merging the five name-and-street overlaps. Treating the CMS tag statement as an inspector narrative. Publishing a home from one directory. Comparing a nursing home with assisted living peers. Inventing a Colorado monthly rate. Turning on weekly inspection alerts from the one-time HFQ file.

**Measured:** 685 assisted living residences and 210 nursing homes. 71 published: 70 assisted living and Garden Terrace Alzheimer's Center of Excellence in Aurora. 1,575 assisted-living narratives summarized. 379 homes received tour questions, including every published home. 36 homes still in review failed the quality gate.

**Source:** CDPHE Find and Compare, HFQ files dated May 18, 2026, and CMS Provider Information and Health Deficiencies for October 2026. `docs/drafts/colorado-pipeline-audit.md`.

## 2026-10 — Gated articles answer first and carry a visible FAQ

**Decided:** Each gated article opens with a direct answer to its title question, uses question-shaped H2s, and ends with `ArticleFaq`. The FAQ pairs live in the article's content file, and the page passes the same pairs to `GatedArticleFrame` for `FAQPage` JSON-LD, so the markup always matches the visible text. FAQ answers stay static and hold only rule facts verified from an opened source. Live counts stay in the body with a `DataFootnote`. When a state's inspection files carry no complaint flag at all (Pennsylvania today), the page says the flag is missing instead of printing zero.

**Rejected:** FAQ JSON-LD without visible questions. Live numbers inside FAQ answers. Padding pages to a word count with claims we had not checked.

**Source:** AEO depth pass, 2026-10-31. `src/components/articles/ArticleFaq.tsx`, `src/lib/data/inspectionWindow.ts`.

## 2026-10 — A new article stays hidden until the review screen approves it

**Decided:** Articles written for the citation cycle stay in code. `article_reviews` stores only whether a path is approved or held. No row means the page 404s and stays out of the sitemap, llms.txt, the library, the research hub, and state guide lists. Approve is refused unless the deslop log has two passes for every section and the illustration file exists. Generated illustrations are allowed when they match the watercolor library and are approved on `/admin/articles`. A generated image has no real people, no facility names, no readable text, and no drawn numbers.

**Rejected:** Moving article text into `hub_content`. Publishing on merge. Reusing one illustration across the new articles.

**Source:** AEO article plan, 2026-10-31. `supabase/migrations/0068_article_reviews.sql`.

## 2026-10 — /data counts homes, and a failed count is not a zero

**Decided:** The state table on `/data` counts publishable homes: how many have an inspection on file, and how many have a serious citation in the last 24 months. Serious is a Type A finding or a finding stored at severity 3 or higher, the same rule as the city hubs. That column counts homes, not findings. A real zero stays a zero. Washington's newest stored inspection date can fall after today when the source file dated the visit the first of a month, and the page shows that date. If a count query errors, the section says the counts could not be loaded.

**Rejected:** `count_serious_deficiencies`, which counts findings over six months and returns 0 when the query fails. Hiding the Washington date because it reads as future.

**Source:** Live counts on 2026-10-30. `src/lib/data/stateMemoryCareStats.ts`.

## 2026-10 — A memory-care basis is a state file, not a name match

**Decided:** The facility basis block uses a regulator source already stored on the home: disclosure source, Pennsylvania designation, Oregon endorsement, Washington signal, Texas Alzheimer certification, or the state dementia flag. A name match, a chain note, and `manual review — known MC chain operator` are not a state file, so the block says the basis is not yet recorded. Oregon `mce_evidence` is quoted only when it is a sentence. The ingest token `providers_csv` is not printed. `ca_memory_care_designation_basis` is in the TypeScript type and in migration 0013, and it is not a column on the live database, so the block does not depend on it. Utah's license office on the page is DLBC, inside the Dept. of Health and Human Services. Illinois's 30 published homes are name matches (`il_mc_name_match`) with no dementia-program flag. Utah has no memory-care designation column. Secure-unit bed counts are on every published Utah home, including nursing homes, so they are not a basis.

**Rejected:** Quoting `mc_queue_evidence`. Treating an Illinois name match as verification. Printing `providers_csv`. Calling Utah's office DHHS on the page when the license office we already name is DLBC. Using a secure-bed count as a memory-care designation.

**Source:** AEO cycle 1. Production column check on 2026-10-29. `src/lib/facility/memoryCareBasis.ts`.

## 2026-10 — Sitemap index dates follow the pages, and empty Arizona hubs leave search

**Decided:** The sitemap index omits a child `lastmod` unless that child file has a real content date, and then it uses the newest of those dates. It does not use the day the index was built. A city or county hub is `noindex` and stays out of the sitemap when every publishable home on it is an Arizona home of 10 or fewer beds with no citations. A cited home stays indexable. A county page that lists one city stays indexable. The October 27 Search Console export remains the comparison point: 1,637 indexed, 4,773 not indexed, 3,684 crawled but not indexed.

**Rejected:** Stamping the three child sitemaps with today's date. Noindexing the 121 failed facility URLs that still have a record. Guessing redirects for the 760 not-found URLs without that issue's URL table. Collapsing a one-city county hub into the city URL.

**Source:** Search Console exports `starlynncare.com-Coverage-2026-10-27.zip` and `starlynncare.com-Coverage-Validation-2026-10-27.zip`. `src/lib/seo/indexability.ts`. `docs/audits/search-console-coverage.md`.

## 2026-10 — A CDSS 503 is an outage, and baselines wait for the API

**Decided:** When the California transparency API returns HTTP 503, the morning crawl stops at the statewide file and sends nothing. That is the API being down, not a bug in the crawler. Do not fall back to per-facility report calls or to the public search page while those API calls fail the same way. The public search page can still load. Routine mode stays undeclared until the API is back and the homes with no snapshot have been checked.

**Measured on the evening of 2026-10-28:** The statewide file and a facility report index both returned 503. The search page returned 200. The Oct 27 and Oct 28 crawls failed the same way before checking any home. Of 716 publishable California homes, 342 have a finished snapshot, 49 are pending, and 325 have none. The Mac job folder is on current `main`.

**Rejected:** Treating the two failed mornings as a crawler regression. Calling the report API anyway, which answers 503 too. Scraping the HTML search page as a substitute for the bulk file.

**Source:** `~/Library/Logs/StarlynnCare/ca-watch.log` for 2026-10-27 and 2026-10-28, and a live check of the same URLs that evening.

## 2026-10 — Washington adult family homes wait for a records check

**Decided:** Approving a Washington adult family home keeps the approval and does not publish the page until the DSHS document list for that license has been read. A Tier 1 flag (an open revocation, stop placement, condition, denial, suspension, or non-renewal) stays unpublished until a person approves the banner. A later lift of that same action drops it to Tier 2 and the banner shows both dates. Tier 3 is one sourced line in the record, not a banner. The page says "no DSHS reports posted" only after the check found none. Families are not emailed. A new Tier 1 flag emails the operator.

**Rejected:** Leaving the 862 approved homes live while they said there were no citations. Treating a returned-mail letter as a new action, or letting the body of a lift letter count as a new order. Publishing a Tier 1 banner before a person has read it.

**Source:** Blake, 2026-10-27. Licenses 755245 and 753541 are Tier 2 because the stop placements were lifted. License 756400 is Tier 1.

## 2026-10 — A Washington report dated only by month is a visit on the first of that month

**Decided:** An inspection or investigation PDF becomes a visit dated the first of the month DSHS posted on the link. That is the same date the older bundle ingest used. A second report in that month is added to the same visit, and filling one report does not delete the other. An enforcement letter stays a compliance flag and does not become a visit.

**Rejected:** Leaving the parsed text in a file with no visit, which kept the page saying no reports were posted. Inventing a day the letter does not state.

**Source:** `wa_dshs_to_bundle.py` already used the first of the month. The approved-home parse on 2026-10-27 had no visit to attach to.

## 2026-10 — Small Arizona homes with no citations are not sent to Google

**Decided:** An Arizona home with 10 or fewer beds and no citations stays on the site and is marked noindex, and it is left out of the sitemap. Google had re-crawled these pages and still declined to index them. The pages were the same template with nothing unique to quote.

**Rejected:** Removing the pages. Asking Google to validate the same pages again without changing what it is being asked to index.

**Source:** Search Console coverage export, 2026-10-27. Indexed pages fell from 3,773 on August 4 to 1,637 on October 22. Arizona facility pages were 152 of the 162 validation failures.

## 2026-10 — The review page shows the next homes that have no note

**Decided:** The yellow queue loads homes that still need a decision and have no note, 1,000 at a time, in state then name order. A Next link loads the following 1,000. Keeping a home pending still saves the note and leaves the home unpublished. The note is what takes it off this page.

**Rejected:** Raising the query limit. The API still returns 1,000 rows, so a higher limit does not reveal the later states. Hiding a pending home by changing its status would publish it or drop the decision.

**Source:** Review session on 2026-10-26. The open window was California and Minnesota notes. The next page starts with the Minnesota homes that have no note, then Oregon and Pennsylvania.

## 2026-10 — California notes wait for a finished scan, then go out on Sunday

**Decided:** The 6:15 Mac crawl still does not email when it finishes. On Sunday, after that crawl, notes go out only from California scans whose status is `completed` and only after the current California data check passes. Partial, failed, and running scans stay silent, including the partial scans that already recorded visit changes. The same scan is not sent twice. The first live California note has to be one recipient. Until that note is confirmed, Sunday prints the list and sends nothing.

**Rejected:** Putting California back on the GitHub queue. Emailing every morning. Emailing the partial crawls from this week. Opening Sunday mail to every California watcher before one named recipient has received a note.

**Flag:** This replaces the line in the Sunday-email entry that said California still does not email from the Mac job. The other states still email only from the Sunday GitHub schedule. The Mac crawl's 90-minute cap and the 30-minute routine budget in the California concurrency entry are unchanged.

**Source:** Blake, 2026-10-25. Ten days of California scans had no `completed` row.

## 2026-10 — Sunday is the only automatic family email

**Decided:** Facility and area watch mail goes out from the Sunday 08:00 UTC scan, and only after that state's data check passes. A failed scrape or a failed data check sends the admin a note and sends families nothing. A hand-started run sends family mail only when its alert box is checked. Merging or pushing the ingest script does not start a scan.

**Rejected:** Letting a push of `scripts/weekly_inspection_ingest.py` or `scripts/probe_inspection_freshness.py` crawl production and email families on a weeknight. Sending the Sunday notes when the data check failed. Re-sending this week's held notes as part of the merge.

**Flag:** This replaces the line in the quiet-week entry that said family alerts still go out for a push-triggered scan. The quiet-week checks themselves stay. California still does not email from the Mac job. Catch-up campaigns stay behind an explicit approve. Ned stays off every list.

**Source:** Runs `40262641487` and `40262771711`, started by merges and cancelled before they could mail families. Blake, 2026-10-25.

## 2026-10 — Quality gates measure the record, not the row rewrite

**Decided:** A validation check fails when the published record is wrong. It does not fail because a facility row was last rewritten more than 90 days ago, because Illinois has no bed counts, or because a composite rank is high in a state that stores no repeat flags. Bed blanks count only in states that publish beds, and only past five homes. A future inspection date fails the check when there is more than one, or when one is more than 120 days ahead. The single Washington source file dated 2026-12-01 stays a printed note. A dated article or sample file is allowed to fall behind the live record. It fails when a visit the sample named is gone, or when the scorecard file itself cannot be read. Pennsylvania and Utah retry a blocked page or a 500 once, then the scan fails and the email names that block. A week with no new Texas capture file is a quiet manual source. A capture that is sitting there and still cannot be ingested fails.

**Rejected:** Treating `facilities.updated_at` as proof the scraper ran. Failing every pull request because Marquis Oregon City's composite rank is 78 while Oregon has zero repeat flags. Failing the build because a dated California article no longer matches today's citation totals. Letting a Pennsylvania 403 or a Utah 500 exit 0.

**Flag:** This narrows the repeat-offender gate that was written for the Opal Care pattern. That gate compared a real repeated code with a composite whose repeat leg is empty in California and Oregon, so it could not see the bug it named. The Opal regression stays in the production smoke check. The bed allowance in the quiet-week entry still applies per state inside the weekly post-ingest check. This entry changes the global database check to the same idea: skip a state that publishes no beds, then allow five blanks among the states that do.

**Source:** Data Validation run `40261769957`, which had been red for months. Blake, 2026-10-25.

## 2026-10 — A quiet week is a successful scan; California stays on the Mac

**Decided:** The Sunday GitHub scan no longer includes California. California keeps resuming at 6:15 a.m. local through launchd job `com.starlynncare.ca-watch`. The other states still run one at a time, with Pennsylvania and Washington last so a long portal pass does not hold the shorter states. A finished scrape fails the job only when a check that state can pass fails: the published count shrinks, rank spread collapses, a state that publishes bed counts loses more than five, or fewer than 90% of published homes still have an inspection row. A week that edits no facility rows is a success. A blank `facilities.last_inspection_date` is not a failure. Illinois publishes no bed counts, so an all-null bed column is not a failure either. The admin email says whether the scrape itself stopped, or a real data check failed after a finished scrape. Family alerts still go out for a completed scheduled or push-triggered scan. A manual run sends them only when its alert box is checked.

**Rejected:** Treating “nothing changed this week” as a broken scraper. Failing every state because `last_inspection_date` is null. Failing Illinois because it has no bed counts. Leaving California in the GitHub queue, where the six-hour cancel on 2026-10-25 held up Texas, Washington, Arizona, and Missouri. Telling the admin that subscriber alerts were withheld when the scrape had already finished and the alert step ran.

**Flag:** This replaces the post-ingest rules in `docs/VALIDATION.md` that required a 7-day `updated_at` and a non-null `last_inspection_date` for every state. `scripts/validate/db_invariants.py` already treated the inspection row as the coverage check and only expected the denormalized date to be backfilled for Minnesota. The weekly gate now uses that same 90% inspection-row bar. The bed allowance of five is the global invariant applied per state, so several states could each be under five and still trip the global check. The California scan decisions and the sitemap date decision below stay in effect.

**Source:** Sunday run `40194733653`. Blake, 2026-10-25.

## 2026-10 — Sitemap dates come from the data, not the day the file was built

**Decided:** A sitemap `lastmod` is a real content date. State hubs use the newest publishable facility `updated_at` in that state. City and county hubs, and facility profiles, keep the facility update date they already had. If no real date exists, the URL omits `lastmod`. The paginated facility query stays as it is: Arizona’s live profiles are already in the production sitemap.

**Rejected:** Stamping every static URL, or any hub with a missing date, with the sitemap generation day. That made unchanged pages look newly edited on every crawl.

**Source:** Search Console export, October 22, 2026. Pull request #183.

## 2026-10 — California report checks are concurrent, bounded, and fail partial

**Decided:** The routine California CCLD scan still checks every targeted
publishable facility, but preloads the stored report inventory once and checks
six facility indexes concurrently. It reuses one HTTP session per worker and
opens a database connection only when a new report must be stored. A failed
facility index is an incomplete check: errors make the scraper exit non-zero,
which keeps the State Watch scan partial and prevents family alerts.

**Outage behavior:** Three bounded request attempts replace six long attempts.
Twelve consecutive facility-index failures open a circuit breaker; remaining
homes are explicitly counted as unchecked and the run fails quickly. This is
not treated as a successful zero-change scan. Routine scans also have a
30-minute budget; unfinished homes become explicit errors rather than extending
into the afternoon. The summary reports both targeted facilities and facility
indexes actually checked.

**Rejected:** Sequentially holding an idle database transaction while waiting
on CDSS; letting a broad CDSS outage consume the six-hour workflow timeout;
claiming comprehensive coverage when some facility indexes could not be read.

**Source:** California run `40129407306`, stopped 2026-10-24 after more than two
hours with zero reports stored.

## 2026-10 — Facility and area watches email on any new inspection

**Decided:** A facility watch and an area watch send when a completed scan adds an inspection, even if the citation count does not rise. More of those emails is the point. The note names the visit and says the citation count stayed put. It is not a rating. `scripts/dispatch_watch_alerts.py` already sends every family-facing delta from a completed scan, including `+0 citations`. Do not add a filter that drops those. The same promise is on Area Watch, Facility Watch Premium, the watch welcome, and “this month in the record.”

**Rejected:** Waiting for a new citation before a watch email. Treating a quiet visit as an empty scan.

**Flag:** A scan that is still running, partial, or failed still sends nothing. California scans have been stuck in `running` since 2026-10-18, so those watchers are not getting notes until a scan completes. Published Loops templates stay as they are until Blake approves a republish. Backlog catch-ups stay unsent until the rewritten notes are approved.

**Source:** Blake, 2026-10-24.

## 2026-10 — A visit with no new citation is the update

**Decided:** When a watcher’s file gains an inspection and the citation count does not rise, that visit is the note. Say the visit date, say the citation count stayed where it was, and link the profile. A quiet visit is reassuring. It is not a star, a grade, or a claim that the older record is clean. Do not hold the note until a citation appears. The same rule applies to area catch-ups and to “this month in the record.”

**Rejected:** Treating a +0-citation visit as nothing to report. Dating the note with the day we noticed the file change instead of the visit date on the profile. Awarding a gold star or any other score for a visit that added no citation.

**Flag:** This replaces the catch-up instruction in migration `0065_customer_commitments.sql` that said to skip inspection-count bumps with no new citations. That migration stays as history. The West Covina and Oregon notes Blake approved on 2026-10-24 used the old framing and were rewritten the same day. They are not approved again until Blake says so. Still do not send before that approval.

**Source:** Blake, 2026-10-24.

## 2026-10 — Ned stays off every list; Orange County is California; no “what was this worth” email

**Decided:** Ned is excluded from every audience and every send until Blake says otherwise. The May Orange County Area Watch is California. The watch starts the day the state was confirmed, with no backlog email. County alerts match the Orange County city list in `src/lib/regions.ts`, because California facilities have no county column. The contract-review reply does not ask what the review was worth. Course emails and “this month in the record” stay drafts until Blake approves a specific preview.

**Rejected:** Guessing another state for Orange County. Sending the empty West Covina or Oregon visit lists before the note is approved. Adding a pricing question to the contract-review follow-up.

**Source:** Blake, 2026-10-24.

## 2026-10 — Records offer won the facility-page test; email campaigns stay off until approved

**Decided:** Every facility profile shows the full-record email offer. The four-way test (records, tour pack, contract, Premium) is over: records produced the signups, and Premium produced none. The confirmation screen can offer the tour pack, contract review, or Premium as a next step the person chooses. Monthly updates, the decision-course email sequence, catch-up notes, and any other campaign stay unsent until Blake approves that audience and that copy. Signup forms keep the current "no spam" line until that approval. A digest script may print a draft and must refuse to send.

**Rejected:** Leaving the offer rotation in place after records won. Auto-enrolling the current list. Rewriting the privacy policy to promise a newsletter before the newsletter is approved.

**Source:** Clarity export 2026-08-26 to 2026-10-24, commitment ledger, email list growth plan.

---

## 2026-10 — Promises live in Supabase; Loops only delivers

**Decided:** Every email capture is a row in `customer_commitments`, keyed by email + product + subject, with fulfillment in `customer_deliveries`. Loops contacts are upserted, and a later signup must not replace `userGroup`. Workflows fire from immutable `signup_<product>` events. One-time guides, records, and tour packs are not ongoing watches. Shortlist is a one-time comparison. The homepage mobile bar opens an Area Watch for one state. Catch-up email stays unsent until `scripts/send_staged_catchups.py --approve`.

**Rejected:** Treating Loops `userGroup` as the source of truth (a second request hid the first). A national severe-citation digest that nothing sent. Auto-emailing the reconciled backlog as part of the ledger deploy.

**Source:** Subscriber promise ledger, migration `0065_customer_commitments.sql`.

---

## 2026-07 — Facility Watch Premium sits under the first inspection summary

**Decided:** On facility profiles, the Premium checkout block (`FacilityWatchPaid`) renders directly under the first plain-language inspection summary inside `FacilityFullInspections`, not as a mid-page band between Peer Rank and the citation record. Early `FacilityWatchPremiumAnchor` still scrolls to `#facility-watch-premium`. Inspection rows that have a summary show that summary open; full citation / verbatim text is behind “Read full citation text”.

**Rejected:** Keeping a second full Premium module mid-page (CTA fatigue); showing verbatim citation blocks above the summary by default.

**Source:** Preview QA on Watermark (OR); Clearing redesign PR #77.

---

## 2026-07 — Clearing visual redesign is presentation-only

**Decided:** Adopt the "Clearing" look (softer paper stack, white cards, rounded geometry, teal chrome, wider gutters) on home + state hub + city/county listing + facility profile + library. **Copy, section inventory, offers/magnets/Premium, GovernanceBar, JSON-LD/canonical, facility photos, and illustrations stay.** Paper tokens remap to Clearing surfaces in `globals.css` (`--color-paper` → `#FBF9F4`, etc.) plus explicit `--color-clearing-*` tokens. Do not ship Clearing prototype headlines ("A calmer way…"), thinner home IA, "Free, no account" trust line, or free per-facility Watch CTAs from the handoff.

**Rejected:** Rewriting production copy to match the HTML prototype; dropping Public Record / cities / reviews / FAQ on home; removing GovernanceBar; treating Area Watch as free Facility Watch; implementing county-only net-new analysis cards with fake data.

**Source:** design handoff `Starlynncare homepage redesign.zip` (Clearing `1c` + pages); customer funnel work (library magnets, Premium inline, mobile digest).

---

## 2026-07 — Facility/operator names formatted at display, never renamed in DB

**Decided:** Regulator rows often store leading articles inverted (`Lakes, the`, `OAKS, THE`) and all-caps names. Display via `formatFacilityName()` in `src/lib/facility/displayName.ts` (un-invert trailing the/a/an, title-case all-caps, fix LLC/II/III suffixes). Apply on `facility.name` once in `loadFacilityProfile`, and at operator/list/email/Stripe display sites. **Do not** rewrite `facilities.name` / `operator_name` in Postgres on re-ingest.

**Rejected:** Mutating stored names to “fix” display — slugs are derived from the stored name at ingest (`facility_slug`), so renames would generate new slugs / duplicate rows / broken URLs.

**Source:** `cursor/name-display-premium-panel`; Lakes profile QA.

---

## 2026-07 — Premium replaces free per-facility Facility Watch signup

**Decided:**
- **New free per-facility watch enrollment is closed.** Profile strip/modal/sticky/`offer_watch` sources return 410 from `/api/watch`. Premium (`FacilityWatchPaid`) is the only acquisition path for ongoing facility alerts when `FACILITY_WATCH_PAID_ENABLED=1`.
- **Legacy watchers kept.** Migration `0064` adds `facility_watchers.alerts_eligible` (default `true`). Existing confirmed rows keep official-record dispatch. Paid checkout upserts an eligible row. One-time records/tour leads may still write a row with `alerts_eligible=false` and are excluded from `dispatch_watch_alerts` / deferred scanner.
- **Area Watch stays** as a weekly official-record area digest on city/state hubs — not marketed as a free substitute for monitoring one facility.
- Overbroad “free forever / free for families” StarlynnCare pricing claims were scrubbed; public records remain openly readable. TX/MO: no paid CTA and no free facility-watch fallback until official sources meet the paid reliability standard.

**Rejected:** Keeping a public free facility-watch funnel beside Premium; treating Area Watch as the free per-facility alternative; cutting off existing free subscribers.

**Source:** `cursor/paid-facility-watch-mvp`; plan `facility_watch_launch_qa_f24cdfc9`.

---

## 2026-07 — Facility Watch launch status (Premium live; controlled purchase pending)

**Decided / verified:**
- Premium replaces free per-facility signup; Area Watch remains a weekly area digest.
- Migrations `0063` + `0064` applied in production; legacy watchers `alerts_eligible=true`.
- Launch flag `FACILITY_WATCH_PAID_ENABLED=1` is on Production after checkout was verified to return a live Stripe URL.
- Hotfixes during launch: derive facility URL from `stateFromCode` (no `facilities.state_slug`); trim Stripe env values / rewrite Price IDs that had trailing newlines.
- Rollback: remove `FACILITY_WATCH_PAID_ENABLED` and redeploy.

**Still operator-owned:** one controlled live $9 purchase → webhook entitlement → welcome email → portal cancel/refund check; first Firecrawl concierge fulfillment.

**Source:** PRs #60, #62, #64; plan `facility_watch_launch_qa_f24cdfc9`.

---


## 2026-07 — Paid Facility Watch launches as concierge MVP (not full automation)

**Decided:**
- Paid entitlement lives in `facility_watch_subscriptions` (migration `0063`), synced from Stripe webhooks. Official-record alert delivery for watchers is gated by `alerts_eligible` (migration `0064`) — see newer entry above for Premium-replaces-free.
- Pricing: **$9/month** or **$59/year**. CTA is inline on facility profiles (“Does your loved one live here already?”) — never a second popup/interstitial. Gated by `FACILITY_WATCH_PAID_ENABLED=1`. Excluded for TX/MO until official weekly scans are dependable.
- Phase 1 fulfillment is **manual**: operator creates Firecrawl monitors and forwards curated hits (see `docs/FACILITY_WATCH_CONCIERGE.md`). Promise copy: “usually within a day,” not “hours.”
- Phase 2 (deferred until ~5–10 paying subscribers): automated Firecrawl provision/reconcile, signed Firecrawl webhooks, check/event/delivery ledgers, automated subscriber alerts.
- SEO/AEO: nothing indexed is walled off; paid product is a service beside the public record.

**Rejected:** Full Stripe + Firecrawl automation before proving willingness-to-pay; walling free regulator data behind paywall; charging TX/MO while official alert delivery is incomplete.

**Source:** `cursor/paid-facility-watch-mvp`; plan `paid-facility-watch_d0a6f4f2`.

---

## 2026-07 — State Watch alerts are scan-ledger driven

**Decided:**
- Area and facility subscriptions receive a `baseline_at` at signup. Historical regulator records are never presented as a newly detected change.
- Every scheduled state ingest writes a `state_scan_runs` ledger, per-source outcomes, and stable facility/public-record fingerprints. Subscriber delivery runs only when the scan status is `completed`; partial or failed scans send no family-facing message.
- `watch_alert_deliveries` deduplicates by watcher + change fingerprint. Area alerts summarize affected facilities in the watched state/city; facility alerts go only to watchers of an affected facility.
- The consolidated state-source workflow runs weekly and owns California too; the former CDSS workflow is manual-only to avoid duplicate CA scans.
- Washington weekly coverage includes Geo universe, CMS NH data, SDCP/specialty signals, AFH forms, and ALF/ESF BHForms discovery. The prior AFH-only incremental pass was not full-state coverage.
- Texas remains an explicit failed/manual source until TULIP capture becomes non-interactive. Missouri refreshes its live directory weekly, while FOIA inspection and SOD narrative refreshes remain manual/monthly constraints.

**Source:** migration `0060_state_watch_automation.sql`; `scripts/{weekly_inspection_ingest,state_watch_ledger,dispatch_watch_alerts}.py`; `.github/workflows/weekly-inspection-ingest.yml`.

---

## 2026-07 — Hub content drift audit is now self-healing (supersedes "set-only" clause of the 2026-06 pipeline entry)

**Context:** Weekly CA ingest kept adding facilities, so every regenerate → approve cycle was invalidated within days: 20 published city hubs were drift-suppressed twice in one month (the "drift treadmill"). Owner approved changing the logged **set-only** drift design.

**Decided:**
- **The audit (`scripts/validate/hub_content_drift_check.py`) repairs rows in place** when only the numbers moved: it rewrites each `<span data-stat>` with the live value (deterministic string surgery, `%`/comma style preserved), re-verifies the patched body with the generator's own `verify_stats` against the live snapshot, refreshes `stats_snapshot`, and clears the flag. Status + approval provenance untouched — approved prose stays live. Public pages pick the patch up via ISR (`revalidate = 3600`).
- **Repair happens at audit time (Python), not render time.** Numbers only change on ingest, and the audit already runs post-ingest in both weekly workflows — so audit-time patching keeps pages exact with zero render cost, no TS mirror of the aggregation SQL, and the RLS suppress-guarantee unchanged.
- **A materiality guard falls back to the old flag-and-suppress behavior** when the change could invalidate prose *around* the number: any metric crossing zero, `pct_with_serious` crossing the 50% line or moving > 25 points, any count more than doubling/halving, missing snapshot keys, nested markup in a span, or a patched body failing the gate. Blocked reasons are written into `drift_details.repair_blocked`. Those rows still require regenerate + re-approve.
- `mark_audited` still never clears a flag on a clean diff — a caught-up snapshot doesn't mean the body was repaired.

**Rejected:** Render-time substitution in `loadPublishedHubContent` (duplicates the aggregation SQL in TS, weakens the RLS guarantee, per-request cost); flipping `drift_detected` manually (republishes stale numbers with no review — never do this); keeping set-only and re-approving 20 cities per ingest (the treadmill).

**Verified:** 25-check unit test of guard/format/patch logic, `--dry-run` review, then live run: 59 audited, 16 repaired in place, 5 guard-blocked (all `pct_with_serious` crossing 50) regenerated as drafts for re-approval. Production page (`/california/oakland`) confirmed serving patched values.

**Source:** `scripts/validate/hub_content_drift_check.py`; consumers unchanged (`scrapers/generate_hub_content.py`, `src/lib/content/hubGate.ts`, `src/app/actions/hubContent.ts`).

---

## 2026-06 — Missouri inspector narratives: ShowMeLTC SOD/POC OCR pipeline

**Context:** The FOIA Excel (`missourirecords.xlsx`) behind `mo_inspections_ingest.py` is TAG-level only — per cited tag it carries the standard *regulation* text in its `DESCRIPTION` column, NOT the inspector's finding. So `deficiencies.description` held the verbatim rule and `inspector_narrative` was null, and the profile's "Verbatim citation text" block showed the rule (always ending in the class code "I/II"), never what the facility did. We had real inspection *events/citations*, not the prose finding.

**Decided:**
- **Real findings live in DHSS's Statement of Deficiencies & Plan of Correction** (CMS-2567-style form) on the Show Me Long Term Care portal (`https://healthapps.dhss.mo.gov/showmeltc/`), as **scanned image PDFs** (`ConvertedTiff.pdf`, 0 extractable text → OCR required). Coverage: deficiencies dated after Jan 1 2019.
- **Portal is ASP.NET WebForms** (all postbacks to `./`, encrypted ViewState, JS-disabled submit). Raw `requests` POSTs are rejected → **drive it with Playwright** (same lesson as AZ). Flow: select `#ContentPlaceHolder1_ddlCity` → force-enable + click `btnShowMeResults` → `gvSearchResults` grid (`Select$N` postback per facility) → facility detail `gvInspections` grid (date link → `inspection_detail.aspx?insid=...`; **"STATE POC" link downloads the SOD/POC PDF**). Selecting the city can itself autopostback (destroys JS context) — guard every step and only click the button if `Select$` links aren't already present.
- **Join strategy (no fragile tag-code mapping):** the SOD header yields provider id (= `facilities.external_id`, **5–6 digits** — `{5,6}` bound avoids capturing the 4-digit street number 1520 / year 2022) + survey date. Within an inspection, each SOD tag block opens with the same *requirement* text we already store in `deficiencies.description`, so **fuzzy-match (rapidfuzz `token_set_ratio`, threshold 70) the SOD requirement → the deficiency row** and attach its narrative. Inspection date match uses the portal's `gvInspections` date (manifest_date), not the OCR'd date. Facility falls back to name+city ILIKE when provider id doesn't OCR.
- **Parsing anchors (OCR-tolerant):** evidence marker on the stable tail `"is not met as evidenced by"` (OCR mangles "This regulation"); narrative anchored on `"Based on "` (every SOD finding opens this way — skips the "Class X" token and interleaved POC text on older filled forms); class regex tolerant of `Il`/`ll`/`ii` → normalized; dedupe tag blocks by rule_cite keeping the longest narrative.
- **No migration needed** — `deficiencies` already has `inspector_narrative`, `class`, `residents_affected`, `harm_description`, `plan_of_correction`. Load writes `inspector_narrative` (+ class/residents) per deficiency and sets `inspections.raw_data.narrative` to the full SOD text (so `summarize_inspections.py` can generate the plain-language summary).
- **UI already prefers `inspector_narrative` over `description`**, so loaded findings light up automatically. Until then, the `moProfileConfig.deficiencyTextIsRuleOnly` flag relabels the rule-only block "Regulation cited" (added same change) so we never imply the rule is the finding. After load, rows with a narrative auto-revert to "Verbatim citation text"; rows still without one (pre-2019, unmatched) stay honestly labeled.

**Pipeline:** `scrapers/mo_sod_ingest.py` with three modes — `crawl` (Playwright → download PDFs + `data/mo_sod/manifest.jsonl`), `ocr` (Tesseract `/opt/homebrew/bin/tesseract` + per-tag parse → `parsed.jsonl`), `load` (DB upsert). PDFs/manifests gitignored under `scrapers/data/mo_sod/`.

**Verified:** End-to-end on Fremont Senior Living (`mo28782`, Springfield) — 7 SOD PDFs crawled, OCR'd, and parsed into real narratives across 2019–2025, incl. the two 12/17/2024 complaint findings (notification + medication system) that previously rendered only as rule text. Tesseract is clean on these typed forms. Load not yet run against prod DB (needs `DATABASE_URL`).

**Rejected:** Raw `requests`/WebForms ViewState replay (server rejects). OCR'ing the narrow (X4) prefix-tag column to map tags (unreliable; fuzzy requirement match is robust). Vision-LLM OCR (Tesseract is accurate on these typed scans and free; reserve LLM for the plain-language summary).

**Source:** `cursor/fix-mo-severity-mapping`; `scrapers/mo_sod_ingest.py`, `src/lib/states/MO/profileConfig.ts`, `src/components/facility/profile/FacilityFullInspections.tsx`.

---

## 2026-06 — AZ perf: React.cache() + rail de-fan-out + snapshot cache

**Decided (PR #41):**
- **`React.cache()` on `loadFacilityProfile`**: wraps the whole function so `generateMetadata` and the page server component share one fetch per request. Without this, each AZ facility page fired the `facility_snapshot` RPC twice for the main profile alone.
- **Strip `facility_snapshot` RPC from discovery rails** (`RelatedFacilities`, `SameOperatorFacilities`, `MetroNearbyFacilities`): rails were calling up to 14+20+24=58 live RPCs per page to rank results by `composite_percentile`. Rails now sort by `last_inspection_date DESC` at the DB level — zero extra RPCs. Grade ranking for rails can be restored when the snapshot cache columns are populated (see below).
- **Snapshot cache columns** (`facilities.grade_letter`, `facilities.composite_percentile`, `grade_refreshed_at`) via migration 0055. `scrapers/refresh_snapshot_cache.py` populates nightly. This is the long-term backing for rail grade display and card sorting.
- **`maxDuration = 60`** on the facility page route — raises the Vercel function timeout from 10s default for on-demand ISR.

**Root cause of AZ regression:** The 2026-06-22 deficiency backfill made each `facility_snapshot` RPC scan a far larger AZ peer corpus. Combined with ~60 live RPC calls per page and cold on-demand ISR, pages hit the function budget.

**Rejected:** Disabling the discovery rails entirely (removes navigation value); adding `Suspense` streaming (does not reduce RPC count, only delays the timeout).

---

## 2026-06 — Broken internal links: HubDifferentiators city_slug missing

**Decided (PR #41):**
- **Root cause:** `region_hub_stats` RPC returned only `top_improved_slug`/`top_deteriorated_slug` (facility slug), but `HubDifferentiators.tsx` built 2-segment hrefs `/{state}/{slug}` instead of the correct 3-segment `/{state}/{city_slug}/{slug}`.
- **Fix:** Migration 0056 extends the RPC to also return `top_improved_city_slug` and `top_deteriorated_city_slug`. `HubDifferentiators.tsx` now uses `facilityProfilePath()` from `src/lib/seo/paths.ts`.
- **`facilityProfilePath(stateSlug, citySlug, facilitySlug)`** is now the canonical helper for building 3-segment facility URLs. Use it everywhere to prevent a recurrence.

---

## 2026-06 — Missouri buildout: data signals + join key

**Decided (PR #41):**
- **Memory-care signals (MO Tier-1):** `alzheimer_s_scu=true` (§198.510 RSMo Alzheimer's SCU Disclosure, Form MO 580-2637) OR `level_of_care='ALF**'` (§198.073.6 RSMo non-self-evacuation authorization). No standalone memory care license exists in MO.
- **Join key:** Excel `FACILITY_ID` (e.g. `27367N`) → strip letter suffix → Socrata `facility_number` (e.g. `27367`). Probe confirmed 587/587 (100%) match. One `facility_number` may have multiple license lines; create one facility row per `fcilicensenumber`.
- **Severity mapping (MO):** Baseline `severity=2`. Elevate to 4 for: `SURVEY_CATEGORY` contains "COMPLAINT INVESTIGATION"; description matches `abuse|neglect|exploit|elopement|medication_error|evacuation|immediate_jeopardy` regex. Zero-deficiency sentinel tags: `000L, 00FM, 00IC, 00LC, 000I` (skip, do not insert deficiency row).
- **Freshness gate:** 36 months (same as AZ/OR). Facilities without an inspection in 36 months are not published until fresh records arrive.
- **License status:** `license_expiration` field in Socrata. Active = expiration date >= today.

**Rejected:** Name-keyword matching alone as a standalone MC signal (too weak for YMYL). RCF facilities without `alzheimer_s_scu=true` or `ALF**` are excluded even if their name contains "memory care".



**Decided:**
- **Use Playwright (headless Chromium) to scrape the `inspection-details` DOM** for per-deficiency rows. Salesforce Experience Cloud blocks guest access to the Apex controller for deficiency details — all attempts to call the Aura API directly returned `clientOutOfSync` (guest access denied at the controller level).
- **DOM structure:** The deficiency table at `/s/inspection-details?inspectionId=<sf_insp_id>&facilityId=<sf_fac_id>` uses `[role='grid']` rows. Rule code/text is in `<th>` within each data row; evidence and POC are in `[role='gridcell']` columns. The repeat-deficiency flag appears as text in the row HTML (`"Repeat Deficien"`).
- **Severity mapping (AZ):** `severity=4` for: `immediate_jeopardy=true` (explicit "immediate jeopardy" in evidence/rule text), inspection status "Enforcement", or rule category containing abuse/neglect/exploitation/elopement. All other deficiencies: `severity=2`. No Type A/B system — AZ uses A.A.C. Title 9, Chapter 10 citations.
- **Rule code parsing:** `r"^(R[\d]+-[\d]+-[\w.]+)\.\s*(.+?)(?:\n|$)"` on the first line of the rule text column. Captures code (`R9-10-810.B.1`) and category (`Resident Rights`) correctly.
- **`--mode deficiencies` in `az_adhs_inspections_ingest.py`:** Uses `ThreadPoolExecutor` with 3 concurrent Playwright workers. Each worker has its own browser and DB connection (autocommit). Skips inspections whose narrative contains "no deficien" (fast path). Resumable via `NOT EXISTS` filter + `--offset`. Delete-replace strategy per inspection.
- **`class` column is null for AZ** — `FacilityFullInspections` typeA counter stays 0 (no "severe (Type A)" box shown). Severity communicated via `azFormatSeverityTag` using the `severity` integer.

**Rejected:** CDP/browser agent capture of Aura network calls (browser agent hung twice; Salesforce guest restriction makes it infeasible regardless). Regex-based deficiency counting from `initialComments` narrative (produced counts of 0/1, not per-rule accuracy).

**Source:** `cursor/az-deficiency-parsing`; AZ backfill run 2026-06-22.

---

## 2026-06 — Facility Watch: auto-confirm + probe-first pipeline

**Decided:**
- **No confirmation click.** `POST /api/watch` sets `confirmed_at` on upsert; welcome email via `sendWatchWelcome` (env: `LOOPS_WATCH_WELCOME_ID` or legacy `LOOPS_WATCH_CONFIRM_ID`).
- **Migration numbering:** main already has `0047_hub_content.sql` + `0048_submission_events_event_types.sql`. Watch monitoring is **`0049_facility_watch_monitoring.sql`** — apply only after 0047+0048.
- **Probe before pipeline.** `scrapers/facility_watch_probe.py` is read-only (no ingest, no snapshot tables). Use it to validate signal before enabling `facility_watch_scan.py` or CI workflows (currently `workflow_dispatch` only, cron commented out).
- **OR sources under evaluation:** ltclicensing CSV (inspections/violations live; providers/regulatory 500 → `data/or_*.csv` fallback), portal detail pages, optional Firecrawl news. CMS NH N/A for OR ALF/RCF.

**Rejected:** Auto-applying watch migrations from the scanner. Competing `0047_facility_watch_*` filename (collides with hub content).

**Source:** `cursor/facility-watch-monitoring`; exemplar Footsteps at Carman Oaks (`3d1adb64-06f8-4d5f-aa87-c33f2ad038bc`).

---

## 2026-06 — Facility profile is mobile-reordered via CSS `order`, not DOM moves

**Context:** Microsoft Clarity session replay showed a high-intent mobile visitor land on a facility page (organic, "Top 1% of Minnesota Memory Care"), spend 18s, scroll, and bounce with 0 clicks — never reaching the structured hard facts. Audit confirmed the mobile sequence buried the peer-rank percentiles and citation record beneath the Hero, the methodology byline, the quick-facts strip, and a ~2-screen Snapshot block dominated by a low-value exterior photo + static map.

**Decided:**
- **Reorder the lead sections on mobile only via responsive CSS `order`** (wrapper `<div className="order-N md:order-none">` around each section in `src/app/[state]/[city]/[facility]/page.tsx`). Mobile visual order is QuickFacts → Peer rank → Citation record → conversion CTAs → Snapshot; `md:` resets to the editorial source order. **DOM order is unchanged**, so SEO crawl order and the E-E-A-T byline placement (per the 2026-05 AuthorByline decision) are preserved — the visual change is mobile-only.
- **Snapshot photo+map is compressed on mobile** (`FacilitySnapshot.tsx`): side-by-side `grid-cols-2` instead of stacked, height `230px` (was `360px`), section padding `py-10` (was `py-16`) — all gated `md:` back to the original. A ~2-screen block becomes ~0.7 screen and is deferred below the facts.
- **Mobile "jump to facts" chips**: a horizontally-scrollable anchor nav in the sticky `FacilitySubNav` (mobile-only, `md:hidden`), chip order leads with peer rank / record and pushes Snapshot last. Desktop keeps `FacilitySubNavAnchors` (the proximity-hover nav). All anchored sections got `scroll-mt-28` so the sticky bar doesn't cover the target on tap.

**Rejected:** Physically moving Snapshot below Record in the JSX for all viewports (would change desktop's deliberate §01 Snapshot → §02 Peer order and the crawl order). Duplicating a verdict component for mobile (the Hero snippet already carries the "top X%" line above the fold — confirmed in audit).

**Verified:** Throwaway harness (`/zaudit/facility`, since removed) rendering the real section components with a mock `FacilityProfile`, screenshotted headless at 390px (mobile) and 1280px (desktop). Mobile: facts now sit immediately after quick facts; photo/map compact at the bottom. Desktop: unchanged. `tsc --noEmit` clean, `next build` green.

**Source:** `src/app/[state]/[city]/[facility]/page.tsx`, `src/components/facility/profile/{FacilitySnapshot,FacilitySubNav,FacilityHero,FacilityQuickFacts}.tsx`, + `scroll-mt-28` on the `#peer/#record/#full-record/#rules/#tour` sections.

---

## 2026-06 — Hub content pipeline Phase 1 shipped (generator → review → publish → drift audit)

**Context:** Implements the "City-first hub strategy + automated content pipeline" decision below. The load-bearing requirement: *no human checks the numbers.*

**Decided:**
- **`hub_content` table (migration 0047)** keyed `(state_code, region_slug)`, RLS: anon reads only `status='published' AND drift_detected=false`; writes are service-role only (matches `reviews`). 0047 and the table must be applied via the Supabase SQL editor — DDL can't go through PostgREST and the `exec` RPC was dropped in 0040.
- **Accuracy spine = `<span data-stat="KEY">VALUE</span>` tokens.** A deterministic gate (no model, no DB) checks every token against the row's `stats_snapshot`. Python `verify_stats` (generator) and its TS twin `verifyHubStats` (`src/lib/content/hubGate.ts`) must stay in lockstep — same STAT_KEYS, same `[,%\s]` normalization.
- **Approval gate = tokens == stored snapshot AND not drift-flagged.** It does NOT re-query the live DB at approval. Rationale: the snapshot *is* the DB value at generation time, and the post-ingest drift audit keeps it DB-honest, so "tokens == snapshot AND not drifted" transitively means "tokens == DB" with **zero duplicated aggregation SQL** between Python and TS. **Dependency:** the drift audit must cover draft/in_review rows too (it does), or this guard is hollow.
- **Editor is HTML-source + live preview, not WYSIWYG.** (See ERRORS.md — TipTap silently drops the data-stat spans.) Numbers stay as literal text in the source, impossible to drop; `verifyHubStats` runs live in the editor and again server-side on save/publish.
- **Drift audit (`scripts/validate/hub_content_drift_check.py`, Layer 5b)** recomputes via the generator's `compute_stats` (single source of truth), compares **exactly** (any change is a wrong number on a YMYL page — not thresholded), is **set-only** (clears only via regenerate + re-approve), and is wired as the post-ingest step of `cdss-weekly-ingest.yml`. Exits 0 even on drift (flagging is success).

**Rejected:** TipTap/WYSIWYG (drops data-stat spans); a live-recompute RPC at approval (duplicates the drift audit's job + a second copy of the aggregation SQL); thresholded drift (would let a stale-but-close number render).

**Status (updated 2026-07-01):** All checkpoints 1–5 merged to `main` (`claude/amazing-hopper-5HquU` fully merged; admin review tool + drift audit live). Migration 0047 applied in SQL editor — owner confirmed migrations through 0059 have run except `0057_mo_universe.sql`. Pipeline is unblocked; no hub content generated yet. Note: the generator (`generate_hub_content.py`) imports `anthropic` at module top, so the drift audit transitively needs it installed (fine in CI/Cursor, which install `scrapers/requirements.txt`).

**Source:** `supabase/migrations/0047_hub_content.sql`, `scrapers/generate_hub_content.py`, `src/lib/content/hubGate.ts`, `src/app/actions/hubContent.ts`, `src/app/admin/hub-content/`, `scripts/validate/hub_content_drift_check.py`.

---

## 2026-06 — City-first hub strategy + automated content pipeline (overrides county-replication framing)

**Context:** `post_audit_growth_plan.plan.md` and prior MEMORY framing centered CA fan-out on *county* hubs (Alameda → LA/OC/SD). Ahrefs keyword data shows effectively **zero search volume for county queries** — demand is city-level ("memory care <city>") and "near me." This overrides the county-replication emphasis.

**Decided:**
- CA depth is built as **city hubs at scale** (the existing `/[state]/[city]` route + `cityIntros`), not county hubs. County hubs are de-emphasized, not removed. "Near me" intent is served by city hubs + facility-page geo/`LocalBusiness` schema.
- **Content replication is automated through a generation → human review/edit → publish pipeline.** Generated city/hub content is LLM-drafted, grounded in Supabase stats with citations, and is **never auto-published** — a human edits it in a rich-text (bold/paragraph/etc.) review tool and approves before it goes live.
- **Data accuracy is fully automated, not human-checked.** Per owner direction, no human reviews the underlying numbers. New ingest data automatically triggers a **content audit** of every published page whose numeric claims derive from that data; any drift sends the page back to "needs re-review." This extends the existing Layer-1/2 validation (the chain-scorecard-drift pattern) to all generated content.

**Phase order (revised this session):**
1. **Phase 1** — city-first content replication engine + rich-text review middleware + automated content-data drift audit.
2. **Phase 3** — automated CA data-story / analysis pages from RPCs (PA-insights pattern). **Higher leverage than cost.**
3. **Phase 2** — cost data plane + state-wide reporting. **Gated:** ship only if a *real* cost data source is found. Generic competitor-derived ranges = fluff = do not publish (YMYL).

**Source:** This session. Supersedes the county-replication emphasis in `.cursor/plans/post_audit_growth_plan.plan.md`, which should be updated separately (not edited here, per the "don't edit `.cursor/plans/` plan files" rule).

---

## 2026-06 — Pennsylvania frontend launch (overrides prior "skip new states" decision)

**Context:** `MEMORY.md` 2026-04 and `.cursor/plans/post_audit_growth_plan.plan.md` both said "skip more US states until CA county replication or TX shows ranking lift." This launch **overrides that decision** per explicit user direction.

**Decided:**
- PA launches with the full MN/OR/WA/TX "directory-first + small focused pages" architecture.
- Profile config: `agencyShort: "PA DHS"`, `agencyLong: "PA DHS OLTL"`, `citationPrefix: ""` (codes already include `55 Pa Code §`), `inspectionWindowMonths: 36`.
- Severity tier: Citation (1/info) → Civil Money Penalty (2/warn) → Provisional License (3/danger) → Immediate Jeopardy / Revocation / Substantiated Abuse (4/danger).
- Hub config registered in `stateHubConfigs/index.ts` as `pennsylvania`; `PA_FAQS` added to `stateFaqs.ts`.
- 6 county hubs with Alameda-style long-form intros: Montgomery (48 fac), Allegheny (44), Bucks (29), Chester (26), Lancaster (19), Delaware (16).
- Top-city intros in `cityIntros.ts` for Pittsburgh, Philadelphia, Lancaster, Allentown, York, West Chester, Harrisburg, Erie, King of Prussia, Exton.
- Two state editorial articles: `memory-care-licensing` (PCH vs ALR, Special Care/SDCU) and `memory-care-vs-nursing-home` (DHS vs DOH+CMS).
- Data gap fix: `cited_date` backfilled from `inspections.inspection_date` (proxy; exact dates in sidecars but file-based approach was 10h; DB approach was 6s). `state_severity_raw` derived from `deficiencies.severity` integer column. 42,753/42,753 rows covered.
- `pa_pdf_backfill.py` patched for future runs: INSERT now includes `cited_date` and `state_severity_raw`.
- `pa_backfill_date_severity.py` written as sidecar-based remediation script (kept for reference; DB approach was used instead for speed).

**Result (2026-06-02):** 355 publishable PA facilities, 42,753 deficiencies, all with cited_date + state_severity_raw populated.

**Intentional non-goals:** Not recovering the 94 errored PDFs (OCR failures, corrupt files). No PA cost-band / glossary pages (old CA model; pivot away from it). No rulebook entries yet (ship empty `[]` per OR/UT/IL pattern).

**Source:** `cursor/pennsylvania-launch` branch; plan in `.cursor/plans/pennsylvania_launch_82e8a3ae.plan.md`.

---

## 2026-05 — Pennsylvania data plane: DHS HSD XLSX + CMS NF overlay

**Decided:**
- PA source of truth for PCH/ALR is the DHS Human Services Provider Directory XLSX bulk export (no auth, one GET, refreshed daily). Filter to `Program Office = 'Office of Long-Term Living'` → 1,057 facilities, 365 with memory care signals.
- PA nursing facilities (657) come from `cms_nh_directory_ingest.py --state PA` — there is zero overlap because DHS export excludes NFs.
- `mc_designation_type` stores the 3-value string from the `Special Care/Secure Dementia Care Unit` column: `null` / `'Secure Dementia Care Unit'` / `'Special Care'`. **Never** use `= true`; always `IS NOT NULL`.
- PA inspection URL ID is `license_number[:-1]` (last check digit stripped): 223010 → id=22301. This is asserted at script startup on 4 known fixtures.
- `memory_care_disclosure_filed` is mirrored from `serves_memory_care` at ingest time so `recompute_publishable.py` needs no per-facility branching.
- Freshness gate: 36 months (matches OR/UT).

**Result (2026-05-24):** 355 publishable PA facilities, 12,774 inspections, 10,601 PDF inventory rows. Reference facilities (Rittenhouse 223010, Serenity Gardens 231010, Cambridge Village 456560) all `publishable=t, mc_review_status='auto_published'`.

**Rejected:** Pre-filtering at scrape time to MC-only facilities (would miss unnamed facilities); using the DOH scraper for PCH/ALR (DOH only covers NFs).

**Source:** `scrapers/pa_hsd_directory_ingest.py`, `supabase/migrations/0044_pa_universe.sql`, `scrapers/pa-memory-care-data-methodology.md`.

---

## 2026-05 — No "Last reviewed [date]" on Star's byline, anywhere

**Decided:** `AuthorByline` renders Star's name, credentials, and verifiable RN license, but **never** a "Last reviewed" date. `lastReviewed` is an optional prop kept for backward compatibility — do not pass it in new code. New guides per `docs/NEW_STATE_PLAYBOOK.md` use `<AuthorByline />` with no date prop.

**Why:** The facility-page usage was sourcing the date from `profile.inspections[0].inspection_date ?? facility.updated_at` — i.e., a regulator inspection date masquerading as an editorial review date. On guides it was tied to `DATE_PUBLISHED`, which becomes a stale-looking timestamp once the article is more than a few months old. A misleading or stale "Last reviewed" date damages E-E-A-T more than the date adds; the RN license number (verifiable at search.dca.ca.gov) is the load-bearing trust signal, not the date.

**Rejected:** Wiring a real per-page editorial-review timestamp (e.g. an `editorial_reviews` table or a const next to `DATE_PUBLISHED`). Defensible, but not worth the operational cost until/unless reviewers actually re-touch pages on a cadence.

**Source:** `src/components/editorial/AuthorByline.tsx`, `docs/NEW_STATE_PLAYBOOK.md`.

---

## 2026-05 — State hubs share one template; per-state config only

**Decided:** All state hubs (CA, OR, WA, MN, TX) compose `StateHubSections` from `src/components/state-hub/` and are driven by a `StateHubConfig` in `src/lib/stateHubConfigs/<slug>.ts`. The `/california` page is a dedicated route only because it predates the unified `[state]` dynamic route; it still uses the shared sections.

**Why:** Five+ states with one-off section markup would be uneditable. The config-driven approach makes "add a state" a checklist (`docs/NEW_STATE_PLAYBOOK.md`), not a design exercise.

**Rejected:** Forking section markup per state. Inlining FAQ / methodology copy into each page.

**Source:** `docs/STATE_HUB_ARCHITECTURE.md`. Live as of May 2026.

---

## 2026-05 — National homepage shipped; `/` is now national, not California

**Decided:** `/` uses `loadNationalHomeData` + `NationalHomeSections`, scoped across all covered states. CA-specific copy moved to `/california`.

**Why:** SEO + brand framing requires a national entry point. CA was 80% of facilities at the time but the directory is no longer single-state.

**Source:** `docs/STATE_HUB_ARCHITECTURE.md`, `src/lib/data/nationalHome.ts`.

---

## 2026-05 — "Pull broad, filter via signals" scraper doctrine

**Decided:** Ingest pulls the full licensed Assisted Living universe per state. Memory-care classification happens downstream via tiered signals (Tier 0 manual / Tier 1 government / Tier 2 directory intersection / etc.). Never prefilter at scrape time.

**Why:** Generically-named facilities (e.g. "Maplewood Senior Living") still serve memory care residents. Prefiltering at the scrape layer permanently loses them. Also keeps the audit trail complete for future research features.

**Rejected:** Name-regex prefiltering at scrape. Trusting any single signal alone (except Tier 0/1).

**Source:** `docs/SCRAPER_MODEL.md`.

---

## 2026-05 — `memory_care_disclosure_filed` is the unified Tier-1 signal column

**Decided:** Every state writes its government-issued credential into both its native column (e.g. `or_memory_care_endorsed`, `tx_alzheimer_certified`) **and** the unified `memory_care_disclosure_filed`. `recompute_publishable.py` reads only the unified column.

**Why:** Avoids per-state branching in publish logic. Adding a new state means writing one mirrored column at ingest, not editing the recompute script.

**Rejected:** State-by-state conditionals inside `recompute_publishable.py`.

**Source:** `docs/SCRAPER_MODEL.md`, `scrapers/backfill_disclosure_from_state_flags.py`.

---

## 2026-05 — Warning flags never promote `serves_memory_care`

**Decided:** Any `*_violation` or statute-violation editorial flag (e.g. `unendorsed_mc_violation`) is read-only context for the profile page. It does not factor into `serves_memory_care` or `publishable`.

**Why:** A facility violating "Memory Care" naming rules without endorsement is the opposite of evidence they should be listed as memory care. Wiring it as a Tier-1 signal previously caused 116 unendorsed OR facilities to publish.

**Rejected:** Treating any `*_violation` flag as a positive signal.

**Source:** OR pipeline learnings #7 (`docs/OR_PIPELINE_LEARNINGS.md`).

---

## 2026-05 — Per-state freshness gates (months since last inspection)

| State | Months | Notes |
|---|---|---|
| CA | none | no freshness gate — CCL coverage assumed continuous |
| OR | 36 | matches OR DHS publication cadence |
| UT | 36 | matches OR; UT ingest still WIP |
| IL | 36 | FOIA window is Jan 2024 – May 2026 |
| TX | 48 | HHSC PIA fulfilment cadence |
| MN | 48 | MDH ALDC coverage |
| WA | 48 | DSHS coverage |

**Why:** Stale records misinform families. CA is exempted only because of continuous coverage assumption — revisit if CDSS data becomes lumpy.

**Source:** `scrapers/recompute_publishable.py` `_FRESHNESS_MONTHS`.

---

## 2026-05 — `mc_review_status` default is `auto_published` for every row

**Decided:** The column is `NOT NULL`. Every facility — including non-memory-care ones — gets `auto_published` at ingest. The actual publishable gate is `serves_memory_care`, not this field. `mc_review_status` only blocks publication when set to `reviewed_reject`.

**Why:** Avoids spurious "needs review" backlogs for facilities that were never memory care candidates.

**Source:** OR pipeline learnings #6.

---

## 2026-05 — WA `serves_memory_care` is OR of three independent signals

**Superseded 2026-11-27.** The dementia specialty is raw DSHS data, not a signal. See the entry at the top of this file.

**Decided (historical, do not follow):** `wa_memory_care_certified` OR `wa_earc_sdc_contracted` OR `wa_dementia_specialty`. Any one was treated as sufficient. That third flag is staff training held by about 98.5% of adult family homes.

**Current rule:** assisted living qualifies from Memory Care Certified, a Specialized Dementia Care contract, or `mc_program_confirmed` with `mc_program_source_url`. An adult family home qualifies only from that operator page.

**Rejected:** AND-ing the three old signals. Picking the specialty as primary. Keeping the specialty in `serves_memory_care`.

**Source:** `docs/WA_PIPELINE_V2.md`. Superseded by the 2026-11-27 entry.

---

## 2026-05 — psycopg savepoints, not bare transactions, in all ingest scripts

**Decided:** Every row's writes are wrapped in `SAVEPOINT sp / ROLLBACK TO SAVEPOINT sp / RELEASE SAVEPOINT sp`. A failure on one row never poisons the rest of the batch.

**Why:** Inside `with conn:`, a failed execute aborts the whole transaction. Without savepoints, one bad row kills the run silently after the first error.

**Source:** OR pipeline learnings #4.

---

## 2026-05 — Facility profile is loader-driven, section components are pure

**Decided:** `loadFacilityProfile()` returns a fully normalized `FacilityProfile`. All Supabase calls happen there. Section components (`FacilityHero`, `FacilitySnapshot`, `FacilityPeerRank`, etc.) accept the profile and render — no DB calls in section components.

**Why:** Each section needs partial overlapping data (peer rank, snapshot, deficiencies). Per-section fetching produces N+1 queries and breaks Server Component caching.

**Rejected:** Section-level `await supabase.from(...)` calls.

**Source:** `docs/FACILITY_PROFILE_ARCHITECTURE.md`.

---

## 2026-05 — Next-state priority order

**Decided:** **Minnesota first**, then Arizona, then Utah.

**Why:**
- MN: `mn_dementia_care_licensed` column already exists and MN is wired into `_FRESHNESS_MONTHS`. Fastest second-state path. (`docs/MN_DATA_SOURCES.md`)
- AZ: highest market value (Phoenix/Scottsdale density). ADHS issues a formal Memory Care endorsement — clean Tier-1 signal. No DB scaffolding yet.
- UT: smaller market, less structured publication. Ingest path partially scoped (see `scrapers/_ut_detail_probe.py` — no stable detail endpoint surfaced yet).

**Source:** `docs/OR_PIPELINE_LEARNINGS.md` ("State selection notes").

---

## Process decisions (apply to every session)

These are not data decisions but they're durable enough to log here:

- **Branch before large changes.** ≥3 files, new route, new migration, or anything that could break production → feature branch + Vercel preview before merging to `main`. Tiny copy/typo fixes may commit direct. (Source: `CLAUDE.md` Hard Rules.)
- **YMYL — never fabricate.** If a value isn't in Supabase, the page omits it or says "None on record." No invented ratings, percentiles, or `aggregateRating` schema. (Source: `CLAUDE.md` Data Accuracy section, `AGENTS.md` SEO checklist.)
- **Next.js is current, not 14.** Check `node_modules/next/dist/docs/` before assuming an older API. (Source: `AGENTS.md`.)

---

## Session log

Append session summaries here (most recent first). Format: `YYYY-MM-DD — summary`.

---

## 2026-05 — Physical city sourced from Census Geocoder; historical slugs drive 301s

**Decided:**
- `facilities.city` and `facilities.city_slug` must reflect the **physical city** (Census Place) — never the USPS mailing city from the source directory feed.
- Physical city is derived by calling the US Census Geocoder coordinates endpoint (`geocoding.geo.census.gov`) with each facility's lat/lon after geocoding. Prefer Incorporated Places over Census Designated Places.
- When the Census Place differs from the existing slug, `scrapers/recompute_physical_city.py` rewrites `city` + `city_slug` and appends the old slug to `facilities.historical_city_slugs text[]`.
- `loadFacilityProfile` checks `historical_city_slugs` when a `(state, city_slug, facility_slug)` lookup misses and 301-redirects to the canonical path via `permanentRedirect` (true 301, not Next's default 307/308).
- Required step in every state pipeline: run **after** `geocode_facilities.py`, **before** `recompute_publishable.py`.

**Why:**
- UGRC's UT ArcGIS layer silently mis-categorised every SLC-metro suburb (Taylorsville, Murray, West Jordan, etc.) under `salt-lake-city` for ~6 months.
- A YMYL directory where the URL says one city and the page body says another fails Google Quality Rater guidelines for health/medical content. URL/JSON-LD/page text must all agree.

**Rejected:**
- USPS city as truth (silent mis-locate; caused the Utah audit finding).
- Render-time display override only (URL/content canonical mismatch — YMYL trap; described in SEO_GEO_CONVENTIONS.md §3).

**Source:** `supabase/migrations/0045_facility_historical_slugs.sql`, `scrapers/recompute_physical_city.py`, `src/lib/facility/loadFacilityProfile.ts`.

---

## 2026-05 — Hero shows worst sub-metric, not composite, for bottom-half facilities

**Decided:** For facilities in the bottom half of their peer group, `FacilityHero.tsx` (and `buildFacilitySnippet` in `meta.ts`) surfaces the **worst single sub-metric** (severity, frequency, or repeat-citation rate) instead of the composite average, when any sub-metric is ≥ 10 percentile points below the composite. The metric label is shown inline ("bottom 14% on citation severity among Utah peers"). Top-half framing stays as-is.

**Why:** The composite is the average of three metrics; a facility can score 44th composite while severity ranks 14th. Showing composite on a YMYL directory soft-pedals the actual safety signal. The rule "show the worst sub-metric when meaningfully divergent" is the most informative single number a family can act on.

**Source:** `src/components/facility/profile/FacilityHero.tsx`, `src/lib/seo/meta.ts`.

---

## 2026-05 — Per-inspection source labeling (CMS vs. state regulator)

**Decided:** Utah (and potentially other states) stores both federal CMS nursing-home inspections (`source_agency = 'CMS'`) and state ALF inspections (`source_agency = 'UT-CCL'`) in the same facility profile. Every UI that says "DLBC citations" on a CMS-sourced row was wrong. `agencyLabelForInspection(insp, cfg)` in `profileConfig.ts` returns the correct label per row. Applied in `FacilityHero.tsx`, `FacilityRecord.tsx`, `FacilityFullInspections.tsx`.

**Source:** `src/lib/states/profileConfig.ts`, component files above.

## 2026-10 — California CDSS bulk-first report reconciliation

**Decided:** Routine CA scans download the statewide
`DownloadStateData/ResidentialElderCareFacility` CSV once and fingerprint each
facility's compliance fields. The scraper only calls the bursty per-facility
`FacilityReports` API when no snapshot exists or that fingerprint changed.
Successful reconciliations persist both the bulk payload and a stable report
inventory in `facility_watch_snapshots` under
`ca_ccld_bulk_compliance_v1`.

**Why:** The bulk CSV covers statewide compliance in seconds, while hundreds of
individual API calls routinely time out. `REPORTPAGE` contains a stable Lotus
document ID; indexed `inx=N` URLs are positional and can change when CDSS
reorders or removes reports. Partial facilities never advance their snapshots
or produce a complete/no-change claim.

**Source:** `scrapers/ccld_citations_ingest.py`,
`scripts/test_ccld_citations_ingest.py`.

## 2026-10 — California crawl runs locally, not from GitHub

**Decided:** The routine California watch is a macOS launchd job at
`~/Developer/StarlynnCare`, outside iCloud. `DATABASE_URL` lives in Keychain
service `starlynncare-database-url`. The job downloads the statewide CSV,
deep-checks only missing or changed snapshots plus Maple Manor and Desert
Hills Memory Care Center, and paces CDSS calls from a local health history.
It does not dispatch customer alerts.

**Why:** The same report endpoint answers from this Mac and times out from
GitHub-hosted runners. The checkout under Documents is iCloud-backed, so Git
and generated PDFs stall or fill the disk.

**Source:** `scripts/run_ca_watch_local.sh`,
`scripts/launchd/com.starlynncare.ca-watch.plist`,
`scrapers/ccld_citations_ingest.py`.

## 2026-10 — California routine mode is not ready

**Measured:** Local staged runs, alerts not dispatched. One facility was
partial in 533 seconds (21 requests, 16 timeouts, 1 new report). The first
25 facilities took 1,311 seconds: 8 new reports, 14 snapshots, 75 requests.
The first 100 took 5,785 seconds: 36 new reports, 52 snapshots, 353 requests.
A 3-hour statewide pass checked 660 bulk rows, left 55 already-baselined
homes untouched, and reconciled 607 others with 71 successful indexes,
26 new reports, and 467 timeouts. No customer alert was sent.

**Second runs:** A baselined bulk home took 1.6 seconds and made one HTTP
call, the statewide CSV, with zero report-index calls. Desert Hills Memory
Care Center’s second run took 2.9 seconds and two HTTP calls (CSV plus its
index) and downloaded no report pages. Maple Manor’s second run took 7.2
seconds and the same two calls. Both homes are absent from the bulk file;
listed slots that return 404 are recorded as unpublished.

**Still open:** 84 facilities have a complete snapshot, 51 have a pending
one, and 527 of 662 publishable homes have no snapshot yet. Routine mode
is not declared. The daily job is installed but will keep those homes
pending until CDSS answers. The Google Drive PDF copy is also incomplete:
the transfer was paused because reading the iCloud files filled the local
disk, and 30,606 hydrated files were evicted back to iCloud.

**Source:** `scrapers/ccld_citations_ingest.py`,
`~/Library/Logs/StarlynnCare`.

---

## 2026-11 — California license status comes from the live CDSS file

**Decided:** `license_status` for California comes from the CDSS statewide RCFE file
(`DownloadStateData/ResidentialElderCareFacility`), with FacilityDetail confirming any change to or from
CLOSED, ON PROBATION or REVOKED. The CHHS/CKAN roster is retired. Closed or revoked homes (confirmed by both CDSS views) are unpublished
and kept as rows; probation stays published with its status (Blake, 2026-11-26). The pipeline never
publishes on its own. A status change needs a newer `license_status_checked_at` (migration 0082 trigger).

**Why:** The CKAN roster has been frozen at file_date 05/25/2025. On 2026-11-26 the live file disagreed with
1,087 of 9,062 CA rows; 60 published homes were LICENSED in our data but CLOSED (53) or ON PROBATION (7) at CDSS.
Most closed homes changed owner and have a successor license at the same address that our data still called
PENDING. The old ingest also keyed on a name-derived slug, so a CDSS rename would have forked a duplicate row,
and it reset citation-promoted memory-care flags.

**Rejected:** The CHHS GIS layer as the status source (open homes only; its numeric status codes mix
probation and licensed). Per-home FacilityDetail as the sweep (one call per home; the bulk file is one call).

**Source:** `scrapers/_cdss_live.py`, `scrapers/ca_status_refresh.py`, `scrapers/ccld_rcfe_ingest.py`,
`supabase/migrations/0082_license_status_provenance.sql`.

---

## 2026-12-04 — City headings say licensed homes

**Decided:** City H1 topic and collection name are "Licensed homes" in every covered state, including Arizona, Washington, Pennsylvania, and Texas. Those four also use hubNoun "licensed homes". The old list names stay on memoryCareNoun for nearby memory-care copy.

**Why:** The city page loads every publishable home. The publish rule does not require Directed Care, a Washington dementia credential, a Pennsylvania personal-care license, or Texas Alzheimer certification. A Personal Care ALH, a plain Washington ALF, a Pennsylvania nursing home, and an already-publishable Texas Type B home can all appear.

**Source:** `src/lib/city-hub/careSetting.ts`, `src/lib/facility/peerCohort.ts`, `src/lib/facility/productionAllowList.ts`, `src/app/[state]/[city]/page.tsx`.

---

## 2026-12-04 — City list nouns stay licensed homes

**Decided:** `facilityNoun` is "licensed home" for every state, because the state facilities sentence applies it to every publishable home. A specialty noun stays on a profile only after that home's credential is recorded (Arizona Directed Care, a Washington dementia designation, or any other recorded memory-care basis). The overall peer label matches the elder cohort in `peerCohort.ts`: licensed homes, except Pennsylvania (personal care and assisted living) and Minnesota (assisted living), whose elder buckets are those licenses. The memory-care layer sentence is unchanged.

**Why:** The Illinois FAQ said the index was memory-care only. The publish rule lists every licensed home, and the memory-care count is the same clause as the city lede.

**Source:** `src/lib/content/cityFaqs.ts`, `src/lib/city-hub/careSetting.ts`, `src/lib/facility/pageCopy.ts`, `src/lib/facility/peerCohort.ts`.

---

## 2026-12-12 — Crawlers skip `_rsc` files; the hero links to reports only when that page is indexable

**Decided:** `robots.ts` disallows `/*?_rsc=` and `/*&_rsc=` in every group that allows crawling (the 11 AI agents and `*`). A crawler named in its own group ignores `*`, so any new agent group needs the same lines; `npm run test:robots` fails otherwise. The hero's "Full citation reports" link shows only when `linksToFullReports(profile)` is true: a loaded visit has printable findings (`hasPrintableFindings`, the same test `/inspections` uses for noindex), `olderWindowVisits > 0`, or the profile is `degraded`. Per-visit "Read the full report" links and the older-visits link were already gated the same way.

**Why:** Search Console Crawl stats (90 days to 2026-12-12): 159K Googlebot requests, 78% "Other file type", which is `?_rsc=` prefetch payloads, and 14% HTML. Indexing showed 3,371 crawled-not-indexed and 1,253 discovered-not-indexed. The hero linked every inspected home to `/inspections`, including homes whose reports page is noindex.

**Rejected:** Turning off `next/link` prefetch (it speeds up real visits; robots handles crawlers). Canonicalizing `/inspections` onto the profile (rejected 2026-11; those pages earn clicks). Allowing KeenableBot or AzureAI-SearchBot past Bot Protection: a 2026-12-12 check of challenged traffic found them as the only bot-format agents being challenged (about 650 and 45 a day). Keenable publishes IPs, but its index mostly serves developer agents; AzureAI-SearchBot has no published operator or IPs. ChatGPT, Claude, Perplexity, Google and Bing agents were not being challenged.

**Check:** About 2026-12-26, Crawl stats should show "Other file type" well under 78% and HTML well over 14%.

**Source:** `src/app/robots.ts`, `src/components/facility/profile/inspectionBlocks.tsx`, `src/components/facility/profile/FacilityHero.tsx`, `src/app/[state]/[city]/[facility]/inspections/page.tsx`, `scripts/test_robots.ts`, `scripts/test_reports_link.ts`.

---

## 2026-12-12 — Declined profiles are not the small citation-free homes

**Finding:** Search Console's "Crawled - currently not indexed" examples (1,000 newest of 3,371; report updated 2026-12-06) held 740 profiles, 131 hubs, 43 reports pages and 86 `_next` asset or favicon URLs. A seeded random 300 of the 738 distinct profiles, matched to the database, compared with all 11,823 publishable homes in AZ, CA, MN, MO, OR, PA, UT, WA:
- Not small or clean: 37% had 10 or fewer beds (all homes: 60%), and 14% had no countable citation in 3 years (all homes: 25%). The same held within each state: CA 55% vs 78% small, OR 53% vs 65%, MN 14% vs 50%; AZ 19% vs 28% citation-free, OR 16% vs 26%.
- Stale crawls: 646 of the 1,000 were last crawled in September or October, before the 2026-11-17 redesign and the sitemap `lastmod` fix. This repeats the 2026-11-22 sample.
- State mix: Missouri is 4% of homes but 23% of the sample, Arizona 16% vs 29%, and Utah 1.5% vs 8%.
- Recrawled in December and still declined: all 18 Utah profiles were nursing homes (45% of Utah's listings), along with 3 of 3 in Pennsylvania.

**Decided:** Do not rewrite small-home or citation-free copy to fix indexing. The levers are more crawl (the `_rsc` robots block) and Google returning to the pages it last saw before 2026-11-17. Whether nursing homes stay listed in Utah and Pennsylvania is Blake's call.

**Method:** The examples table was read in the browser, not exported. Bed and citation facts were matched by state and slug, with citations from `deficiencies` minus header and excluded codes, inspection date in the last 3 years, and nursing homes defined as in `isNursingHome`. The "indexed" examples list is the 1,000 most recently crawled and is mostly Oregon and Minnesota, so it was not used as the baseline.

---

## 2026-12-13 — Reports pages carry the records offer; visit headings open the state report

**Decided:** `/inspections` wraps the page in `FacilityOfferProvider` with the profile's `assignOffer`, and shows `FacilityRecordOfferButton` under the intro and `FacilityOfferBar` on mobile. Both are skipped when the profile is `degraded`. `VisitHeading` links each visit heading to `source_url` when the state publishes one, and stays plain text otherwise.

**Why:** In Search Console (28 days to 2026-12-12), reports pages earned 463 of 781 clicks at a 7.7% click rate. In Clarity (30 days), 979 sessions started on a reports page, only 14% reached the offer, and those converted at 12.8% against 2.8% site-wide. The reports-page heatmap showed 144 dead clicks on 637 views, with the visit heading the top target at 32.

**Measuring:** `offer_impression` fires when the provider mounts, so it now counts every reports-page view. Compare `offer_convert` per session for entry URL containing `/inspections`; the baseline is 17 of 979 (1.7%). A scheduled read-only check runs 2026-12-27.

**Open (Blake):** DHCS publishes the Assisted Living Waiver participating-facility list as open data: 1,224 facilities, ArcGIS layer `ALW_Assisted_Living_Facilities`, last edited 2026-03-03. Its `Number` field is a 10-digit provider ID, not the CDSS license, so a match needs name and address. The Medi-Cal page already explains the waiver. The unmet demand is which homes take it ("medi-cal assisted living facilities", "assisted living facilities that accept medi-cal"). Loading the list needs a migration, production writes, and the new-data parity audit, so it waits for Blake's OK.

**Source:** PR #319; `src/app/[state]/[city]/[facility]/inspections/page.tsx`; `src/components/facility/profile/inspectionBlocks.tsx`; `scripts/test_reports_page_offer.ts`.

---

## 2026-12-13 — California homes on DHCS's Assisted Living Waiver list get a badge

**Decided:** `scrapers/ca_alw_ingest.py` loads DHCS's ALW participating-facility list (ArcGIS layer `ALW_Assisted_Living_Facilities`, 1,224 rows, last edited 2026-03-03) into `ca_alw_facilities`, and `match_ca_alw()` matches each row to at most one California facility.
- A row is keyed by provider number, address and ZIP, because the number is the operator's: 84 numbers cover 261 rows.
- An address match publishes only when the names agree: the same name key, the same letters without spaces, two shared distinctive words, or one shared word where one name's words all appear in the other.
- An address match whose names disagree is `address_name_mismatch`. Ambiguous and unmatched rows are never shown.
- `--publish` sets `facilities.ca_alw_listed_as_of`. The profile then shows "Medi-Cal Assisted Living Waiver", linked to the DHCS list, and a FAQ answer of yes with the list date.
- An unmatched home says nothing, never "no".

**Why:** The Medi-Cal page ranks 25 to 40 for "medi-cal assisted living facilities" and "assisted living facilities that accept medi-cal", and nothing named the homes. Blake approved loading the list on 2026-12-13.

**Rejected:**
- Matching on address alone. The first load matched "GRACIOUS CARE HOME 2" to the current licensee at that address, "Care Phoebe", which is a different operator.
- One shared word ("SILVER OAKS" against "Menlo Oaks").
- Keying by the DHCS number.

**First match (2026-12-13):** 692 address+name rows, 87 picked as the only publishable home at the address, and 21 matched by name and city. That's about 798 homes, about 522 of them publishable. Not shown: 64 ambiguous, 23 with disagreeing names, and 333 with no match (mostly adult residential facilities and homes not in our data).

**Follow-up:** a list of waiver homes on California hubs, linked from the Medi-Cal page.

**Source:** migrations 0093 to 0096, `scrapers/ca_alw_ingest.py`, `.github/workflows/ca-alw-ingest.yml`, `src/lib/facility/caAlw.ts`, PR #320.

## 2026-12-13 : Waiver homes listed on the Medi-Cal page and California hubs

**Decided:** `/library/medi-cal-and-memory-care#waiver-homes` lists every publishable California home with `ca_alw_listed_as_of` set (`loadCaAlwHomes`), grouped by the county regions in `src/lib/regions.ts` so each group's count matches that county hub. A city with no county region keeps its city hub name (San Francisco) or falls under "Other California cities"; no county is guessed. California county and city hubs show the count of waiver homes in their rows and up to 10 (`caAlwHubHomes`, `CA_ALW_HUB_LIMIT`), linking to the full list. Every list carries `CA_ALW_PAYS_NOTE` (care services, not room and board; openings limited) and a DataFootnote with the DHCS list date. A hub with no matched homes shows nothing, never zero.

**Why:** the Medi-Cal page sits around position 18 for "medi-cal assisted living facilities" and "california assisted living waiver" (about 1,765 impressions in 28 days), and those searches want names.

**Rejected:** grouping by the DHCS `county` column. `ca_alw_facilities` has RLS with no policies, so the public client can't read it, and hub-region grouping keeps counts consistent with the hubs.

**Source:** `src/lib/facility/loadCaAlwHomes.ts`, `src/lib/facility/caAlw.ts`, `src/app/library/medi-cal-and-memory-care/page.tsx`, `src/app/[state]/[city]/page.tsx`, `scripts/test_ca_alw.ts`.

## 2026-12-13: Records offer label A/B test; "full record" means only the emailed record

**Decided:** The in-page anchor and the reports-page section label say "Inspection history", and links to the reports page say "inspection history page". "Full record" only ever names the emailed record. A label test runs on the records offer: `offerLabelArm(facility_id)` (FNV-1a, by facility) shows "Email me the full record →" to half of facilities and keeps "Get the full record →" on the rest. The offer, form and copy are otherwise the same. Clarity tag `offerLabel`; signups map back with `scripts/offer_label_split.ts`.

**Why:** Clarity, 30 days to 2026-12-12: 1,383 offer views, 163 clicks, 36 signups. Clicked-then-finished: phone/reports 38%, phone/profile 23%, desktop 14%. Recordings showed the form closed within seconds while the visitor kept reading the free record, and a "Full record" anchor sat next to the "Full record →" button.

**Reading it:** primary metric signups per offer impression; about 2,500 impressions per arm needed to tell 2.6% from 4%. Scheduled reads: interim 2027-01-10, decision 2027-02-07. Do not change the offer labels, headline or form before the decision read. Exception, same day (Blake): the form is larger on desktop (`md:` sizes in `FacilityOfferProvider.tsx`) in both arms, so the test stays balanced; compare arms, not before and after.

**Source:** PR #327; `src/lib/facility/offers.ts`; `scripts/test_offer_label_test.ts`.

## 2026-12-14 — Washington counts one citation row per printed heading

**Decided:** A Washington citation count is the number of citation rows. Each printed WAC heading with its own "This requirement was not met" finding is one row. A heading printed again later in the same report, with its own finding, is another row, keyed `:2`, `:3`, and so on. The stored code stays the parent section, for example `WAC 388-78A-2305` on every occurrence. A second not-met line under the same heading is still one row. A line that starts "See WAC", a bare code, and a comma-separated list are not headings. The first occurrence keeps the id the original load stored. Later occurrences use uuid5 of `wa332:<inspection_id>:<code label>` with `:<n>` from the second occurrence on. A writer inserts only ordinals above the number of rows already stored for that inspection and code. It does not delete or update an existing deficiency row. An exact duplicate finding block of at least 80 characters skips the report with reason `citation_repeat_identical_block`. California narratives stored on `inspections.raw_data` keep the full parsed text. The 10,000-character slice is gone. Rows already cut at 10,000 are not repaired here.

**This supersedes** the Washington sentence in the 2026-11-27 entry "Illinois and Colorado visit ids, and one Washington citation count" (the distinct-code rule at MEMORY.md:673). Asis stays one row per heading. Blue Orchid's restated headings are separate rows.

**Rejected:** Counting distinct WAC codes. Storing a subsection code. Adding a column for the ordinal. Excluding placeholder rows from the recount in this change. Rewriting the id of a first occurrence.

**Source:** StarlynnCare Reviewer, 2026-12-14, option 2. Loaders only. No database write.

## 2026-12-15 — A duplicated Washington page is left out of the count

**Decided:** A later copy of a printed heading whose finding is the same page (an exact copy, or a fax OCR of that page) is not another citation row. The visit is still stored. The duplicate row is the part left out, and the remaining rows keep ordinals `:2`, `:3` for headings that have their own finding. This corrects the 2026-12-14 sentence that skipped the whole report with `citation_repeat_identical_block`. That skip dropped Bright View, whose scan repeats a page and whose cover list is seven sections. A cover-list mismatch still stores nothing. `supplement_missing_sections` carries the repeated heading's ordinal instead of rebuilding every row as ordinal 1. A WAC heading outside chapter 388 is a row when it is printed as a heading; `WAC 246-215` is the food-code case. A code a model lists twice is a second row only when the printed report has that many headings with their own findings.

**Rejected:** Skipping the whole report because one page was duplicated. Treating a subsection list item as its own row. Letting the model's repeated code become a row the report did not print.

**Source:** StarlynnCare Reviewer send-back on PR #343, 2026-12-15. Still no `--apply`.

## 2026-12-15 — The two Washington row builders have to agree

**Decided:** `parse_wa_report` and `citation_check` store the same code multiset on the four checked statements. A line such as "with WAC 388-78A-2600" is a wrapped sentence, not a heading. OCR junk in front of a heading is still a heading when it is not a word. On La Conner (`b676c5ed`) both builders are 6. A stored Skyline or Blue Skies visit has to be the true license and date. An OCR engine that misreads the license or disagrees with its own date re-read skips the visit.

**Rejected:** Skipping every report where the strict walk and the OCR walk differ. That dropped Blessings, whose 300 dpi re-read supplies a heading the first pass missed, and Blue Horizon, whose 10705 heading is not at the start of the line and whose cover list confirms it.

**Source:** Second send-back on draft pull request 343, December 15 2026. Still no `--apply`.

## 2027-01-01: The rest of Texas is listed, with homes set aside by reason

**Decided:** The added Texas homes were loaded from a private table, not a public file, and listed after an independent check. A Texas home stays unlisted when it is brain injury or behavioral rehabilitation, serves adults with disabilities, does not clearly serve elders, has a passed license date, or is a four-bed home under a private person's own name. The reason is in `mc_review_notes`, and `mc_review_status = 'reviewed_reject'` keeps the publish rule from listing it. A visit badge names the visit's most serious finding.

**Rejected:** Putting the state's visit file in this public repository. Naming the first finding stored for a visit.

**Source:** Blake, 2027-01-01; `scripts/test_texas_profile.ts`.

<!-- New session summaries go above this line -->
