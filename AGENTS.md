<!-- BEGIN:nextjs-agent-rules -->
# This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` before writing any code. Heed deprecation notices.
<!-- END:nextjs-agent-rules -->

## SEO / GEO checklist (new or changed routes)

1. **`generateMetadata` / `metadata`:** set `alternates.canonical` using `canonicalFor("/your/path")` from [`src/lib/seo/canonical.ts`](src/lib/seo/canonical.ts).
2. **JSON-LD:** use builders in [`src/lib/seo/schema.ts`](src/lib/seo/schema.ts) and render with [`src/components/seo/JsonLd.tsx`](src/components/seo/JsonLd.tsx) — no inline one-off `<script type="application/ld+json">` in pages.
3. **Minimum structured data:** at least `BreadcrumbList` (+ `WebPage` with `reviewedBy` for editorial hubs).
4. **Never fabricate:** no `aggregateRating` without published reviews; no `geo` without real lat/lng; no fake CDSS `sameAs` without a license number.
5. **Physical city:** derived from lat/lon via the Census Geocoder at ingest (`scrapers/recompute_physical_city.py`). Never overwrite `facility.city` or `facility.city_slug` from a directory CSV without re-running that script. Prior slugs are preserved in `historical_city_slugs[]` for 301 redirects. See `docs/SEO_GEO_CONVENTIONS.md §8b` and `ERRORS.md 2026-05`.

Full details: [`docs/SEO_GEO_CONVENTIONS.md`](docs/SEO_GEO_CONVENTIONS.md).

## Editorial design system checklist (hub pages)

When adding or editing a **state, county, or city hub page** (any route under `/[state]`) or the homepage:

1. **Governance bar**: include `<GovernanceBar />` above `<SiteNav />`. Never on Clerk/auth pages.
2. **Section headers**: use `<SectionHead label="§ N · Label" title={<>…<em>…</em></>}>` from `src/components/editorial/SectionHead.tsx`.
3. **Stat grids**: use `<StatBlock stats={StatItem[]} footnotes={string[]}>` from `src/components/editorial/StatBlock.tsx`. Every cell must have a real `src` (CDSS, policy, etc.).
4. **Data citations**: attach `<DataFootnote source="…" refreshed="…" />` to any sentence with a numeric claim.
5. **No placeholder numbers**: all stats must come from Supabase or a confirmed constant. Never ship prototype mock data.
6. **Fonts**: use `font-[family-name:var(--font-display)]` for headlines, `font-[family-name:var(--font-mono)]` for data/citations.

**State hub layout:** rich homepage-like hubs (`/california`, future `/texas` rich) must compose shared pieces from `src/components/state-hub/` per [`docs/STATE_HUB_ARCHITECTURE.md`](docs/STATE_HUB_ARCHITECTURE.md) — do not fork one-off section markup.

**State facilities browse page:** every state must have a `/{state}/facilities` page (`src/app/[state]/facilities/page.tsx`) — a header with state name + copy, a search bar, and a `<FacilityListClient>` grid of all publishable facilities for the state. No editorial sections. This is what the "Browse X facilities" CTA in `SiteNav` links to on all state-scoped pages (state hub, county/city hub, facility profile, guides). Do not link the CTA to `/{state}#browse` or `/{state}` directly — always point to `/{state}/facilities`.

Full details: [`docs/SEO_GEO_CONVENTIONS.md#8-editorial-design-system-v1`](docs/SEO_GEO_CONVENTIONS.md).

<!-- BEGIN:research-integrity -->
## Research and web search

Applies to any task that gathers facts or data from the web (rates, prices, market sizes, competitors, stats, regulations).

- Never put a guessed answer in a search query: no expected prices, rates, percentages, counts, or names. Search for where the data lives (surveys, datasets, reports, directories, filings, official sources), not for confirmation of a number you already have in mind.
- Before searching, list the queries you plan to run and check each one: does it assume the answer? If yes, rewrite it.
- For any statistic (percentile, median, average, range, market size), collect the raw data points with a source for each, then compute. State the sample size and the method.
- If the data isn't findable, say so plainly. Do not present an estimate as a finding.
- When the task is done, list every search query you ran, word for word.

A `PreToolUse` hook in `.claude/hooks/block-search-smuggling.py` blocks WebSearch queries that contain a currency amount, percentage, or rate. If it blocks you, rewrite the query to target the data source instead of retrying with the number.
<!-- END:research-integrity -->
