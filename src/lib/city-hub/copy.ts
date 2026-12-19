import { pluralize, pluralWord } from "@/lib/copy/pluralize";
import type { Region } from "@/lib/regions";
import { clipMetaDescription } from "@/lib/seo/meta";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import type { CityHubGlance } from "@/lib/city-hub/stats";
import { hasReliable12MonthWindow } from "@/lib/city-hub/findings";
import type { FaqPair } from "@/lib/content/cityFaqs";
import { canonicalFor } from "@/lib/seo/canonical";

const TITLE_MAX = 60;

/** Homes left off a city list. The last sentence is only some small Arizona homes. */
export const EXCLUDED_HOMES_FOOTNOTE =
  "Licensed homes left off this list under the listing rules. An inspection may be missing from the records we hold. Some Arizona homes of 10 beds or fewer stay off this list under the listing rules.";

function cityHomes(count: number, city: string): string {
  return pluralize(count, `${city} home`, `${city} homes`);
}

function clipTitle(s: string): string {
  if (s.length <= TITLE_MAX) return s;
  const cut = s.slice(0, TITLE_MAX);
  const lastSpace = cut.lastIndexOf(" ");
  return (lastSpace > TITLE_MAX * 0.6 ? cut.slice(0, lastSpace) : cut).trimEnd() + "…";
}

/**
 * Titles that used to lead with a subset count (memory care, or Minnesota's
 * dementia-license tally) now lead with the listed count. The parenthetical
 * is used only when it fits; every later candidate also uses that count.
 * Arizona, Washington, and Pennsylvania already led with the listed count.
 */
function withIndefiniteArticle(noun: string): string {
  const word = noun.trim();
  if (!word) return word;
  return /^[aeiou]/i.test(word) ? `an ${word}` : `a ${word}`;
}

function listedHomeTitles(
  name: string,
  code: string,
  n: number,
  _mc: number,
  shorter: string[],
): string[] {
  const licensed = `${name}, ${code}: Inspection Records for ${pluralize(n, "Licensed Home", "Licensed Homes")}`;
  return [licensed, ...shorter];
}

export function cityHubTitle(
  region: Region,
  listedCount: number,
  extras?: { dementiaLicenseCount?: number; memoryCareCount?: number },
): string {
  const code = region.state.code;
  const n = listedCount;
  const name = region.name;
  const mc = extras?.memoryCareCount ?? n;
  const homesFallback = `${name}, ${code}: ${pluralize(n, "Home", "Homes")} — Inspection Records`;
  const candidates =
    code === "AZ"
      ? [
          `${name}, AZ: ${pluralize(n, "Licensed Home", "Licensed Homes")} — Inspection Records`,
          `${name}, AZ: ${pluralize(n, "Licensed Home", "Licensed Homes")}`,
          `${name}, AZ: ${pluralize(n, "Home", "Homes")}`,
        ]
      : code === "WA"
        ? [
            `${name}, WA: ${pluralize(n, "Home", "Homes")} and Their Inspection Records`,
            `${name}, WA: Inspection Records for ${pluralize(n, "Home", "Homes")}`,
            `${name}, WA: ${pluralize(n, "Home", "Homes")} — Inspection Records`,
          ]
        : code === "PA"
          ? [
              `${name}, PA: ${pluralize(n, "Home", "Homes")} and Their Inspection Records`,
              `${name}, PA: Inspection Records for ${pluralize(n, "Licensed Home", "Licensed Homes")}`,
              `${name}, PA: ${pluralize(n, "Home", "Homes")} — Inspection Records`,
              `${name}, PA: ${pluralize(n, "Home", "Homes")}`,
            ]
          : code === "MN"
            ? listedHomeTitles(name, code, n, mc, [`${name}, MN: MDH Records for ${pluralize(n, "Home", "Homes")}`])
            : code === "CA" || code === "MO" || code === "OR"
              ? listedHomeTitles(name, code, n, mc, [homesFallback])
              : listedHomeTitles(name, code, n, mc, [
                  homesFallback,
                  `Memory Care in ${name}, ${code}`,
                ]);
  return clipTitle(candidates.find((c) => c.length <= TITLE_MAX) ?? candidates.at(-1)!);
}

