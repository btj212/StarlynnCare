/**
 * Why this scan exists:
 * A facility or hub page was calling a window of zero "None on record",
 * printing "Top N%" from a percentile, and using "best" or "ranked" as a
 * quality claim. Those phrases are banned in rendered copy. "Inspection
 * record" is the document and is allowed. "on record" and "no citations"
 * are allowed only when the same sentence names a window or "records we
 * hold". Code comments and identifiers are not rendered copy.
 *
 * Run: npm run test:banned-copy
 */
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { createElement } from "react";
import { prerender } from "react-dom/static";
import PennHighlandsPage from "../src/app/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy/page";
import FacilitySizePage from "../src/app/pennsylvania/insights/bigger-not-safer/page";
import { fileURLToPath } from "node:url";
import { buildStateHubDescription, clipMetaDescription, REGULATOR_ABBR } from "../src/lib/seo/meta";
import { STATES } from "../src/lib/states";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const ROOTS = [
  "src/components",
  "src/app",
  "src/lib/seo",
  "src/lib/watch",
  "src/lib/email",
  "src/lib/content",
  "src/lib/city-hub",
  "src/lib/facility/homeOutreach.ts",
  "src/lib/data",
  "src/lib/facility",
  "src/lib/llms",
  "public",
];

const EXTENSIONS = new Set([".ts", ".tsx", ".md", ".mdx", ".html", ".txt"]);
const PROSE_EXTENSIONS = new Set([".md", ".mdx", ".html", ".txt"]);

/**
 * A hit stays only with a one-line reason. The excerpt must appear in the
 * same file, and an unused entry fails the test.
 */
const ALLOWLIST: { file: string; includes: string; why: string }[] = [
  {
    file: "src/lib/city-hub/copy.ts",
    includes: "with memory care on record",
    why: "The city lede says how many listed homes have memory care on the state record. It is not a claim that the city has no findings.",
  },
  // Colorado names two regulators so a reader does not treat them as one list.
  {
    file: "src/app/[state]/page.tsx",
    includes: "not ranked together",
    why: "Says Colorado assisted living and nursing homes are not ranked together, so the two settings are not compared as one list.",
  },
  {
    file: "src/lib/seo/meta.ts",
    includes: "not ranked together",
    why: "Says Colorado assisted living and nursing homes are not ranked together, so the two settings are not compared as one list.",
  },
  // Deslop guides quote the wording they tell a writer to cut.
  {
    file: "src/lib/content/howToCheckDeslop.ts",
    includes: "best",
    why: "The before-and-cut lines are wording the guide tells writers to remove, not a claim on a facility page.",
  },
  {
    file: "src/lib/content/designationDeslop.ts",
    includes: "best",
    why: "The before-and-cut lines are wording the guide tells writers to remove, not a claim on a facility page.",
  },
  {
    file: "src/lib/content/howToCheckDeslop.ts",
    includes: "A memory care endorsement proves the home is a specialist and has a clean record.",
    why: "The Before line in the deslop log. The After line says the endorsement is not an inspection result.",
  },
  {
    file: "src/app/library/the-first-72-hours/page.tsx",
    includes: "referral fee",
    why: "Describes discharge planners and placement companies. It is not a claim about StarlynnCare.",
  },
  {
    file: "src/app/washington/why-dshs-contract-isnt-a-quality-badge/page.tsx",
    includes: "funded by DSHS",
    why: "Washington Medicaid pays for a resident's care. It is not a claim about how StarlynnCare is funded.",
  },
  {
    file: "src/app/oregon/memory-care-vs-nursing-home/page.tsx",
    includes: "funded by",
    why: "Oregon Medicaid pays for a resident's care. It is not a claim about how StarlynnCare is funded.",
  },
  {
    file: "src/app/arizona/memory-care-vs-nursing-home/page.tsx",
    includes: "funded by",
    why: "Arizona ALTCS pays for a resident's care. It is not a claim about how StarlynnCare is funded.",
  },
];

