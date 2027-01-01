/**
 * What the inspections page may say about its own contents, worked out from
 * the rows it prints. The intro said "the full citation file, in the
 * inspector's own words" on every home (December 26, 2026). That was untrue at
 * about 3,100 homes, where some or all of the text is the rule cited, our
 * summary, or a link to a PDF. A rule per state does not fix it: Colorado and
 * Missouri hold both kinds, and nursing homes differ from the state's own file.
 */
import { citationTextKind, isPdfPointer, type CitationTextKind } from "@/lib/facility/citationTextKind";
import type { FacilityProfile } from "@/lib/facility/loadFacilityProfile";
import { isCountableCitationFor } from "@/lib/facility/orHold";
import { stateReportLink } from "@/lib/facility/stateReportLink";
import { citationWords, onlineState, visitCountNotStated } from "@/lib/states/online";
import { agencyLabelForInspection } from "@/lib/states/profileConfig";

export type RecordText = {
  /** The regulators whose visits are listed: "CDSS", or "CMS and DSHS". */
  agencies: string;
  visits: number;
  /** Visits whose state file gives no citation count. They are not clean visits. */
  countNotStated?: number;
  /** True only when every finding is the inspector's own text. */
  full: boolean;
  /** Kinds of finding text on the page, in the order they are named. */
  kinds: CitationTextKind[];
  /** Visits whose report we hold only as a link to a PDF. */
  pdfVisits: number;
  /** Every visit with a summary links to the state's report. */
  summariesLinked: boolean;
};

const KIND_ORDER: CitationTextKind[] = ["inspector", "rule", "plain-rule", "summary"];

const KIND_WORDS: Record<CitationTextKind, string> = {
  inspector: "the inspector\u2019s own words",
  rule: "the rule that was cited",
  summary: "our summary of the state report",
  "plain-rule": "the rule that was cited, in our words",
};

function list(items: string[], word: "and" | "or"): string {
  return items.length < 3 ? items.join(` ${word} `) : `${items.slice(0, -1).join(", ")} ${word} ${items.at(-1)}`;
}

export function recordText(
  profile: Pick<FacilityProfile, "inspections" | "deficienciesByInspection" | "cfg">,
  stateCode: string | null | undefined,
): RecordText {
  const { inspections, deficienciesByInspection, cfg } = profile;
  const kinds = new Set<CitationTextKind>();
  let pdfVisits = 0;
  let blank = false;
  let summariesLinked = true;
  for (const insp of inspections) {
    const rows = (deficienciesByInspection.get(insp.id) ?? []).filter((row) => isCountableCitationFor(stateCode, row.code));
    if (rows.some(isPdfPointer)) pdfVisits += 1;
    for (const row of rows) {
      if (isPdfPointer(row)) continue;
      if (!(row.inspector_narrative ?? row.description ?? "").trim()) {
        blank = true;
        continue;
      }
      const kind = citationTextKind({
        stateCode: cfg.code,
        code: row.code,
        inspectorNarrative: row.inspector_narrative,
        ruleOnlyState: !!cfg.deficiencyTextIsRuleOnly,
      });
      kinds.add(kind);
      if (kind === "summary" && !stateReportLink(insp.source_url)) summariesLinked = false;
    }
  }
  const agencies = [...new Set(inspections.map((insp) => agencyLabelForInspection(insp, cfg).short))].sort();
  const uncounted = inspections.filter((insp) => visitCountNotStated(stateCode, insp)).length;
  const printed = kinds.has("inspector") || inspections.some((insp) => !!insp.raw_data?.narrative?.trim());
  return {
    agencies: list(agencies, "and") || cfg.agencyShort,
    visits: inspections.length,
    ...(uncounted > 0 ? { countNotStated: uncounted } : {}),
    full: printed && !kinds.has("rule") && !kinds.has("plain-rule") && !kinds.has("summary") && !blank && pdfVisits === 0,
    kinds: KIND_ORDER.filter((kind) => kinds.has(kind)),
    pdfVisits,
    summariesLinked,
  };
}

function zeroNoteSentence(stateCode: string): string {
  const note = onlineState(stateCode)?.zeroNote;
  return note ? ` ${note}` : "";
}

/** The sentences under the page heading. */
export function recordIntro(text: RecordText, home: { name: string; city: string; stateCode: string }): string {
  const place = `${home.name} in ${home.city}, ${home.stateCode}`;
  if (text.visits === 0) {
    return `We have no inspection of ${place} from the last three years on file. That does not mean inspectors found nothing.`;
  }
  const parts = [`These are the ${text.agencies} inspections of ${place} that we have on file from the last three years.`];
  const [only] = text.kinds;
  if (text.kinds.length > 1) {
    parts.push(`Each finding is labeled as ${list(text.kinds.map((kind) => KIND_WORDS[kind]), "or")}.`);
  } else if (only === "inspector") {
    parts.push("The findings are in the inspector\u2019s own words.");
  } else if (only === "rule") {
    parts.push("Each finding shows the rule that was cited, not what the inspector saw.");
  } else if (only === "plain-rule") {
    parts.push("Each finding names the rule that was cited and how serious the state rated it, not what the inspector saw.");
  } else if (only === "summary") {
    parts.push(
      text.summariesLinked
        ? "We summarized each finding from the state report, and each visit links to where the state posts it."
        : "We summarized each finding from the state report.",
    );
  } else if (text.pdfVisits === 0) {
    parts.push(
      text.countNotStated
        ? "The state\u2019s file doesn\u2019t say whether anything was cited."
        : `None of them has a citation on file.${zeroNoteSentence(home.stateCode)}`,
    );
  }
  if (text.pdfVisits > 0) {
    const other = text.kinds.length > 0 ? "other " : "";
    parts.push(
      text.pdfVisits === 1
        ? `For one ${other}visit we have only a link to the state\u2019s PDF.`
        : `For ${text.pdfVisits} ${other}visits we have only a link to the state\u2019s PDF.`,
    );
  }
  return citationWords(home.stateCode, parts.join(" "));
}

const KIND_PROMISE: Record<CitationTextKind, string> = {
  inspector: "in the inspector's words",
  rule: "with the rule cited",
  summary: "summarized by StarlynnCare",
  "plain-rule": "with the rule cited, in plain words",
};

/** How a search result may describe the findings. Empty when the page prints none. */
export function recordPromise(text: RecordText): string {
  return list(text.kinds.map((kind) => KIND_PROMISE[kind]), "or");
}