/**
 * City-hub lede. The count sentence keeps the regulator line that already
 * followed it on the page. The memory-care clause is only for states whose
 * list mixes a recorded memory-care subset into the full publishable set.
 * Arizona, Washington, Pennsylvania, and Texas do not get that clause.
 */
const NO_MEMORY_CARE_CLAUSE = new Set(["AZ", "WA", "PA", "TX"]);

/** True when a city sentence may name the memory-care count. Zero stays unstated. */
export function memoryCareCountClause(stateCode: string, memoryCareCount: number): boolean {
  return memoryCareCount > 0 && !NO_MEMORY_CARE_CLAUSE.has(stateCode.toUpperCase());
}

/**
 * Citation count for a city meta sentence.
 * A sentence that names memory care uses the memory-care subset.
 * A sentence about the full list, including Arizona, uses every listed home.
 */
export function cityHubMetaWithCitation(
  stateCode: string,
  memoryCareCount: number,
  listedWithCitation: number,
  memoryCareWithCitation: number,
): number {
  return memoryCareCountClause(stateCode, memoryCareCount)
    ? memoryCareWithCitation
    : listedWithCitation;
}

export function cityHubLede(
  listedCount: number,
  memoryCareCount: number,
  regulatorAbbr: string,
  stateCode = "",
): string {
  const withClause = memoryCareCountClause(stateCode, memoryCareCount);
  const count =
    listedCount <= 0
      ? ""
      : withClause
        ? `${pluralize(listedCount, "licensed home")}, including ${memoryCareCount} with memory care on record. `
        : `${pluralize(listedCount, "licensed home")}. `;
  return `${count}Every citation comes from ${regulatorAbbr} primary data.`;
}

export function cityHubH1(
  region: Region,
  listedCount: number,
  memoryCareCount?: number,
): string {
  const setting = careSettingCopy(region.state.code);
  const st = region.state.code;
  const city = region.name;
  if (listedCount <= 0) {
    return `${setting.h1Topic} in ${city}, ${st}: state inspection records`;
  }
  // A zero memory-care count keeps the licensed-homes topic. The number is
  // always the listed count, the same n as the title and lede.
  const topic = memoryCareCount === 0 ? "Licensed homes" : setting.h1Topic;
  return `${topic} in ${city}, ${st}: state inspection records for ${pluralize(listedCount, "home")}`;
}