const BANNED: { name: string; pattern: RegExp; qualify?: boolean }[] = [
  { name: "top-rated", pattern: /top-rated/i },
  { name: "Top N%", pattern: /Top \d+%/i },
  { name: "ranked in the top", pattern: /ranked in the top/i },
  { name: "None on record", pattern: /None on record/ },
  { name: "on record", pattern: /\bon record\b/i, qualify: true },
  { name: "best", pattern: /\bbest\b(?!-)/i },
  { name: "rank", pattern: /\brank(?:ed|ing|ings)?\b/i },
  { name: "percentile", pattern: /\bpercentiles?\b/i },
  { name: "top performers", pattern: /top performers/i },
  { name: "no citations", pattern: /\bno citations\b/i, qualify: true },
  { name: "referral fee", pattern: /referral fees?/i },
  { name: "referral commission", pattern: /referral commissions?/i },
  { name: "lead fee", pattern: /lead fees?/i },
  { name: "paid placement", pattern: /paid placements?/i },
  { name: "no commissions", pattern: /no commissions/i },
  { name: "reader membership", pattern: /reader memberships?/i },
  { name: "funded by", pattern: /funded by/i },
  { name: "verified family review", pattern: /verified family reviews?/i },
  { name: "Rankings built from", pattern: /Rankings built from/i },
  { name: "clean inspection", pattern: /clean inspections?/i },
  { name: "clean record", pattern: /clean records?/i },
  { name: "no paid ads", pattern: /no paid ads/i },
];

const WINDOW_QUALIFIER =
  /last 3 years|last three years|in 3 yrs|36 months|3-year|three-year|all years|records we hold|in that window/i;

function jsxText(chunk: string): boolean {
  if (!/[A-Za-z]/.test(chunk) || chunk.includes("{")) return false;
  if (/\/\/|\/\*|\b(?:const|return|function|import)\b/.test(chunk)) return false;
  return true;
}

/** Keep string literals and JSX text. Blank code, comments, and identifiers. */
function renderedCopy(source: string, prose: boolean): string {
  if (prose) {
    return source.replace(/<!--[\s\S]*?-->/g, (block) => block.replace(/[^\n]/g, " "));
  }
  let out = "";
  let i = 0;
  let state: "code" | "line" | "block" | "s" | "d" | "t" = "code";
  // Each `${` pushes a brace depth so a nested template can close and return here.
  const exprDepths: number[] = [];
  let brace = 0;
  while (i < source.length) {
    const c = source[i];
    const next = source[i + 1];
    if (state === "code") {
      if (c === "/" && next === "/") {
        state = "line";
        i += 2;
        continue;
      }
      if (c === "/" && next === "*") {
        state = "block";
        i += 2;
        continue;
      }
      if (c === "'") {
        state = "s";
        out += " ";
        i += 1;
        continue;
      }
      if (c === '"') {
        state = "d";
        out += " ";
        i += 1;
        continue;
      }
      if (c === "`") {
        state = "t";
        out += " ";
        i += 1;
        continue;
      }
      if (c === ">") {
        const rest = source.slice(i + 1);
        const close = rest.indexOf("<");
        if (close > 0 && jsxText(rest.slice(0, close))) {
          out += " ";
          out += rest.slice(0, close);
          i += 1 + close;
          continue;
        }
      }
      if (c === "{") {
        if (exprDepths.length > 0) exprDepths[exprDepths.length - 1] += 1;
        else brace += 1;
      } else if (c === "}") {
        if (exprDepths.length > 0) {
          exprDepths[exprDepths.length - 1] -= 1;
          if (exprDepths[exprDepths.length - 1] === 0) {
            exprDepths.pop();
            state = "t";
          }
        } else if (brace > 0) brace -= 1;
      }
      out += c === "\n" ? "\n" : " ";
      i += 1;
      continue;
    }
    if (state === "line") {
      if (c === "\n") {
        state = "code";
        out += "\n";
      }
      i += 1;
      continue;
    }
    if (state === "block") {
      if (c === "*" && next === "/") {
        state = "code";
        i += 2;
        continue;
      }
      out += c === "\n" ? "\n" : " ";
      i += 1;
      continue;
    }
    if (state === "t" && c === "$" && next === "{") {
      state = "code";
      exprDepths.push(1);
      out += "  ";
      i += 2;
      continue;
    }
    if (
      ((state === "s" && c === "'") || (state === "d" && c === '"') || (state === "t" && c === "`")) &&
      source[i - 1] !== "\\"
    ) {
      state = "code";
      out += " ";
      i += 1;
      continue;
    }
    out += c;
    i += 1;
  }
  return out;
}

