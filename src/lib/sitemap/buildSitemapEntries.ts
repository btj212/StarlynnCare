import { memoryCareListPageExists, memoryCareListPath } from "@/lib/city-hub/memoryCareList";
import type { SupabaseClient } from "@supabase/supabase-js";
import { SITE_ORIGIN } from "@/lib/seo/canonical";
import { cityHubPageExists } from "@/lib/seo/indexability";
import { gateApplies, isIndexable, rowsForSitemap, type GateHome, type GateInspection } from "@/lib/quality/gate";
import { regionsForState } from "@/lib/regions";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { COVERED_STATES, isHiddenPublicPath } from "@/lib/states";
import { LOCAL_REPORTS } from "@/lib/content/reports/local";
import { RESEARCH_INDEX } from "@/lib/content/research";

export type SitemapUrlRow = {
  loc: string;
  priority: string;
  changefreq: "always" | "hourly" | "daily" | "weekly" | "monthly" | "yearly" | "never";
  lastmod?: string;
};

const SITEMAP_QUERY_PAGE_SIZE = 1000;

/**
 * Dates a page template changed in a way that shows on every page of that type.
 * A page's `lastmod` is never older than this, because a row that has not been
 * re-ingested since spring still prints new content. Google re-crawled only the
 * pages it was told had changed; the rest stayed declined from the old version.
 * Both dates are real release dates, not the day the sitemap was built.
 */
export const TEMPLATE_CHANGED = {
  /** Profile answer and meta drop the referral sentence. Sections are unchanged. */
  facility: "2026-12-04",
  /** City and county hubs: regulator label, one-home wording, and FAQ copy. */
  hub: "2026-12-04",
} as const;

/** The newer of a row's own update date and the template's release date. */
export function withTemplateFloor(rowDate: string | undefined, floor: string): string {
  return rowDate && rowDate > floor ? rowDate : floor;
}