export function cityHubMetaDescription(input: {
  region: Region;
  listedCount: number;
  withCitation: number;
  homesWithSeriousLast12?: number;
  homesWithTypeALast12?: number;
  regulatorAbbr: string;
  memoryCareCount?: number;
}): string {
  const {
    region,
    listedCount,
    withCitation,
    homesWithSeriousLast12,
    homesWithTypeALast12,
    regulatorAbbr,
  } = input;
  const city = region.name;
  const code = region.state.code;
  const setting = careSettingCopy(code);
  const n = listedCount;
  const mc = input.memoryCareCount ?? n;
  const aside = mc > 0 ? `, including ${mc} with memory care` : "";

  let text: string;
  if (input.memoryCareCount === 0 && listedCount > 0) {
    text = `Compare ${pluralize(n, "licensed home")} in ${city} by ${regulatorAbbr} inspection record.`;
  } else if (code === "AZ") {
    const serious =
      homesWithSeriousLast12 != null && homesWithSeriousLast12 > 0
        ? `; ${homesWithSeriousLast12} had a serious citation in the last 12 months`
        : "";
    const cited =
      withCitation > 0
        ? ` ${withCitation} have a citation on file${serious}.`
        : serious
          ? ` ${serious.slice(2)}.`
          : "";
    text = `Compare ${pluralize(n, "licensed home")} in ${city} by Arizona inspection record.${cited}`;
  } else if (code === "WA") {
    text = `Compare ${pluralize(n, "licensed home")} in ${city}, using ${regulatorAbbr} inspection records.`;
  } else if (code === "PA") {
    text = `Compare ${pluralize(n, "licensed home")} in ${city} by PA DHS inspection record.`;
  } else if (code === "TX") {
    text = `${pluralize(n, "licensed home")} in ${city}. HHSC inspection records.`;
  } else if (code === "CA") {
    const head = `${pluralize(n, "licensed home")} in ${city}${aside}. `;
    const fact =
      homesWithTypeALast12 != null && homesWithTypeALast12 > 0
        ? `${homesWithTypeALast12} got a Type A citation in the past year. `
        : withCitation > 0
          ? `${withCitation} of the homes with memory care have a CDSS citation on file. `
          : "";
    text = `${head}${fact}Compare CDSS inspection records, citations and listed prices.`;
  } else if (code === "MN") {
    text = `Compare ${n} ${city} assisted living homes${aside}. MDH license and inspection record.`;
  } else if (code === "MO") {
    const cited =
      withCitation > 0
        ? `${withCitation} of the homes with memory care have a Missouri DHSS citation on file. `
        : "";
    text = `${pluralize(n, "licensed home")} in ${city}${aside}. ${cited}Compare citations, inspection dates and care levels.`;
  } else if (code === "OR") {
    const cited =
      withCitation === mc && mc > 0
        ? "Every home with memory care here has an Oregon DHS citation on file. "
        : withCitation > 0
          ? `${withCitation} of the homes with memory care have an Oregon DHS citation on file. `
          : "";
    text = `${pluralize(n, "licensed home")} in ${city}${aside}. ${cited}Compare violations, inspection dates and license type.`;
  } else {
    text = `${pluralize(n, setting.hubNoun.replace(/homes$/, "home"), setting.hubNoun)} in ${city}${aside}. ${regulatorAbbr} inspection records. ${withCitation > 0 ? `${withCitation} of the homes with memory care have citations on file.` : "Includes the citation history we hold."}`;
  }
  return clipMetaDescription(text);
}

function monthYear(iso: string | null): string | null {
  if (!iso) return null;
  const d = new Date(`${iso}T12:00:00Z`);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
}

export type CityDirectAnswerCost = {
  low: string;
  high: string;
  homes: number;
} | null;