function filesUnder(rel: string): string[] {
  const abs = path.join(ROOT, rel);
  let info;
  try {
    info = statSync(abs);
  } catch {
    return [];
  }
  if (info.isFile()) return [rel];
  const out: string[] = [];
  for (const name of readdirSync(abs)) {
    if (name === "node_modules" || name.startsWith(".")) continue;
    const child = path.join(rel, name);
    const childAbs = path.join(ROOT, child);
    if (statSync(childAbs).isDirectory()) out.push(...filesUnder(child));
    else if (EXTENSIONS.has(path.extname(name))) out.push(child);
  }
  return out;
}

function lineAt(text: string, index: number): string {
  const start = text.lastIndexOf("\n", index - 1) + 1;
  const end = text.indexOf("\n", index);
  return text.slice(start, end === -1 ? text.length : end);
}

function sentenceAt(text: string, index: number): string {
  let start = index;
  while (start > 0 && !/[.!?\n]/.test(text[start - 1]!)) start -= 1;
  let end = index;
  while (end < text.length && !/[.!?\n]/.test(text[end]!)) end += 1;
  return text.slice(start, end);
}

const hits: string[] = [];
const usedAllow = new Set<number>();

for (const rel of ROOTS.flatMap(filesUnder)) {
  const raw = readFileSync(path.join(ROOT, rel), "utf8");
  const prose = PROSE_EXTENSIONS.has(path.extname(rel));
  const text = renderedCopy(raw, prose);
  for (const rule of BANNED) {
    const flags = rule.pattern.flags.includes("g") ? rule.pattern.flags : `${rule.pattern.flags}g`;
    const re = new RegExp(rule.pattern.source, flags);
    for (const match of text.matchAll(re)) {
      const index = match.index ?? 0;
      if (rule.qualify && WINDOW_QUALIFIER.test(sentenceAt(text, index))) continue;
      const line = lineAt(text, index).trim();
      if (!line) continue;
      const allowed = ALLOWLIST.findIndex(
        (entry, entryIndex) =>
          entry.file === rel &&
          line.includes(entry.includes) &&
          usedAllow.add(entryIndex) === usedAllow,
      );
      if (allowed >= 0) continue;
      hits.push(`${rel}: ${rule.name}: ${line}`);
    }
  }
}

for (const [index, entry] of ALLOWLIST.entries()) {
  assert.ok(entry.why.trim().length > 0, `allowlist entry ${index} needs a one-line reason`);
  assert.ok(usedAllow.has(index), `allowlist entry is unused: ${entry.file} (${entry.why})`);
}

assertStateHubMetasAndRecordsEmail();

assert.deepEqual(hits, [], hits.join("\n"));

const kept = "3 citations on record in the last 3 years";
assert.equal(WINDOW_QUALIFIER.test(sentenceAt(kept, kept.indexOf("on record"))), true);
assert.equal(/\bon record\b/i.test("View the inspection record"), false);
assert.equal(/None on record/.test("No inspection date in the records we hold"), false);
const nearby = "The file is on record.\nCounts use the last 3 years.";
assert.equal(WINDOW_QUALIFIER.test(sentenceAt(nearby, nearby.indexOf("on record"))), false);
const windowed = "no citations in 3 yrs";
assert.equal(WINDOW_QUALIFIER.test(sentenceAt(windowed, windowed.indexOf("no citations"))), true);
const bare = 'const percentile = 1; const label = "ranked in the top";';
const masked = renderedCopy(bare, false);
assert.equal(/\bpercentile\b/i.test(masked), false);
assert.match(masked, /ranked in the top/);

