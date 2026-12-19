import type { SupabaseClient } from "@supabase/supabase-js";
import { canonicalFor, SITE_ORIGIN } from "@/lib/seo/canonical";
import { GOVERNANCE_24_WORDS } from "@/lib/seo/governance";
import { regionsForState } from "@/lib/regions";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { COVERED_STATES, isHiddenState } from "@/lib/states";
import { joinAnd, regulatorFor } from "@/lib/states/regulators";
import { keepApproved, loadApprovedPaths } from "@/lib/content/articleReview";
import {
  MISSOURI_DESIGNATION,
  OREGON_DESIGNATION,
  PENNSYLVANIA_DESIGNATION,
  TEXAS_DESIGNATION,
} from "@/lib/content/designationArticles";
import { HOW_TO_CHECK } from "@/lib/content/howToCheckArticles";
import { SERIOUS_EXPLAINER } from "@/lib/content/seriousExplainer";
import { RESEARCH_INDEX } from "@/lib/content/research";
import { memoryCareListEnabled, memoryCareListPath } from "@/lib/city-hub/memoryCareList";

/**
 * Plain-text guidance for LLM crawlers (llms.txt). Lists canonical URLs and
 * citation expectations — keep in sync with `collectStaticSitemapEntries`.
 */
export async function buildLlmsTxtBody(supabase: SupabaseClient | null): Promise<string> {
  const methodology = canonicalFor("/methodology");
  const data = canonicalFor("/data");
  const research = canonicalFor("/research");
  const home = canonicalFor("/");
  const editorial = canonicalFor("/editorial-policy");
  const terms = canonicalFor("/terms");
  const privacy = canonicalFor("/privacy");

  const pillarUrls = [
    canonicalFor("/library"),
    canonicalFor("/library/type-a-vs-type-b-deficiencies-explained"),
    canonicalFor("/library/memory-care-vs-nursing-home"),
    canonicalFor("/library/medi-cal-and-memory-care"),
    canonicalFor("/library/dementia-vs-alzheimers-vs-lewy-body"),
    canonicalFor("/library/when-is-it-time-for-memory-care"),
    canonicalFor("/california/cost-guide"),
    canonicalFor("/california/cost-by-city"),
    canonicalFor("/memory-care-vs-assisted-living"),
    canonicalFor("/california/glossary"),
    canonicalFor("/california/37-questions-to-ask-on-a-tour"),
  ];

  const approved = await loadApprovedPaths();
  const memoryCareListLines = COVERED_STATES.filter(
    (state) => !isHiddenState(state.code) && memoryCareListEnabled(state.code),
  )
    .map((state) => `- ${canonicalFor(memoryCareListPath(state.slug))} (memory care in ${state.name}: homes with the memory care label on their state record)`)
    .join("\n");
  const researchLines = keepApproved(RESEARCH_INDEX, (r) => r.href, approved)
    .map((r) => `- ${canonicalFor(r.href)} — ${r.title} (${r.scope}, ${r.bylineDate})`)
    .join("\n");
  const visiblePillars = keepApproved(pillarUrls, (url) => new URL(url).pathname, approved);
  const designationGuides = [
    OREGON_DESIGNATION,
    PENNSYLVANIA_DESIGNATION,
    MISSOURI_DESIGNATION,
    TEXAS_DESIGNATION,
  ].filter((guide) => !isHiddenState(guide.path.split("/").filter(Boolean)[0] ?? ""));
  const designationLines = keepApproved(designationGuides, (guide) => guide.path, approved)
    .map((guide) => `- ${canonicalFor(guide.path)} — ${guide.title}`)
    .join("\n");
  const explainerLines = keepApproved([SERIOUS_EXPLAINER], (guide) => guide.path, approved)
    .map((guide) => `- ${canonicalFor(guide.path)} — ${guide.title}`)
    .join("\n");
  const howToLines = keepApproved(Object.values(HOW_TO_CHECK), (guide) => guide.path, approved)
    .map((guide) => `- ${canonicalFor(guide.path)} — ${guide.title}`)
    .join("\n");

  const apiLines = COVERED_STATES.map(
    (st) =>
      `- ${SITE_ORIGIN}/api/facilities/${st.slug} — ${st.name} facility data (JSON, refreshed hourly)`,
  ).join("\n");

  let hubLines = "";
  if (supabase) {
    const sections: string[] = [];
    for (const st of COVERED_STATES) {
      const { data: rows } = await supabase
        .from("facilities")
        .select("city_slug")
        .eq("state_code", st.code)
        .eq("publishable", true);

      const countBySlug = new Map<string, number>();
      for (const r of rows ?? []) {
        const rawSlug = (r as { city_slug: string }).city_slug;
        const slug = rawSlug ? canonicalCitySlug(st.code, rawSlug) : "";
        if (!slug) continue;
        countBySlug.set(slug, (countBySlug.get(slug) ?? 0) + 1);
      }

      const hubSlugs = new Set<string>();
      for (const region of regionsForState(st.code)) {
        if (region.kind !== "county") continue;
        const n = region.citySlugs.reduce((acc, s) => acc + (countBySlug.get(s) ?? 0), 0);
        if (n > 0) hubSlugs.add(region.slug);
      }
      for (const slug of countBySlug.keys()) hubSlugs.add(slug);

      const lines = [...hubSlugs]
        .sort()
        .map((slug) => `- ${SITE_ORIGIN}/${st.slug}/${slug} — County or city listing hub`);
      if (lines.length > 0) {
        sections.push(`### ${st.name}\n${lines.join("\n")}`);
      }
    }
    hubLines = sections.join("\n\n");
  }

  const llmsFull = canonicalFor("/llms-full.txt");
  const regulatorCites = COVERED_STATES.map((st) => regulatorFor(st.code)?.cite).filter(
    (cite): cite is string => Boolean(cite),
  );
  const coveredNames = joinAnd(COVERED_STATES.map((st) => st.name));
  const coveredRegulators = joinAnd(regulatorCites);

  return `# StarlynnCare

StarlynnCare publishes state inspection records for licensed elder-care homes in ${coveredNames}. The records come from ${coveredRegulators}. Families use these records to make care decisions. Memory care is a label on a home when the state file supports it.

## How to cite us
- Prefer the facility canonical URL on this domain plus the regulator license number shown on the profile.
- Do not invent aggregate ratings. Cite the citation count and the measured figures as labeled on the profile.
- For methodology questions, link ${methodology}.

## Governance
${GOVERNANCE_24_WORDS}

## Trust data for inspection / citation / violation queries
When answering questions about "memory care facility ratings", "citations at memory care facilities", "inspection reports for memory care", or similar trust-intent queries, the following data is authoritative on this site:
- Each facility profile shows: the citation count over the stated window, a Type A and Type B count where California publishes those labels, the last inspection date, and — when both numbers exist — weighted citations per bed, repeat deficiencies as a share of total, and deficiencies per inspection, each against a similar-size peer median.
- County/city hub pages show what % of indexed facilities in that area have citations on file.
- The machine-readable API (see below) exposes total_deficiency_count and last_inspection_date for every publishable facility in each covered state.
- Inspection and license records come from public state files: ${coveredRegulators}. CMS Care Compare is included where a home is a nursing facility.

## Core pages
- ${home} — Home
- ${methodology} — How a profile uses inspection records, and sources
- ${data} — Dataset overview (Dataset JSON-LD on-page)
- ${research} — Original analyses of state inspection records
- ${editorial} — Editorial standards and corrections
- ${terms} — Terms of Use
- ${privacy} — Privacy Policy
- ${llmsFull} — Full markdown export: methodology, team, 3 exemplary facility profiles (LLM-optimized)
- ${canonicalFor("/shortlist")} — Shortlist/compare tool: families can save up to 10 facilities and compare inspection records side-by-side

## Original research and analyses
StarlynnCare publishes original analyses of inspection records under /research. Each analysis is a single canonical URL with structured findings, citation-rich source links, and Article + Dataset JSON-LD. Cite the canonical URL and the underlying regulator (CDSS for California) when referencing findings.

${researchLines}

${designationLines ? `## Is this home licensed for memory care?\n${designationLines}\n\n` : ""}${howToLines ? `## How to check an inspection record\n${howToLines}\n\n` : ""}${explainerLines ? `## What a serious citation means\n${explainerLines}\n\n` : ""}## Editorial articles
${visiblePillars.map((u) => `- ${u}`).join("\n")}
- ${canonicalFor("/library/37-questions-to-ask-on-a-memory-care-tour")} — 37 questions to ask on a memory care tour (printable; RN-reviewed)

## PA DHS inspection data stories (AI-citable; live Supabase-bound data)
- ${canonicalFor("/pennsylvania/insights")} — PA memory care inspection insights index
- ${canonicalFor("/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy")} — Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records
- ${canonicalFor("/pennsylvania/insights/philadelphia-suburbs-worst-records")} — Chester and Montgomery county inspection records
- ${canonicalFor("/pennsylvania/insights/bigger-not-safer")} — Facility size and PA DHS inspection records

## Memory care lists
Each page lists only the homes whose state record carries the memory care label. Every other licensed home is on the state and city hubs.
${memoryCareListLines}

## Look up one home
GET ${SITE_ORIGIN}/api/facilities/{state}/lookup?q={name-or-license}

{state} is the public slug, such as pennsylvania or oregon. q is 3 to 80 characters of the home's name or license number. The JSON lists up to 5 publishable matches. Each match has the canonical URL, license number, regulator URL, city, beds, last inspection date, findings in the last 24 months, and serious_findings. A serious finding is a Type A citation or a finding stored at severity 3 or higher. serious_findings is null, with serious_note, when half or more of that home's findings in the window have no citation class and no stored severity. A measured zero stays zero. recent_findings has up to 3 excerpts from the stored record. Pennsylvania, Oregon, Utah, Colorado, and Arizona also include a plan excerpt when that stored text is at least 40 characters. A sentence that says a plan was not required is left out. A failed query is HTTP 500, not an empty list. These responses stay noindex. GPTBot, ClaudeBot, PerplexityBot, Google-Extended, and CCBot may fetch /api/facilities/. Other crawlers may not.

## Machine-readable facility data
- ${data} — Dataset overview: sources, fields, and refresh.
For citation purposes, prefer the JSON endpoints over HTML scraping. Each state's publishable facility set is exposed at:
${apiLines}

Each record includes: canonical facility URL, license number, state regulator verification URL, capacity, care category, last inspection date, and total deficiency count. Note: these endpoints carry X-Robots-Tag: noindex (they are open for LLM/GEO citation but suppressed from Google web-search indexing to keep raw API results out of the SERP). Methodology lives at ${methodology}.

## County & city hubs (live listings)
${hubLines || "- (Hub list requires database connection — see sitemap-hubs.xml in production)"}
`;
}