export function cityDirectAnswer(input: {
  region: Region;
  glance: CityHubGlance;
  regulatorAbbr: string;
  listedPrice?: CityDirectAnswerCost;
}): { q: string; a: string } {
  const { region, glance, regulatorAbbr, listedPrice } = input;
  const city = region.name;
  const st = region.state.code;
  const setting = careSettingCopy(st);
  const n = glance.listedCount;
  const small = glance.size.lte6 + glance.size.from7to10;
  const large = glance.size.gte11;
  const through = monthYear(glance.newestInspection);

  if (st === "AZ") {
    const recent: string[] = [];
    if (glance.inspectionsLast12 > 0) {
      recent.push(`state inspectors visited ${city} homes ${glance.inspectionsLast12} times`);
    }
    if (glance.citationsLast12 > 0) {
      recent.push(`wrote ${pluralize(glance.citationsLast12, "citation")}`);
    }
    if (glance.homesWithSeriousLast12 > 0) {
      recent.push(`${pluralize(glance.homesWithSeriousLast12, "home")} received a serious citation`);
    }
    const recentSentence = recent.length > 0 ? ` Over the last 12 months ${recent.join("; ")}.` : "";
    return {
      q: `How many licensed homes are in ${city}, ${st}?`,
      a: `Arizona lists ${pluralize(n, "licensed home")} in ${city} with a public inspection record on this page. Directed Care is one assisted-living license level under A.A.C. R9-10-816. It authorizes memory care services. It is not the only license on this list, and it is not a claim that a given home runs a dedicated secured memory-care unit. Most are small: ${small} have 10 beds or fewer, and ${large} have 11 or more.${recentSentence}`,
    };
  }

  if (st === "WA") {
    const sdc =
      glance.sdcCount > 0
        ? ` Only facilities with a DSHS Specialized Dementia Care contract can accept Medicaid for dementia care; ${cityHomes(glance.sdcCount, city)} on this page ${glance.sdcCount === 1 ? "has" : "have"} one.`
        : "";
    return {
      q: `How do I check ${withIndefiniteArticle(city)} dementia care community?`,
      a: `${regulatorAbbr} inspects every assisted living facility and adult family home. StarlynnCare lists ${pluralize(n, "licensed home")} in ${city}, ${large} of them larger assisted living communities, with every ${regulatorAbbr} inspection and citation on file.${sdc}`,
    };
  }

  if (st === "PA") {
    const pch = glance.pchCount;
    const alr = glance.alrCount;
    return {
      q: `How do I compare dementia care homes in ${city}?`,
      a: `This page lists ${n} ${city}-area homes with a public PA DHS inspection record — ${pch} Personal Care Homes and ${alr} Assisted Living Residences among those with a license type on file. ${setting.licenseExplainer}${
        glance.withCitation > 0
          ? ` ${glance.withCitation} of ${n} listed homes have at least one citation on file.`
          : ""
      }${
        glance.citationsLast12 > 0
          ? ` Inspectors wrote ${pluralize(glance.citationsLast12, "citation")} in the last 12 months.`
          : ""
      }`,
    };
  }

  if (st === "CA") {
    const price = listedPrice
      ? ` Listed prices run ${listedPrice.low} to ${listedPrice.high} a month (middle half of ${pluralize(listedPrice.homes, "home")} with a listed price).`
      : "";
    return {
      // The list mixes RCFEs and nursing homes, so the question names any listed home.
      q: `How do I check ${withIndefiniteArticle(city)} care home's inspection record?`,
      a: `A listed California home holds an RCFE, RCFE-CCRC, or Residential Care Elderly license, or it is a nursing home. Memory care is a label on that home's own record.${
        glance.withCitation > 0
          ? ` Of the ${cityHomes(n, city)} on this page, ${glance.withCitation} have a citation on file.`
          : ""
      }${
        glance.citationsLast12 > 0
          ? ` In the last 12 months inspectors wrote ${pluralize(glance.citationsLast12, "citation")} here${
              glance.typeALast12 > 0
                ? `, ${glance.typeALast12} of them Type A (immediate health or safety risk), at ${pluralize(glance.homesWithTypeALast12, "home")}`
                : ""
            }.`
          : ""
      }${price}`,
    };
  }

  if (st === "MN") {
    const aldc = glance.dementiaLicenseCount;
    return {
      q: `How do I check ${withIndefiniteArticle(city)} memory care home?`,
      a: `In Minnesota, memory care needs an Assisted Living with Dementia Care license from the Minnesota Department of Health (Minn. Stat. ch. 144G).${aldc > 0 ? ` ${aldc} of the ${cityHomes(n, city)} on this page hold that license.` : ""}${
        glance.withCitation > 0 ? ` ${glance.withCitation} have an MDH finding on file.` : ""
      }${
        glance.citationsLast12 > 0
          ? ` ${glance.citationsLast12} findings are dated in the last 12 months.`
          : ""
      } Check each home's last inspection date.`,
    };
  }

  if (st === "MO") {
    const perHome =
      n > 0 && glance.citationsLast36 > 0
        ? (glance.citationsLast36 / n).toFixed(1)
        : null;
    const throughClause = through ? ` Inspection records on file run through ${through}.` : "";
    const perHomeClause = perHome
      ? ` Over the last three years inspectors wrote ${pluralize(glance.citationsLast36, "citation")} at these homes, ${perHome} per home.`
      : "";
    return {
      q: `How do I check ${withIndefiniteArticle(city)} memory care home?`,
      a: `In Missouri, memory care is provided in licensed assisted living and residential care facilities inspected by the Department of Health and Senior Services (DHSS).${
        glance.withCitation > 0
          ? ` ${glance.withCitation} of the ${cityHomes(n, city)} on this page have at least one DHSS citation on file.`
          : ""
      }${perHomeClause}${throughClause}`,
    };
  }

  if (st === "OR") {
    const top =
      glance.topCitedLast12Name && glance.topCitedLast12Count > 0
        ? `, ${glance.topCitedLast12Count} of them at one visit to ${glance.topCitedLast12Name}`
        : "";
    return {
      q: `How do I check ${withIndefiniteArticle(city)} memory care home?`,
      a: `In Oregon, a home needs a Memory Care Endorsement from the Department of Human Services to offer memory care. Most are licensed residential care facilities (RCFs).${
        glance.withCitation > 0
          ? ` ${glance.withCitation === n && n > 0 ? `All ${n}` : `${glance.withCitation} of the ${n}`} homes on this page have at least one citation on file.`
          : ""
      }${
        glance.citationsLast12 > 0
          ? ` In the last 12 months, inspectors recorded ${pluralize(glance.citationsLast12, "citation")} at these homes${top}.`
          : ""
      } Oregon publishes every report on its Long-Term Care Licensing site.`,
    };
  }

  return {
    q: `How many ${setting.hubNoun} are in ${city}?`,
    a: `StarlynnCare lists ${pluralize(n, setting.hubNoun.replace(/homes$/, "home"), setting.hubNoun)} in ${city} with a public inspection record.${
      glance.withCitation > 0
        ? ` ${glance.withCitation} (${glance.withCitationPct}%) have a citation on file.`
        : ""
    } ${setting.licenseExplainer}`,
  };
}