// PA insights cannot render "immediate jeopardy". The kept URL slug is the
// only place that spelling remains, and it is stripped before the check.
// Pages outside this folder still use the phrase; those hits are reported
// separately and are not edited here.
const KEPT_SLUG = "pa-rural-home-highest-immediate-jeopardy";
const PA_INSIGHT_FILES = [
  ...filesUnder("src/app/pennsylvania/insights"),
  "src/lib/stateHubConfigs/pa.ts",
  "src/lib/content/articleRegistry.ts",
  "src/lib/llms/buildLlmsTxt.ts",
  "src/lib/content/articleThumbnails.ts",
];
const ijHits: string[] = [];
for (const rel of PA_INSIGHT_FILES) {
  const raw = readFileSync(path.join(ROOT, rel), "utf8").replaceAll(KEPT_SLUG, "");
  const text = renderedCopy(raw, path.extname(rel) === ".md");
  const re = /immediate[-\s]jeopardy/gi;
  for (const match of text.matchAll(re)) {
    const line = lineAt(text, match.index ?? 0).trim();
    if (line) ijHits.push(`${rel}: ${line}`);
  }
}
assert.deepEqual(ijHits, [], ijHits.join("\n"));

const DISTINCTION =
  "This page covers the PA DHS personal care home, license 40624, and a separate nursing home with the same name on that campus is licensed by PA DOH and not covered here.";

async function assertPennHighlandsHtml(): Promise<void> {
  // SiteNav's count read returns immediately when no Supabase env is set.
  // This fixture does not open a database connection.
  const { prelude } = await prerender(createElement(PennHighlandsPage));
  const pennHtml = await new Response(prelude).text();
  assert.ok(pennHtml.includes(DISTINCTION));
  assert.ok(pennHtml.includes("<h1"));
  assert.ok(pennHtml.includes("Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records"));
  assert.ok(
    pennHtml.includes(
      "https://www.humanservices.dhs.pa.gov/HUMAN_SERVICE_PROVIDER_DIRECTORY/Home/AzureInspVioltnReprtSearchResults?id=40624&amp;facilityName=PENN%20HIGHLANDS%20JEFFERSON%20MANOR%20P.%20C.",
    ),
  );
  // The kept URL is percent-encoded in the share links, so strip the slug
  // itself. The site footer link to the nursing-home explainer is chrome.
  const pennProse = pennHtml
    .replaceAll("pa-rural-home-highest-immediate-jeopardy", "")
    .replaceAll("rural-care-home-dusk-isolation.png", "")
    .replaceAll("/library/memory-care-vs-nursing-home", "")
    .replaceAll("vs. nursing home", "");
  for (const banned of [
    "highest",
    "more than any other",
    "jeopardy",
    "rural",
    "north-central",
    "since 2002",
  ]) {
    assert.equal(pennProse.toLowerCase().includes(banned), false, banned);
  }
  // The one required sentence names the separate PA DOH nursing home.
  // After that sentence is removed, the personal care home is not called one.
  const withoutDistinction = pennProse.replaceAll(DISTINCTION, "");
  assert.equal(/nursing[-\s]home/i.test(withoutDistinction), false);
}

const SIZE_PHRASE = /immediate[-\s]jeopardy|\bIJ\b|severe citations?|\bsever(e|ity)\b|\bserious\b/i;