function escapeXml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function renderUrlset(entries: SitemapUrlRow[]): string {
  const body = entries
    .map((u) => {
      // A missing date stays omitted. Substituting the generation date made
      // unchanged pages look freshly edited every day.
      const lastmod = u.lastmod
        ? `\n    <lastmod>${escapeXml(u.lastmod)}</lastmod>`
        : "";
      return `  <url>
    <loc>${escapeXml(u.loc)}</loc>${lastmod}
    <changefreq>${u.changefreq}</changefreq>
    <priority>${u.priority}</priority>
  </url>`;
    })
    .join("\n");
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${body}
</urlset>`;
}

export type SitemapIndexEntry = {
  path: string;
  /** Omitted when the child file has no real content date. */
  lastmod?: string;
};

/** Newest real content date in a child sitemap. Generation day is not a date. */
export function latestContentDate(entries: SitemapUrlRow[]): string | undefined {
  let latest = "";
  for (const entry of entries) {
    if (entry.lastmod && entry.lastmod > latest) latest = entry.lastmod;
  }
  return latest || undefined;
}

export function renderSitemapIndex(children: SitemapIndexEntry[]): string {
  const body = children
    .map((child) => {
      // The index used to stamp every child with the generation day, so Google
      // was told the sitemap changed even when no page in it had changed.
      const lastmod = child.lastmod
        ? `\n    <lastmod>${escapeXml(child.lastmod)}</lastmod>`
        : "";
      return `  <sitemap>
    <loc>${escapeXml(`${SITE_ORIGIN}${child.path}`)}</loc>${lastmod}
  </sitemap>`;
    })
    .join("\n");
  return `<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${body}
</sitemapindex>`;
}

/**
 * Live indexable homes belong in the sitemap, including those with no
 * inspection row. Leaving them out hid Washington and Arizona pages that
 * city lists already linked.
 */
export function withoutZeroInspectionHomes<T extends { id: string }>(
  rows: T[],
  _idsWithAnInspection?: ReadonlySet<string>,
): T[] {
  return rows;
}

/** Marketing + editorial URLs (no county/city hubs, no facility profiles). */
export function collectStaticSitemapEntries(): SitemapUrlRow[] {
  const paths: Array<{ path: string; priority: string; changefreq: SitemapUrlRow["changefreq"] }> = [
    { path: "/", priority: "1.0", changefreq: "weekly" },
    { path: "/states", priority: "0.92", changefreq: "weekly" },
    { path: "/california", priority: "0.9", changefreq: "weekly" },
    { path: "/oregon", priority: "0.88", changefreq: "weekly" },
    { path: "/washington", priority: "0.88", changefreq: "weekly" },
    { path: "/minnesota", priority: "0.88", changefreq: "weekly" },
    // Omitted from the sitemap while "TX" is in HIDDEN_STATE_CODES.
    { path: "/texas", priority: "0.88", changefreq: "weekly" },
    { path: "/illinois", priority: "0.88", changefreq: "weekly" },
    { path: "/utah", priority: "0.88", changefreq: "weekly" },
    { path: "/arizona", priority: "0.88", changefreq: "weekly" },
    { path: "/missouri", priority: "0.88", changefreq: "weekly" },
    { path: "/methodology", priority: "0.75", changefreq: "monthly" },
    { path: "/about", priority: "0.75", changefreq: "monthly" },
    { path: "/data", priority: "0.8", changefreq: "monthly" },
    { path: "/editorial-policy", priority: "0.72", changefreq: "monthly" },
    { path: "/terms", priority: "0.55", changefreq: "yearly" },
    { path: "/privacy", priority: "0.55", changefreq: "yearly" },
    { path: "/research", priority: "0.85", changefreq: "weekly" },
    ...RESEARCH_INDEX.filter((r) => r.kind === "analysis").map((r) => ({
      path: r.href,
      priority: "0.78",
      changefreq: "monthly" as const,
    })),
    ...RESEARCH_INDEX.filter((r) => r.kind === "flagship-report").map((r) => ({
      path: r.href,
      priority: "0.83",
      changefreq: "monthly" as const,
    })),
    ...LOCAL_REPORTS.map((r) => ({
      path: `/reports/local/${r.slug}`,
      priority: "0.8",
      changefreq: "monthly" as const,
    })),
    { path: "/library", priority: "0.83", changefreq: "weekly" },
    { path: "/library/choosing-memory-care", priority: "0.84", changefreq: "monthly" },
    { path: "/library/type-a-vs-type-b-deficiencies-explained", priority: "0.78", changefreq: "monthly" },
    { path: "/library/what-a-serious-citation-means", priority: "0.78", changefreq: "monthly" },
    { path: "/library/the-first-72-hours", priority: "0.78", changefreq: "monthly" },
    { path: "/library/memory-care-vs-nursing-home", priority: "0.82", changefreq: "monthly" },
    { path: "/library/medi-cal-and-memory-care", priority: "0.82", changefreq: "monthly" },
    { path: "/library/dementia-vs-alzheimers-vs-lewy-body", priority: "0.78", changefreq: "monthly" },
    { path: "/library/when-is-it-time-for-memory-care", priority: "0.8", changefreq: "monthly" },
    { path: "/library/37-questions-to-ask-on-a-memory-care-tour", priority: "0.82", changefreq: "monthly" },
    { path: "/california/cost-guide", priority: "0.85", changefreq: "monthly" },
    { path: "/california/cost-by-city", priority: "0.84", changefreq: "monthly" },
    { path: "/memory-care-vs-assisted-living", priority: "0.85", changefreq: "monthly" },
    { path: "/california/glossary", priority: "0.78", changefreq: "monthly" },
    { path: "/california/37-questions-to-ask-on-a-tour", priority: "0.78", changefreq: "monthly" },
    { path: "/california/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/california/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    // State-specific guides indexes
    // Omitted while "TX" is in HIDDEN_STATE_CODES.
    { path: "/texas/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/oregon/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/washington/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/minnesota/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/illinois/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/illinois/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/illinois/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/illinois/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    { path: "/utah/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/utah/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    // Unfiltered /{state}/facilities 308s to the state hub, so the list URL
    // is omitted. Name-search views stay noindex.
    // Texas articles. Omitted while "TX" is in HIDDEN_STATE_CODES.
    { path: "/texas/type-a-b-c-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/texas/is-it-licensed-for-memory-care", priority: "0.78", changefreq: "monthly" },
    { path: "/texas/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    // Oregon-specific articles (live)
    { path: "/oregon/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/oregon/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/oregon/is-it-licensed-for-memory-care", priority: "0.78", changefreq: "monthly" },
    { path: "/oregon/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    // Washington-specific articles (live)
    { path: "/washington/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/washington/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    { path: "/washington/why-dshs-contract-isnt-a-quality-badge", priority: "0.76", changefreq: "monthly" },
    { path: "/washington/how-to-read-our-inspection-data", priority: "0.76", changefreq: "monthly" },
    { path: "/washington/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    // Minnesota-specific articles (live)
    { path: "/minnesota/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/minnesota/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/minnesota/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    // Arizona-specific articles (live)
    { path: "/arizona/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/arizona/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/arizona/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    { path: "/arizona/guides", priority: "0.80", changefreq: "monthly" },
    // Missouri guides + articles. The state hub itself is listed once above.
    { path: "/missouri/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/missouri/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/missouri/is-it-licensed-for-memory-care", priority: "0.78", changefreq: "monthly" },
    { path: "/missouri/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    { path: "/colorado", priority: "0.88", changefreq: "weekly" },
    { path: "/colorado/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/colorado/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/colorado/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    // Pennsylvania hub + guides + articles (live)
    { path: "/pennsylvania", priority: "0.88", changefreq: "weekly" },
    { path: "/pennsylvania/guides", priority: "0.80", changefreq: "monthly" },
    { path: "/pennsylvania/memory-care-licensing", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/is-it-licensed-for-memory-care", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/how-to-check-a-memory-care-record", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/memory-care-vs-nursing-home", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/personal-care-home-cost", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/what-is-a-personal-care-home", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/personal-care-home-vs-assisted-living", priority: "0.78", changefreq: "monthly" },
    // Pennsylvania insights data stories (live)
    { path: "/pennsylvania/insights", priority: "0.80", changefreq: "monthly" },
    { path: "/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/insights/philadelphia-suburbs-worst-records", priority: "0.78", changefreq: "monthly" },
    { path: "/pennsylvania/insights/bigger-not-safer", priority: "0.78", changefreq: "monthly" },
  ];

  return paths
    .filter((p) => !isHiddenPublicPath(p.path))
    .map((p) => ({
      loc: `${SITE_ORIGIN}${p.path}`,
      priority: p.priority,
      changefreq: p.changefreq,
    }));
}

/**
 * State hubs are static URLs, but their content changes when facility data
 * changes. Stamp each one with that state's newest publishable `updated_at`
 * instead of the sitemap generation date.
 */
export async function stampCoveredStateHubLastmods(
  supabase: SupabaseClient,
  entries: SitemapUrlRow[],
): Promise<SitemapUrlRow[]> {
  const stateByPath = new Map(COVERED_STATES.map((state) => [`/${state.slug}`, state.code]));
  const latestByCode = new Map<string, string>();

  for (let from = 0; ; from += SITEMAP_QUERY_PAGE_SIZE) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, state_code, updated_at")
      .eq("publishable", true)
      .order("id")
      .range(from, from + SITEMAP_QUERY_PAGE_SIZE - 1);

    if (error) {
      throw new Error(`Failed to date state hub sitemap entries: ${error.message}`);
    }

    const page = (data ?? []) as Array<{
      id: string;
      state_code: string;
      updated_at: string | null;
    }>;
    for (const row of page) {
      const updated = row.updated_at?.split("T")[0];
      if (updated && updated > (latestByCode.get(row.state_code) ?? "")) {
        latestByCode.set(row.state_code, updated);
      }
    }
    if (page.length < SITEMAP_QUERY_PAGE_SIZE) break;
  }

  return entries.map((entry) => {
    const stateCode = stateByPath.get(entry.loc.slice(SITE_ORIGIN.length));
    const lastmod = stateCode ? latestByCode.get(stateCode) : undefined;
    return lastmod ? { ...entry, lastmod } : entry;
  });
}

/** Listing hubs for one state: counties + city_slug hubs that match `regionsForState`. */
export async function collectHubEntriesForState(
  supabase: SupabaseClient,
  stateCode: string,
  stateSlug: string,
): Promise<SitemapUrlRow[]> {
  type HubFacilityRow = {
    city_slug: string;
    updated_at: string | null;
    serves_memory_care: boolean | null;
  };

  const rows: HubFacilityRow[] = [];
  for (let from = 0; ; from += SITEMAP_QUERY_PAGE_SIZE) {
    const { data, error } = await supabase
      .from("facilities")
      .select("city_slug, updated_at, serves_memory_care")
      .eq("state_code", stateCode)
      .eq("publishable", true)
      .order("id")
      .range(from, from + SITEMAP_QUERY_PAGE_SIZE - 1);

    if (error) {
      throw new Error(`Failed to build ${stateCode} hub sitemap entries: ${error.message}`);
    }

    const page = (data ?? []) as HubFacilityRow[];
    rows.push(...page);
    if (page.length < SITEMAP_QUERY_PAGE_SIZE) break;
  }

  const countBySlug = new Map<string, number>();
  const memoryCareBySlug = new Map<string, number>();
  const lastmodBySlug = new Map<string, string>();
  for (const r of rows) {
    const slug = r.city_slug ? canonicalCitySlug(stateCode, r.city_slug) : "";
    if (!slug) continue;
    countBySlug.set(slug, (countBySlug.get(slug) ?? 0) + 1);
    if (r.serves_memory_care === true) {
      memoryCareBySlug.set(slug, (memoryCareBySlug.get(slug) ?? 0) + 1);
    }
    const updated = r.updated_at?.split("T")[0];
    if (updated && updated > (lastmodBySlug.get(slug) ?? "")) {
      lastmodBySlug.set(slug, updated);
    }
  }

  const hubLastmod = new Map<string, string>();
  // Hubs whose /memory-care page passes the same rule as the page itself.
  const memoryCareHubs = new Set<string>();

  for (const region of regionsForState(stateCode)) {
    if (region.kind !== "county") continue;
    const countySlugs = [...new Set(region.citySlugs.map((s) => canonicalCitySlug(stateCode, s)))];
    const n = countySlugs.reduce((acc, s) => acc + (countBySlug.get(s) ?? 0), 0);
    if (!cityHubPageExists(n)) continue;
    const mc = countySlugs.reduce((acc, s) => acc + (memoryCareBySlug.get(s) ?? 0), 0);
    if (memoryCareListPageExists(stateCode, mc)) memoryCareHubs.add(region.slug);

    const latest = countySlugs.reduce(
      (max, slug) => {
        const updated = lastmodBySlug.get(slug);
        return updated && updated > max ? updated : max;
      },
      "",
    );
    hubLastmod.set(region.slug, withTemplateFloor(latest || undefined, TEMPLATE_CHANGED.hub));
  }

  for (const [slug, listed] of countBySlug) {
    // Same bar as the page: no home to list means no hub URL.
    if (!cityHubPageExists(listed)) continue;
    if (memoryCareListPageExists(stateCode, memoryCareBySlug.get(slug) ?? 0)) memoryCareHubs.add(slug);
    hubLastmod.set(
      slug,
      withTemplateFloor(lastmodBySlug.get(slug), TEMPLATE_CHANGED.hub),
    );
  }

  const entries: SitemapUrlRow[] = [...hubLastmod]
    .sort()
    .flatMap(([slug, lastmod]) => {
      const dated = lastmod ? { lastmod } : {};
      const hub: SitemapUrlRow = {
        loc: `${SITE_ORIGIN}/${stateSlug}/${slug}`,
        priority: "0.85",
        changefreq: "weekly",
        ...dated,
      };
      // Unfiltered /{city}/facilities 308s to the hub (which lists every home
      // A to Z), so only the hub is listed. Filtered browse URLs stay noindex.
      if (!memoryCareHubs.has(slug)) return [hub];
      const memoryCare: SitemapUrlRow = {
        loc: `${SITE_ORIGIN}${memoryCareListPath(stateSlug, slug)}`,
        priority: "0.8",
        changefreq: "weekly",
        ...dated,
      };
      return [hub, memoryCare];
    });

  const stateMemoryCare = [...memoryCareBySlug.values()].reduce((a, b) => a + b, 0);
  if (memoryCareListPageExists(stateCode, stateMemoryCare)) {
    const latest = [...lastmodBySlug.values()].reduce((max, d) => (d > max ? d : max), "");
    entries.unshift({
      loc: `${SITE_ORIGIN}${memoryCareListPath(stateSlug)}`,
      priority: "0.85",
      changefreq: "weekly",
      ...(latest ? { lastmod: withTemplateFloor(latest, TEMPLATE_CHANGED.hub) } : {}),
    });
  }
  return entries;
}

/**
 * California listing hubs — wrapper for backwards compatibility.
 */
export async function collectCaliforniaHubEntries(
  supabase: SupabaseClient,
): Promise<SitemapUrlRow[]> {
  return collectHubEntriesForState(supabase, "CA", "california");
}

/** County + city hubs for every covered state (publishable rows drive inclusion). */
export async function collectCoveredStateHubEntries(
  supabase: SupabaseClient,
): Promise<SitemapUrlRow[]> {
  const out: SitemapUrlRow[] = [];
  for (const s of COVERED_STATES) {
    out.push(...(await collectHubEntriesForState(supabase, s.code, s.slug)));
  }
  return out;
}

export async function collectFacilityEntriesForState(
  supabase: SupabaseClient,
  stateCode: string,
  stateSlug: string,
): Promise<SitemapUrlRow[]> {
  // Every publishable profile is listed, including homes with no inspection.
  type FacilitySitemapRow = {
    id: string;
    city_slug: string;
    slug: string;
    updated_at: string | null;
    beds: number | null;
  };

  // Supabase/PostgREST caps responses at 1,000 rows by default. Several states
  // exceed that limit, so an unpaginated query silently drops valid live pages
  // from the sitemap while their routes continue to return 200.
  const facilities: FacilitySitemapRow[] = [];
  for (let from = 0; ; from += SITEMAP_QUERY_PAGE_SIZE) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, city_slug, slug, updated_at, beds")
      .eq("state_code", stateCode)
      .eq("publishable", true)
      .order("id")
      .range(from, from + SITEMAP_QUERY_PAGE_SIZE - 1);

    if (error) {
      throw new Error(`Failed to build ${stateCode} facility sitemap entries: ${error.message}`);
    }

    const page = (data ?? []) as FacilitySitemapRow[];
    facilities.push(...page);
    if (page.length < SITEMAP_QUERY_PAGE_SIZE) break;
  }

  // While the gate is off this is the same array. The predicate is not called.
  let indexed = facilities;
  if (gateApplies(stateCode)) {
    const passing = await indexableFacilityIds(supabase, stateCode, stateSlug, facilities);
    indexed = rowsForSitemap(facilities, stateCode, (row) => passing.has(row.id));
  }
  const withFindings = await facilitiesWithRecentFindings(supabase, stateCode);
  const sorted = [...indexed].sort(
    (a, b) => a.city_slug.localeCompare(b.city_slug) || a.slug.localeCompare(b.slug),
  );
  const entries: SitemapUrlRow[] = [];
  for (const f of sorted) {
    const citySlug = canonicalCitySlug(stateCode, f.city_slug);
    const base = `${SITE_ORIGIN}/${stateSlug}/${citySlug}/${f.slug}`;
    const lastmod = {
      lastmod: withTemplateFloor(f.updated_at?.split("T")[0], TEMPLATE_CHANGED.facility),
    };
    entries.push({ loc: base, priority: "0.8", changefreq: "monthly" as const, ...lastmod });
    // The full-report page is listed only for homes that have findings to print.
    if (withFindings.has(f.id)) {
      entries.push({
        loc: `${base}/inspections`,
        priority: "0.5",
        changefreq: "monthly" as const,
        ...lastmod,
      });
    }
  }
  return entries;
}

async function indexableFacilityIds(
  supabase: SupabaseClient,
  stateCode: string,
  stateSlug: string,
  rows: Array<{ id: string; city_slug: string; slug: string }>,
): Promise<Set<string>> {
  const passing = new Set<string>();
  if (rows.length === 0) return passing;

  const { data: stateRow } = await supabase
    .from("states")
    .select("last_successful_scrape")
    .eq("code", stateCode)
    .maybeSingle();
  const syncAt =
    (stateRow as { last_successful_scrape: string | null } | null)?.last_successful_scrape ?? null;

  const columns = [
    "id",
    "state_code",
    "name",
    "city",
    "city_slug",
    "slug",
    "license_status",
    "license_type",
    "license_number",
    "updated_at",
    "mce_endorsed",
    "mn_dementia_care_licensed",
    "mc_designation_type",
    "secure_beds",
    "il_dementia_program_flag",
    "mo_alzheimer_scu",
    "mo_level_of_care",
    "tx_alzheimer_certified",
    "wa_memory_care_certified",
    "wa_dementia_care_contract",
    "wa_earc_sdc_contracted",
    "wa_dementia_specialty",
    "wa_facility_type",
    "wa_afh_residential_flag",
    "ca_cdss_client_served",
    "az_license_level",
    "az_memory_care_endorsed",
    "co_care_setting",
    "mc_signal_apfm_listed",
    "mc_signal_caring_listed",
    "mc_signal_explicit_name",
    "mc_program_quote",
    "mc_review_notes",
  ].join(", ");

  const byId = new Map<string, GateHome & { id: string }>();
  for (let index = 0; index < rows.length; index += 80) {
    const chunk = rows.slice(index, index + 80).map((row) => row.id);
    const { data, error } = await supabase.from("facilities").select(columns).in("id", chunk);
    if (error) throw new Error(`Failed to score ${stateCode} sitemap rows: ${error.message}`);
    for (const facility of (data ?? []) as unknown as Array<GateHome & { id: string }>) {
      byId.set(facility.id, facility);
    }
  }

  const inspections = new Map<string, GateInspection[]>();
  for (let index = 0; index < rows.length; index += 80) {
    const chunk = rows.slice(index, index + 80).map((row) => row.id);
    let lastId = "";
    for (;;) {
      let query = supabase
        .from("inspections")
        .select("id, facility_id, inspection_date, source_url, total_deficiency_count, source_event_id, raw_data")
        .in("facility_id", chunk)
        .order("id")
        .limit(1000);
      if (lastId) query = query.gt("id", lastId);
      const { data, error } = await query;
      if (error) throw new Error(`Failed to read ${stateCode} inspections for the gate: ${error.message}`);
      const page = (data ?? []) as Array<{
        id: string;
        facility_id: string;
        inspection_date: string | null;
        source_url: string | null;
        total_deficiency_count: number | null;
        source_event_id: string | null;
        raw_data: { co_event_id?: string } | null;
      }>;
      for (const row of page) {
        const list = inspections.get(row.facility_id) ?? [];
        const eventId = row.raw_data?.co_event_id?.trim() ?? "";
        list.push({
          date: row.inspection_date,
          sourceUrl: row.source_url,
          citationCount: row.total_deficiency_count,
          visitId: row.source_event_id?.trim() || eventId || null,
        });
        inspections.set(row.facility_id, list);
      }
      if (page.length < 1000) break;
      lastId = page[page.length - 1]?.id ?? lastId;
    }
  }

  for (const row of rows) {
    const facility = byId.get(row.id);
    if (!facility) continue;
    const name = facility.name?.trim() ?? "";
    const city = facility.city?.trim() ?? "";
    const ok = isIndexable({
      ...facility,
      state_code: stateCode,
      sync_at: syncAt,
      inspections: inspections.get(row.id) ?? [],
      title: name && city ? `${name}, ${city}` : "",
      h1: name,
      canonical:
        row.city_slug && row.slug
          ? `${SITE_ORIGIN}/${stateSlug}/${canonicalCitySlug(stateCode, row.city_slug)}/${row.slug}`
          : "",
    });
    if (ok) passing.add(row.id);
  }
  return passing;
}

async function facilitiesWithRecentFindings(
  supabase: SupabaseClient,
  stateCode: string,
): Promise<Set<string>> {
  const ids = new Set<string>();
  for (let from = 0; ; from += SITEMAP_QUERY_PAGE_SIZE) {
    const { data, error } = await supabase
      .rpc("facilities_with_recent_findings", { p_state_code: stateCode })
      .range(from, from + SITEMAP_QUERY_PAGE_SIZE - 1);
    if (error) {
      throw new Error(`Failed to list ${stateCode} homes with findings: ${error.message}`);
    }
    const page = (data ?? []) as Array<{ id: string }>;
    for (const row of page) ids.add(row.id);
    if (page.length < SITEMAP_QUERY_PAGE_SIZE) break;
  }
  return ids;
}

export async function collectFacilityEntries(
  supabase: SupabaseClient,
): Promise<SitemapUrlRow[]> {
  const out: SitemapUrlRow[] = [];
  for (const s of COVERED_STATES) {
    out.push(...(await collectFacilityEntriesForState(supabase, s.code, s.slug)));
  }
  return out;
}