export function cityFaqExtras(input: {
  region: Region;
  glance: CityHubGlance;
}): FaqPair[] {
  const { region, glance } = input;
  const city = region.name;
  const st = region.state.code;
  const extras: FaqPair[] = [];

  if (st === "AZ") {
    extras.push(
      {
        q: `What is the difference between assisted living and memory care in Arizona?`,
        a: `Arizona licenses assisted living as homes (ALH, up to 10 residents) or centers (ALC, 11 or more), each at a care level: Supervisory, Personal, or Directed Care. Licensed for Directed Care means Arizona authorizes the home to provide memory care services under A.A.C. R9-10-816 (policies, wandering safeguards, a medical-practitioner evaluation, and eight hours of staff training). HB2764 directed ADHS to write those standards for Directed Care homes; it did not create a separate Memory Care subclass. See <a href="${canonicalFor("/arizona/memory-care-licensing")}" class="text-teal underline underline-offset-4">Arizona memory care licensing</a>.`,
      },
      {
        q: `How do you pay for Directed Care with ALTCS in ${city}?`,
        a: `Arizona Long Term Care System (ALTCS) can fund residential care in a Directed Care ALH or ALC for eligible residents through contracted managed care organizations. Not every ${city} home accepts ALTCS, and bed availability changes. Ask the home about its contract status, and contact AHCCCS for eligibility.`,
      },
      {
        q: `How do I check ${withIndefiniteArticle(city)} home's inspection record?`,
        a: `Every profile on this page links to AZ Care Check, the ADHS consumer portal. You can also search by name or license number at azcarecheck.azdhs.gov. StarlynnCare lists ${pluralize(glance.listedCount, "licensed home")} in ${city} with a public record${glance.withCitation > 0 ? `; ${glance.withCitation} have at least one citation on file` : ""}.`,
      },
    );
  }

  if (st === "WA") {
    extras.push(
      {
        q: `What is an adult family home in Washington?`,
        a: `An adult family home (AFH) is a DSHS-licensed residence for two to six people, often in a regular house. Assisted living facilities are larger. Of the ${cityHomes(glance.listedCount, city)} listed here, ${glance.size.lte6} have 6 beds or fewer. An AFH license is not a Specialized Dementia Care contract.`,
      },
      {
        q: `What does Memory Care Certified mean in Washington?`,
        a: `StarlynnCare calls a Washington home memory care only when DSHS lists a Specialized Dementia Care contract or Memory Care Certified status, or the operator's own page for that address describes a memory-care program. A home labeled “Confirmed: accepts residents with dementia” told StarlynnCare it takes residents with dementia and has no secured unit. A home labeled “Dementia credential” is an adult family home whose staff completed state dementia training. That credential does not confirm the home currently accepts residents with dementia. Neither label is a secured or dedicated unit, and we don't count it as memory care.`,
      },
    );
  }

  if (st === "PA") {
    extras.push(
      {
        q: `Does Medicare pay for assisted living in Pennsylvania?`,
        a: `Medicare does not pay room and board in a Personal Care Home or Assisted Living Residence. It may cover short skilled-nursing stays in a certified nursing facility. Pennsylvania Medical Assistance can fund some personal-care services through HealthChoices for eligible residents, but not the daily base rate. Ask each ${city} home which programs it accepts.`,
      },
      {
        q: `How do I read a PA personal care home inspection?`,
        a: `PA DHS OLTL cites Personal Care Homes under 55 Pa Code Chapter 2600 and Assisted Living Residences under Chapter 2800. Typical labels are Citation, Civil Money Penalty, Provisional License, Substantiated Abuse, and Revocation. Immediate Jeopardy is a CMS nursing-home term; StarlynnCare does not apply it to a 55 Pa Code finding. Each profile links to the DHS record.`,
      },
    );
  }

  if (st === "CA") {
    extras.push({
      q: `What is a Type A citation?`,
      a: `A Type A deficiency is CDSS's most serious class: an immediate risk to health or safety. Type B is a lesser violation.${glance.homesWithTypeALast12 > 0 ? ` Of the ${cityHomes(glance.listedCount, city)} on this page, ${glance.homesWithTypeALast12} had a Type A citation in the last 12 months.` : ""} Each profile links to the CDSS record.`,
    });
  }

  if (st === "MN") {
    extras.push({
      q: `What is an ALDC license?`,
      a: `Assisted Living with Dementia Care (ALDC) is Minnesota's dementia-care license under Minn. Stat. ch. 144G, issued by the Minnesota Department of Health. It requires dementia-trained staff, individualized programming, and a secured environment where clinically indicated.${glance.dementiaLicenseCount > 0 ? ` ${glance.dementiaLicenseCount} of the ${cityHomes(glance.listedCount, city)} on this page hold that license.` : ""} Homes licensed only as assisted living (AL) are labeled separately and are not counted as licensed memory care.`,
    });
  }

  if (st === "MO") {
    extras.push(
      {
        q: `What is an Alzheimer's special care unit in Missouri?`,
        a: `Missouri does not issue a separate memory-care license. A facility that specializes in, advertises, or represents itself as providing Alzheimer's or dementia care must file an Alzheimer's Special Care Services Disclosure under RSMo §198.510 (Form MO 580-2637). ALF vs RCF is the DHSS level of care on the license (19 CSR 30). StarlynnCare shows that level when it is on the row.`,
      },
      {
        q: `How do I read a DHSS inspection report?`,
        a: `Missouri DHSS cites assisted living and residential care under 19 CSR 30. Class I is the most serious class, then Class II, then Class III. Stored severity numbers on some rows do not match that order, so this page does not treat a high severity number as "serious." Each profile links to the DHSS record. Inspection records on file for ${city} run through ${monthYear(glance.newestInspection) ?? "the latest visit we stored"}.`,
      },
    );
  }

  if (st === "OR") {
    extras.push({
      q: `What is a Consumer Summary Statement?`,
      a: `Oregon requires a Consumer Summary Statement for assisted living and residential care homes that offer memory care. It is the facility's own description of services, staffing, and the Memory Care Endorsement program, filed with DHS Long-Term Care Licensing. It is the operator's statement, not a state inspection finding. Each profile links to the Oregon LTC Licensing site where that packet is published.`,
    });
  }

  return extras;
}