function storyCard(raw: string): string {
  const lines = raw.split("\n");
  const idx = lines.findIndex((line) => line.includes("bigger-not-safer"));
  if (idx < 0) return "";
  let start = idx;
  while (start > 0 && !/^\s*\{/.test(lines[start]!)) start -= 1;
  if (!/^\s*\{/.test(lines[start] ?? "")) return lines[idx] ?? "";
  let end = idx;
  while (end < lines.length - 1 && !/^\s*\}/.test(lines[end]!)) end += 1;
  if (start === idx) return lines[idx] ?? "";
  return lines.slice(start, end + 1).join("\n");
}

function assertFacilitySizeCopy(): void {
  const files = [
    ...filesUnder("src/app/pennsylvania/insights/bigger-not-safer"),
    "src/app/pennsylvania/insights/page.tsx",
    "src/lib/stateHubConfigs/pa.ts",
    "src/lib/content/articleRegistry.ts",
    "src/lib/llms/buildLlmsTxt.ts",
  ];
  const hits: string[] = [];
  for (const rel of files) {
    const raw = readFileSync(path.join(ROOT, rel), "utf8");
    const aroundStory = rel.includes("/bigger-not-safer/") ? raw : storyCard(raw);
    const text = renderedCopy(aroundStory, false).replaceAll(KEPT_SLUG, "");
    const re = new RegExp(SIZE_PHRASE.source, "gi");
    for (const match of text.matchAll(re)) {
      const line = lineAt(text, match.index ?? 0).trim();
      if (line) hits.push(`${rel}: ${line}`);
    }
  }
  assert.deepEqual(hits, [], hits.join("\n"));
}

async function assertFacilitySizeHtml(): Promise<void> {
  const { prelude } = await prerender(createElement(FacilitySizePage));
  const html = await new Response(prelude).text();
  const mainStart = html.indexOf("<main");
  const mainEnd = html.indexOf("</main>");
  const main = mainStart >= 0 && mainEnd > mainStart ? html.slice(mainStart, mainEnd) : html;
  assert.equal(SIZE_PHRASE.test(main), false, main.match(SIZE_PHRASE)?.[0]);
  assert.ok(main.includes("Facility size and PA DHS inspection records"));
  assert.ok(main.includes("55 Pa Code Chapter 2600"));
  assert.ok(main.includes("Chapter 2800"));
}

assertFacilitySizeCopy();

// This page used to say StarlynnCare takes no referral fees or commissions.
// Blake asked that claim off this page. The check stays on this file because
// another branch owns the same words elsewhere.
function assertRatingsPageHasNoCommissionClaim(): void {
  const rel = "src/app/memory-care-facility-ratings/page.tsx";
  const text = renderedCopy(readFileSync(path.join(ROOT, rel), "utf8"), false);
  const hits: string[] = [];
  for (const word of ["referral", "commission"]) {
    const re = new RegExp(word, "gi");
    for (const match of text.matchAll(re)) {
      const line = lineAt(text, match.index ?? 0).trim();
      if (line) hits.push(`${rel}: ${word}: ${line}`);
    }
  }
  assert.deepEqual(hits, [], hits.join("\n"));
}

assertRatingsPageHasNoCommissionClaim();

// A count of 1 has to read as one home and one deficiency. The commission
// clause stays out of every state branch and the records email. The hub
// date is a facility-row timestamp, so it stays out. "Independent {regulator} data." stays.
function assertStateHubMetasAndRecordsEmail(): void {
  assert.equal(
    ALLOWLIST.some((entry) => entry.includes === "no commissions" || entry.why.includes("separate PR")),
    false,
  );
  const blanked = renderedCopy("const s = `Independent ${reg} data, no commissions`;", false);
  assert.match(blanked, /no commissions/);
  assert.ok(BANNED.some((rule) => rule.pattern.test("no commissions")));
  assert.ok(BANNED.some((rule) => rule.pattern.test("referral commissions")));
  assert.ok(BANNED.some((rule) => rule.pattern.test("referral fee")));
  assert.ok(BANNED.some((rule) => rule.pattern.test("lead fee")));
  assert.ok(BANNED.some((rule) => rule.pattern.test("paid placement")));

  const metaSrc = readFileSync(path.join(ROOT, "src/lib/seo/meta.ts"), "utf8");
  const start = metaSrc.indexOf("export function buildStateHubDescription");
  const next = metaSrc.indexOf("\nexport function ", start + 10);
  const fn = metaSrc.slice(start, next === -1 ? metaSrc.length : next);
  assert.equal(/no commissions|refreshed/i.test(fn), false, fn);

  const claim =
    /no commissions|no referral commissions or paid placement|referral commissions|paid placement/i;

  function hub(code: string, name: string, homes: number, severe: number, nursing = 0): string {
    const text = buildStateHubDescription({
      stateCode: code,
      stateName: name,
      regulatorAbbr: REGULATOR_ABBR[code] ?? "state",
      facilityCount: homes,
      severeCount: severe,
      nursingHomeCount: nursing,
      cmsRecords: nursing > 0,
    });
    assert.ok(text, `${code} ${homes}/${severe}`);
    assert.equal(/\s{2,}/.test(text), false, text);
    assert.equal(/,\s*\./.test(text), false, text);
    assert.equal(/,\s*$/.test(text), false, text);
    assert.equal(claim.test(text), false, text);
    assert.equal(/refreshed/i.test(text), false, text);
    const clipped = clipMetaDescription(text);
    assert.equal(claim.test(clipped), false, clipped);
    assert.equal(/refreshed/i.test(clipped), false, clipped);
    assert.equal(/\s{2,}/.test(clipped), false, clipped);
    return text;
  }

  // Arizona also publishes Personal Care homes, so the count is not a Directed Care count.
  assert.equal(
    hub("AZ", "Arizona", 1, 1),
    "1 licensed assisted living home across Arizona, with Directed Care licenses labeled. 1 severe deficiency in the last 24 months (ADHS). Independent ADHS data.",
  );
  assert.equal(
    hub("AZ", "Arizona", 2, 3),
    "2 licensed assisted living homes across Arizona, with Directed Care licenses labeled. 3 severe deficiencies in the last 24 months (ADHS). Independent ADHS data.",
  );
  // Washington and Pennsylvania publish nursing homes. The description once called
  // all 946 Pennsylvania homes "PCH and ALR" when 589 were nursing homes.
  assert.equal(
    hub("WA", "Washington", 1, 1),
    "1 licensed home across Washington. 1 severe deficiency in the last 24 months (DSHS). Independent DSHS data.",
  );
  assert.equal(
    hub("WA", "Washington", 10, 2, 4),
    "10 licensed homes across Washington: 6 assisted living and adult family homes, 4 nursing homes. 2 severe deficiencies in the last 24 months (DSHS, CMS). Independent DSHS data.",
  );
  assert.equal(
    hub("PA", "Pennsylvania", 1, 9),
    "Pennsylvania personal care home license search and inspection records. 1 licensed home on file. Official lookup is the DHS provider directory; we publish the inspection record. Independent PA DHS data.",
  );
  assert.equal(
    hub("PA", "Pennsylvania", 946, 0, 589),
    "Pennsylvania personal care home license search and inspection records. 946 licensed homes on file: 357 personal care and assisted living, 589 nursing homes. Official lookup is the DHS provider directory; we publish the inspection record. Independent PA DHS data.",
  );
  assert.match(clipMetaDescription(hub("PA", "Pennsylvania", 946, 0, 589)), /589 nursing homes\.$/);
  assert.equal(
    hub("CO", "Colorado", 1, 1),
    "1 licensed home across Colorado. Assisted living records are from CDPHE. Nursing homes are from CMS. The two are not ranked together.",
  );
  assert.equal(
    hub("CO", "Colorado", 6, 0),
    "6 licensed homes across Colorado. Assisted living records are from CDPHE. Nursing homes are from CMS. The two are not ranked together.",
  );

  for (const state of STATES) {
    if (state.code === "AZ" || state.code === "WA" || state.code === "PA" || state.code === "CO") continue;
    const reg = REGULATOR_ABBR[state.code] ?? "state";
    const one = hub(state.code, state.name, 1, 1);
    const many = hub(state.code, state.name, 5, 0);
    assert.equal(one, `1 licensed care home across ${state.name}. 1 severe deficiency in the last 24 months (${reg}). Independent ${reg} data.`);
    assert.equal(many, `5 licensed care homes across ${state.name}. 0 severe deficiencies in the last 24 months (${reg}). Independent ${reg} data.`);
    assert.equal(/0 citations|no citations/i.test(`${one} ${many}`), false, state.code);
  }

  assert.equal(
    buildStateHubDescription({
      stateCode: "TX",
      stateName: "Texas",
      regulatorAbbr: "HHSC",
      facilityCount: 0,
      severeCount: 0,
    }),
    null,
  );

  const records = readFileSync(path.join(ROOT, "src/lib/email/templates/records-email.mjml"), "utf8");
  assert.match(records, /Sources: state licensing portals and verified public records\./);
  assert.equal(
    records.includes("StarlynnCare receives no referral commissions or paid placement from facilities."),
    false,
  );
  assert.equal(claim.test(records), false);
}

assertPennHighlandsHtml()
  .then(() => assertFacilitySizeHtml())
  .then(() => {
    console.log(`banned copy: ok (${ALLOWLIST.length} allowlist)`);
  })
  .catch((error: unknown) => {
    console.error(error);
    process.exit(1);
  });