export function cityGlanceStats(
  region: Region,
  glance: CityHubGlance,
  src: string,
): Array<{ n: string; label: string; src: string; delta?: string }> {
  const city = region.name;
  const setting = careSettingCopy(region.state.code);
  const items: Array<{ n: string; label: string; src: string; delta?: string }> = [
    {
      n: String(glance.listedCount),
      label: `${pluralWord(glance.listedCount, setting.hubNoun.replace(/homes$/, "home"), setting.hubNoun)} listed in ${city}`,
      src,
    },
  ];
  if (glance.bedsTotal > 0) {
    items.push({
      n: glance.bedsTotal.toLocaleString("en-US"),
      label: "Licensed beds among listed homes",
      src,
    });
  }
  if (glance.zipCount > 0) {
    items.push({
      n: String(glance.zipCount),
      label: `ZIP codes represented in ${city}`,
      src,
    });
  }
  if (glance.withCitation > 0) {
    items.push({
      n: `${glance.withCitationPct}%`,
      label: "Listed homes with at least one citation on file",
      src,
      delta: `${glance.withCitation} of ${glance.listedCount}`,
    });
  }
  const showSerious =
    glance.severityMeasured &&
    hasReliable12MonthWindow(glance.inspectionsLast12) &&
    glance.seriousLast12 > 0;
  if (showSerious) {
    items.push({
      n: String(glance.seriousLast12),
      label: `${pluralWord(glance.seriousLast12, "Serious citation", "Serious citations")} in the last 12 months`,
      src,
      delta:
        glance.homesWithSeriousLast12 > 0
          ? `at ${pluralize(glance.homesWithSeriousLast12, "home")}`
          : undefined,
    });
  } else if (!glance.severityMeasured && region.state.code === "OR") {
    items.push({
      n: glance.citationsLast12 > 0 ? String(glance.citationsLast12) : "—",
      label: `${pluralWord(glance.citationsLast12, "Oregon DHS citation", "Oregon DHS citations")} in the last 12 months (severity is not in the records we hold)`,
      src,
    });
  }
  return items;
}

// ─────────────────────────────────────────────────────────────────────────────
// Memory care list pages (/{state}/memory-care, /{state}/{place}/memory-care)
// ─────────────────────────────────────────────────────────────────────────────

/** Place title. Every count is the number of homes listed on the page. */
export function memoryCareListTitle(placeName: string, stateCode: string, n: number): string {
  const homes = pluralize(n, "Home", "Homes");
  const candidates = [
    `Memory Care in ${placeName}, ${stateCode}: Inspection Records for ${homes}`,
    `Memory Care in ${placeName}, ${stateCode}: ${homes} and Their Records`,
    `Memory Care in ${placeName}, ${stateCode}: ${homes}`,
    `Memory Care in ${placeName}, ${stateCode}`,
  ];
  return clipTitle(candidates.find((c) => c.length <= TITLE_MAX) ?? candidates.at(-1)!);
}

export function memoryCareListH1(placeName: string, n: number): string {
  return `Memory care in ${placeName}: state inspection records for ${pluralize(n, "home")}`;
}

/**
 * Lede. `withCitation` is null when citation reads failed or claims are
 * withheld; the citation sentence is then left out, never printed as zero.
 */
/** "a CDSS citation", "an MDH citation": the article follows how the abbreviation is read aloud. */
function withArticle(abbr: string): string {
  return /^[AEFHILMNORSX]/.test(abbr) ? `an ${abbr}` : `a ${abbr}`;
}

export function memoryCareListLede(input: {
  placeName: string;
  n: number;
  regulatorAbbr: string;
  withCitation: number | null;
}): string {
  const { placeName, n, regulatorAbbr: reg, withCitation } = input;
  const label = `${pluralize(n, "home")} in ${placeName} ${n === 1 ? "has" : "have"} the memory care label on ${n === 1 ? "its" : "their"} ${reg} record.`;
  if (withCitation == null) return label;
  if (withCitation === 0) return `${label} None of them has ${withArticle(reg)} citation on file.`;
  return `${label} ${withCitation} of them ${withCitation === 1 ? "has" : "have"} ${withArticle(reg)} citation on file.`;
}

export function memoryCareListMetaDescription(input: {
  placeName: string;
  n: number;
  regulatorAbbr: string;
  withCitation: number | null;
}): string {
  return clipMetaDescription(
    `${memoryCareListLede(input)} State inspection records and citations for each home, from ${input.regulatorAbbr} primary data.`,
  );
}
