/**
 * What a family should read first on a home's inspection page, and what the
 * record cannot tell them. Every line is worked out from rows already on the
 * page. Nothing here scores or grades a home.
 */
import type { DeficiencyRow, FacilityProfile, InspectionRow } from "@/lib/facility/loadFacilityProfile";
import {
  citationTextKind,
  isPdfPointer,
  isRuleCode,
  levelIsOurs,
  prefixedRuleCode,
  type CitationTextKind,
} from "@/lib/facility/citationTextKind";
import { isCountableCitationFor, orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";
import { stateReportLink, type StateReportLink } from "@/lib/facility/stateReportLink";
import { unfinishedInspectionSentence } from "@/lib/facility/unfinishedInspection";
import { visitKindLabel } from "@/lib/facility/visitLabel";
import { formatRecordDate } from "@/lib/format/formatRecordDate";
import { cmsScopeLetter, isCmsFTag } from "@/lib/states/cmsImmediateJeopardy";
import { agencyLabelForInspection } from "@/lib/states/profileConfig";
import { onlineLevel, onlineState, visitCountNotStated, visitDateWords } from "@/lib/states/online";
import { citationCarriesScaleValue, mnLetter } from "@/lib/states/severityScale";
import type { Deficiency } from "@/lib/types";

const MAX_FINDINGS = 3;
const MAX_ALSO = 6;
const EXCERPT_CHARS = 280;
const STALE_MONTHS = 12;

export type BriefFinding = {
  id: string;
  visitId: string;
  date: string;
  visitKind: string | null;
  level: BriefLevel | null;
  rule: string | null;
  /** Null when the text matches no topic. The page then leads with the text. */
  heading: string | null;
  text: string | null;
  textKind: CitationTextKind;
  /** Visits in the window that cite this exact rule. Shown at two or more. */
  repeatVisits: number;
  report: StateReportLink | null;
  /** The regulator's lookup page, when the visit has no report address. */
  lookupUrl: string | null;
  /** Dollars the state assessed on this finding. */
  fine: number | null;
  agencyShort: string;
  ask: string | null;
};

/** The regulator's own level for one finding, with what that level means. */
export type BriefLevel = { rank: 0 | 1 | 2 | 3; label: string; meaning: string | null };

export type BriefFact = { label: string; value: string };
export type BriefGap = { text: string; ask: string | null; links?: { href: string; label: string }[] };

export type RecordBrief = {
  facts: BriefFact[];
  findings: BriefFinding[];
  /** How the findings were chosen. Null when there are none. */
  findingsRule: string | null;
  /** One more topic each, newest first, for findings not listed above. */
  also: { heading: string; date: string; visitId: string }[];
  /** Citations in the window beyond the ones listed. */
  otherFindings: number;
  gaps: BriefGap[];
};

export type RecordBriefInput = Pick<FacilityProfile, "inspections" | "deficienciesByInspection" | "cfg"> & {
  stateCode: string;
  stateName: string;
  hiddenNewestYear: number | null;
  today: string;
};

// ─── Topics ──────────────────────────────────────────────────────

type Topic = {
  heading: string;
  match: RegExp;
  ask: string;
  /** Only this many characters count. For words too serious to take from background text. */
  within?: number;
};

/** First match wins, so the narrower topic sits above the broader one. */
const TOPICS: Topic[] = [
  {
    heading: "Eviction or discharge",
    match: /\bevict|\bdischarg(e|ed|ing) (notice|procedure|of a resident)|notice of (discharge|termination)|involuntar(y|ily) (discharge|transfer)/i,
    ask: "Ask what would make the home ask a resident to leave, and how much written notice the family gets.",
  },
  {
    heading: "Resident left unnoticed",
    match: /\belope|\bwander(ed|ing)|left the (facility|building|home|premises)|\bawol\b/i,
    ask: "Ask how staff find out that a resident has left the building, by day and at night.",
  },
  {
    heading: "Reporting suspected abuse",
    match:
      /\b(report|investigat|document|submit)\w*\b[^.]{0,90}\b(abuse|neglect|exploitation|maltreat)|\b(abuse|neglect|exploitation)\b[^.]{0,120}\bnot (\w+ )?(report|investigat)|(reasonable (basis|cause)|reason) to believe/i,
    ask: "Ask how the home reports and investigates suspected abuse, and when it tells the family.",
    within: 200,
  },
  {
    heading: "Abuse or neglect",
    match: /\babus(e|ed|ive)\b(?! prevention)|\bneglect|\bexploitation\b|\bmaltreat|\b(hit|struck|hitting|striking) (a |the |another )?resident/i,
    ask: "Ask what happened, who reported it, and what the home changed afterward.",
    within: 200,
  },
  {
    heading: "Restraint or seclusion",
    match: /(?<!hair )\brestrain(t|ts|ed|ing)?\b|\bseclu(sion|ded)\b|\bconfin(ed|ing) the resident|restricting [^.]{0,40}freedom/i,
    within: 200,
    ask: "Ask when the home limits a resident\u2019s movement, who approves it, and how the family is told.",
  },
  {
    heading: "Getting medical care",
    match: /medical (attention|care)|change (in|of) condition|respiratory care|\b911\b|emergency room|hospice/i,
    ask: "Ask when staff call a doctor or 911, and how soon they call the family.",
  },
  {
    heading: "Pressure injuries",
    match: /pressure (ulcer|injur|sore)|bed ?sore/i,
    ask: "Ask how often staff turn and check residents who cannot move on their own.",
  },
  {
    heading: "Falls",
    match: /\bfall(s|en)?\b(?! (under|within|below))|\bfell\b/i,
    ask: "Ask what staff do after a fall, and when they call the family.",
  },
  {
    heading: "Medications",
    match: /\bmedic(ation|ations|ine|ines)\b|\bdrugs?\b|pharmac|\bointments?\b|\bprescribed\b|\bdoses?\b/i,
    ask: "Ask who gives medications on each shift, where they are locked, and how an error gets reported.",
  },
  {
    heading: "Background checks",
    match: /background (check|stud|clear)|criminal (record|history|background)|fingerprint/i,
    ask: "Ask whether everyone who works with residents has a cleared background check.",
  },
  {
    heading: "Unlocked hazards",
    match: /(disinfectant|cleaning (solution|suppl|product)|poison|knives|knife|razor|sharp|toxic|chemical|sanitizer)/i,
    ask: "On the tour, look at where cleaning supplies and sharp objects are kept, and whether they are locked.",
  },
  {
    heading: "Infection control",
    match: /infection (prevention|control)|hand hygiene|tuberculosis|\bPPE\b/i,
    ask: "Ask how the home handles an outbreak, and how families are told.",
  },
  {
    heading: "Accidents and supervision",
    match: /accident hazard|adequate supervision|protective oversight|prevent accidents|directly supervised|left unsupervised/i,
    ask: "Ask how many residents each caregiver looks after, by day and at night.",
  },
  {
    heading: "Fire and emergency plans",
    match: /\bfire\b|evacuat|emergency (plan|prepared|disaster|drill|procedure|polic|food|exit)|\bdrills?\b|smoke|preparedness|\bcris(is|es)\b/i,
    ask: "Ask when the last emergency drill was, and how staff would move residents out at night.",
  },
  {
    heading: "Staffing and training",
    match: /\btraining\b|\btrained\b|\bstaffing\b|enough (nursing )?staff|sufficient (staff|number)|\bCPR\b|first aid|staff education|awake staff/i,
    ask: "Ask how many caregivers are awake overnight, and what dementia training each one has finished.",
  },
  {
    heading: "Care plans and assessments",
    match: /(care|service) plan|(?<!risk )assessment|apprais(al|ed)|plan of care/i,
    ask: "Ask how often care plans are updated, and how the family sees each update.",
  },
  {
    heading: "Food",
    match: /\bfood\b|\bkitchen|\bmeals?\b|\bdietary\b|nutrition/i,
    ask: "Ask to see the kitchen, a week of menus, and how the home handles a resident who stops eating.",
  },
  {
    heading: "Reporting to the state",
    match: /reporting requirement|(failed to|not) report\b|report(ed|ing)? (the |an |any )?(incident|occurrence|death)|reporting \S+ incidents?|incident report|occurrence report/i,
    ask: "Ask to see how the home reports an incident, and how soon the family hears about it.",
  },
  {
    heading: "Visits and privacy",
    match: /\bvisitors?\b|to visit\b|\bprivacy\b|confidential|personal information/i,
    ask: "Ask about visiting hours, and whether a family has ever been told not to visit.",
  },
  {
    heading: "Condition of the building",
    match: /good repair|\bclean,|(safe and|safe,) sanitary|unsanitary|in disrepair|\bbroken\b|maintenance|obstruct|passageway|physical environment|water temperature|\bodor/i,
    ask: "On the tour, check the halls, bathrooms and exits for the problem described here.",
  },
];

const DEFAULT_ASK = "Ask the home what it changed after this visit, and to see the plan of correction it gave the state.";

/** Far enough to name the problem, short of the background that follows it. */
const TOPIC_CHARS = 260;

/** The topic the finding names first. Later mentions are usually background. */
function topicFor(text: string | null): Topic | null {
  if (!text) return null;
  const lead = text.slice(0, TOPIC_CHARS);
  let first: { topic: Topic; at: number } | null = null;
  for (const topic of TOPICS) {
    const at = lead.search(topic.match);
    if (at >= 0 && at < (topic.within ?? TOPIC_CHARS) && (!first || at < first.at)) first = { topic, at };
  }
  return first?.topic ?? null;
}

// ─── Level ───────────────────────────────────────────────────────

/** Minnesota's substantiated complaint findings, stored with our own sentence. */
const MN_SUBSTANTIATED = "MN-SUBST";

/** Missouri prints the class at the end of the rule, "... hair restraints. III" or "... II/III", or stores "Class II". */
const MO_CLASS = /\s(I{1,3}(?:\/I{1,3})*)\.?$/;

const CO_MEANING: Record<string, string> = {
  A: "isolated potential for harm",
  B: "pattern of potential harm",
  C: "isolated actual harm",
  D: "pattern of actual harm",
  E: "immediate jeopardy",
};

/** 26 TAC §553.751: three scopes, and four severities in steps of three letters. */
const TX_SCOPE = ["isolated", "a pattern", "widespread"];
const TX_MEANING = [
  "potential for minimal harm",
  "potential for more than minimal harm",
  "actual harm",
  "immediate threat to health or safety",
];

/** Null when the regulator gave no level, or when the stored one is ours. */
export function findingLevel(
  stateCode: string,
  def: DeficiencyRow,
  cfg: FacilityProfile["cfg"],
): BriefLevel | null {
  if (def.code === MN_SUBSTANTIATED) return null;
  const letter = stateCode === "MN" ? mnLetter(def) : cmsScopeLetter(def);
  if (isCmsFTag(def.code)) {
    if (!letter) return null;
    if ("JKL".includes(letter)) return { rank: 3, label: `CMS ${letter}`, meaning: "immediate jeopardy" };
    if ("GHI".includes(letter)) return { rank: 2, label: `CMS ${letter}`, meaning: "actual harm" };
    if ("DEF".includes(letter)) return { rank: 1, label: `CMS ${letter}`, meaning: "no actual harm, potential for harm" };
    return { rank: 0, label: `CMS ${letter}`, meaning: "minimal potential for harm" };
  }
  if (levelIsOurs(stateCode, def.code)) return null;
  const online = onlineState(stateCode);
  if (online) {
    const level = onlineLevel(stateCode, def);
    if (!level) return null;
    // Four levels at most, worst first. A level with no stated meaning ranks last.
    const at = online.severity?.levels.indexOf(level) ?? 3;
    return { rank: Math.max(0, 3 - at) as 0 | 1 | 2 | 3, label: level.label, meaning: level.meaning };
  }
  if (stateCode === "IL") {
    // The stored integer turns a "General Violation" into "Type 3".
    const label = (def.state_severity_raw ?? "").trim();
    const type = /^type ([123])$/i.exec(label)?.[1];
    if (type) return { rank: type === "1" ? 3 : type === "2" ? 2 : 1, label: `Type ${type}`, meaning: null };
    return label ? { rank: 0, label, meaning: null } : null;
  }
  if (stateCode === "MO") {
    const stored = /^class (I{1,3})$/i.exec(flat(def.class))?.[1].toUpperCase();
    const classes = stored ? [stored] : MO_CLASS.exec(flat(def.description))?.[1].split("/");
    if (!classes) return null;
    // "I/II" means the class depended on the facts, which this file lacks. Count the lower one.
    const lowest = classes.at(-1);
    const rank = lowest === "I" ? 3 : lowest === "II" ? 2 : 1;
    return { rank, label: `Class ${classes.join(" or ")}`, meaning: null };
  }
  if (stateCode === "MN") {
    if (!letter) return null;
    if ("JKL".includes(letter)) return { rank: 3, label: "Level 4", meaning: "the most serious of four levels" };
    if ("GHI".includes(letter)) return { rank: 2, label: "Level 3", meaning: "second most serious of four levels" };
    if ("DEF".includes(letter)) return { rank: 1, label: "Level 2", meaning: "no harm, potential for harm" };
    return { rank: 0, label: "Level 1", meaning: "minimal impact" };
  }
  if (!citationCarriesScaleValue(stateCode, def, cfg.scopeSeverityScale)) return null;
  const tag = cfg.formatSeverityTag(def as unknown as Deficiency);
  if (!tag) return null;
  const rank = tag.tone === "danger" ? 3 : tag.tone === "warn" ? 2 : tag.tone === "info" ? 1 : 0;
  if (stateCode === "CA") {
    return { rank, label: tag.label, meaning: tag.label === "Type A" ? "immediate risk to residents" : null };
  }
  if (stateCode === "CO") {
    const level = (def.class ?? "").trim().toUpperCase();
    return { rank: "CDE".includes(level) ? (level === "E" ? 3 : 2) : level === "B" ? 1 : 0, label: tag.label, meaning: CO_MEANING[level] ?? null };
  }
  if (stateCode === "TX" && letter) {
    const at = letter.charCodeAt(0) - 65;
    const level = Math.floor(at / 3);
    return {
      rank: level as 0 | 1 | 2 | 3,
      label: `Severity ${letter}`,
      meaning: `${TX_SCOPE[at % 3]}, ${TX_MEANING[level]}`,
    };
  }
  return { rank, label: tag.label, meaning: null };
}

// ─── Text ────────────────────────────────────────────────────────

function flat(value: string | null | undefined): string {
  return (value ?? "").replace(/\s+/g, " ").trim();
}

function clip(text: string, max: number): string {
  if (text.length <= max) return text;
  const cut = text.slice(0, max);
  return `${cut.slice(0, cut.lastIndexOf(" ")).replace(/[,;:.\s]+$/u, "")}\u2026`;
}

/**
 * The state's words about what happened, without the rule text in front.
 * California splits one sentence across two columns: the rule column can end
 * "Based on interviews conducted and" and the finding column start "record
 * review, facility did not comply". Those two are read as one text.
 */
export function findingText(
  def: Pick<DeficiencyRow, "description" | "inspector_narrative">,
  /** Fewer words than this is a code and not a sentence. A state that gives only rule titles passes 1. */
  minWords = 5,
): { text: string; ruleOnly: boolean } | null {
  const narrative = flat(def.inspector_narrative);
  const description = flat(def.description);
  let text = narrative || description;
  if (narrative && description && narrative !== description && /^[a-z]/.test(narrative)) {
    text = `${description} ${narrative}`;
  }
  const after = text.split(/\bas\s+evidenced\s+by:?\s*/i).pop()?.trim() ?? "";
  if (after.length >= 40) text = after;
  text = text
    .replace(/^Deficient Practice Statement\s*/i, "")
    .replace(/^(?:\d{1,2} ){3,}/, "")
    // California opens most findings with this sentence. The cut is marked.
    // "cited above in reporting" stays whole, because the cut would drop the "not".
    .replace(
      /^based on [^.]{0,120}?(?:licensee|facility|home) (?:did not|has not) (?:comply|complied) with the sections? cited above(?! in\b)[\s,.]*(?:and (?=did not|failed))?/i,
      "\u2026",
    )
    // Arizona, Minnesota and Colorado open with how the inspector knew.
    .replace(/^based (?:on|upon) [^.]{0,140}?,?\s+(?=the (?:residence|facility|licensee|manager|home|governing authority|provider|administrator) )/i, "\u2026")
    .replace(/\s*\bThis practice resulted in a level\b.*$/i, "")
    .replace(MO_CLASS, "")
    .trim();
  text = text
    .replace(/\s*\bPOC Due Date\b.*$/i, "")
    .replace(/^(\u2026)?[\s,;]+/, "$1")
    .trim();
  // Some California rows keep the closing line and lose the finding, or keep
  // the blank form: "[count] out of [total count]". The rule is all that is left.
  const empty = /^\u2026?(which |this )?(pose[sd]?)\b/i.test(text) || /\[total count\]/i.test(text);
  if (empty && description && description !== narrative) return { text: description, ruleOnly: true };
  // Illinois stores ".4010-GV-$500": a rule, a level and a fine, with no words.
  if (empty || (text.match(/[A-Za-z]{3,}/g) ?? []).length < minWords) return null;
  return { text, ruleOnly: false };
}

/** Minnesota, Colorado and Missouri store the survey tag, which is not a statute section. */
function ruleLabel(stateCode: string, code: string | null, prefix: string): string | null {
  if (!isRuleCode(code)) return null;
  const text = flat(code);
  if ((["MN", "CO", "MO"].includes(stateCode) || onlineState(stateCode)) && /^[A-Z]?\d{3,5}$/i.test(text) && !isCmsFTag(text)) return `Tag ${text}`;
  return prefixedRuleCode(prefix, text);
}

/** Minnesota's substantiated findings carry no text of their own. The visit's summary does. */
function summaryOf(insp: InspectionRow): { text: string; ruleOnly: boolean } | null {
  const text = flat(insp.narrative_summary);
  return text ? { text, ruleOnly: false } : null;
}

// ─── Visits ──────────────────────────────────────────────────────

const CA_ANNUAL = /annual|required|(?:1|one)[- ]year/i;
const CA_CASE_MANAGEMENT = /case[- ]management/i;
/**
 * Colorado writes one kind of visit several ways. "Licensure and Licensure Complaint (Combined)" is a relicensure
 * survey with a complaint, and its first surveys are always typed "Initial".
 */
const CO_ROUTINE =
  /re-?licensure|state licensure survey|re-certification|^licensure and licensure complaint|^state certification and state certification complaint/;
const CO_COMPLAINT_ONLY = /complaint(?: survey| investigation)? ?,? prompted by/i;
const CO_SAYS_ROUTINE = /re-?\s?(?:licensure|certification)/i;

/** California marks a complaint report by its outcome even when the visit type is not "complaint". */
function isComplaintVisit(stateCode: string, insp: InspectionRow): boolean {
  if (/^revisit/i.test(flat(insp.inspection_type))) return false;
  return insp.is_complaint || (stateCode === "CA" && !!insp.raw_data?.outcome);
}

/** True or false when the state decided. Null when the file gives no outcome. */
function complaintUpheld(stateCode: string, insp: InspectionRow): boolean | null {
  const raw = insp.raw_data;
  // Arizona also stores a "status", and there it is not an outcome.
  const outcome =
    stateCode === "CA" ? raw?.outcome : stateCode === "MN" ? raw?.status : stateCode === "CO" ? raw?.complaint_findings : null;
  // Colorado joins the outcomes of every complaint on the visit, one to a line.
  return outcome ? outcome.split("\n").some((line) => /^(substantiated|mixed)$/i.test(line.trim())) : null;
}

/** These states file a report for each complaint. Elsewhere a row is a visit, and one visit can cover several. */
const REPORT_PER_COMPLAINT = new Set(["CA", "MN"]);

/**
 * CDPHE files one visit as several rows: one for each rule set, and a separate
 * event for the license and for the state certification. Its visits are
 * counted by day. Every other row, CMS surveys in Colorado included, is one.
 */
function visitKey(insp: InspectionRow): string {
  return insp.source_agency === "CO-CDPHE" ? insp.inspection_date.slice(0, 10) : insp.id;
}

function isRoutine(stateCode: string, insp: InspectionRow): boolean | null {
  const type = flat(insp.inspection_type).split(" · ")[0]?.toLowerCase() ?? "";
  if (!type) return null;
  const online = onlineState(stateCode);
  if (online) return online.routineVisit?.test(type) ?? null;
  if (insp.source_agency === "CMS") return type === "health" ? !insp.is_complaint : null;
  switch (stateCode) {
    case "CA":
      // The same type also holds case management visits and complaint reports.
      if (type !== "inspection" || insp.raw_data?.outcome) return false;
      return CA_ANNUAL.test(flat(insp.raw_data?.narrative)) && !CA_CASE_MANAGEMENT.test(flat(insp.raw_data?.narrative).slice(0, 700));
    case "AZ":
      return type === "routine" || /compliance \(annual\)/i.test(insp.raw_data?.inspection_type_raw ?? "");
    case "MN":
    case "WA":
      return type === "standard";
    case "MO":
      return type === "routine" || type === "licensure";
    case "UT":
      return type === "annual";
    case "TX":
      // A full inspection is for a license. Life Safety Code visits check the building.
      return type === "health visit" && !!insp.raw_data?.full_book_type;
    case "OR":
      return /re-licensure|state licensure/.test(type);
    case "CO": {
      // Some combined types cover a visit the inspector describes as a complaint and nothing else.
      const comments = flat(insp.raw_data?.inspection_comments);
      if (insp.is_complaint && CO_COMPLAINT_ONLY.test(comments) && !CO_SAYS_ROUTINE.test(comments)) return false;
      return !type.startsWith("revisit") && CO_ROUTINE.test(type);
    }
    case "PA":
      // Only reports read in full give the state's reason for the visit.
      if (insp.raw_data?.reader !== "pa_lis_reader") return null;
      return type === "inspection" || type.includes("license renewal");
    default:
      return null;
  }
}

/** A visit's date with its kind, when the file records a kind. */
function withKind(stateCode: string, insp: InspectionRow, date: string): string {
  const kind = visitKindLabel(insp).toLowerCase();
  const routine = isRoutine(stateCode, insp);
  if (kind === "other visit" || (!insp.is_complaint && routine === null)) return date;
  if (kind === "annual compliance visit" && !routine) return date;
  return `${date}, ${kind}`;
}

function monthsBetween(from: string, to: string): number {
  const [fy, fm, fd] = from.split("-").map(Number);
  const [ty, tm, td] = to.split("-").map(Number);
  return (ty - fy) * 12 + (tm - fm) - (td < fd ? 1 : 0);
}

function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

// ─── The brief ───────────────────────────────────────────────────

export function buildRecordBrief(input: RecordBriefInput): RecordBrief {
  const { inspections, cfg, stateName, today } = input;
  const stateCode = input.stateCode.toUpperCase();
  const withheld = orHomeWithholdsCitationClaims({ state: stateCode });
  const minWords = onlineState(stateCode)?.findingText === "rule" ? 1 : undefined;
  const visits = [...inspections].sort((a, b) => b.inspection_date.localeCompare(a.inspection_date));
  const dateOf = (insp: InspectionRow) => formatRecordDate(insp.inspection_date, insp.datePrecision);

  const facts: BriefFact[] = [];
  const gaps: BriefGap[] = [];
  const last = visits[0];

  if (!last) {
    return {
      facts,
      findings: [],
      findingsRule: null,
      also: [],
      otherFindings: 0,
      gaps: [
        {
          text: `No visit in the last three years is on file${
            input.hiddenNewestYear ? `. The newest one we hold is from ${input.hiddenNewestYear}` : ""
          }. That is missing evidence. It does not mean inspectors found nothing.`,
          ask: "Ask the home when the state last inspected it, and to see that report.",
        },
      ],
    };
  }

  // How recent
  const routineKnown = visits.map((insp) => isRoutine(stateCode, insp));
  const lastRoutine = visits.find((_, i) => routineKnown[i] === true);
  const age = monthsBetween(last.inspection_date.slice(0, 10), today);
  const unfinished = lastRoutine ? unfinishedInspectionSentence(stateCode, lastRoutine) : null;
  const caveat = (insp: InspectionRow) => (unfinished && insp.id === lastRoutine?.id ? ", not finished" : "");
  facts.push({
    label: visitDateWords(stateCode, "Last visit"),
    value: `${withKind(stateCode, last, dateOf(last))}${caveat(last)}${
      age >= STALE_MONTHS ? `, ${age} months ago` : ""
    }`,
  });
  if (lastRoutine && lastRoutine.id !== last.id) {
    const label =
      onlineState(stateCode)?.visitDate === "report-issued" ? "Last relicensure report issued" : "Last routine inspection";
    facts.push({ label, value: `${dateOf(lastRoutine)}${caveat(lastRoutine)}` });
  }

  const complaints = visits.filter((insp) => isComplaintVisit(stateCode, insp));
  if (complaints.length > 0) {
    // One upheld claim marks the visit. A visit has no outcome only when none of its rows has one.
    const byVisit = new Map<string, boolean | null>();
    for (const insp of complaints) {
      const key = visitKey(insp);
      const before = byVisit.get(key) ?? null;
      const now = complaintUpheld(stateCode, insp);
      byVisit.set(key, before === null ? now : before || now === true);
    }
    const outcomes = [...byVisit.values()];
    const upheld = outcomes.filter((o) => o === true).length;
    const unknown = outcomes.filter((o) => o === null).length;
    // Arizona "Complaint;Compliance (Annual)" is one visit of both kinds. The count alone reads as complaints only.
    const alsoRoutine = new Set(complaints.filter((insp) => isRoutine(stateCode, insp)).map(visitKey)).size;
    const investigated =
      REPORT_PER_COMPLAINT.has(stateCode)
        ? `${outcomes.length} investigated`
        : `${plural(outcomes.length, stateCode === "TX" ? "visit" : "complaint visit", stateCode === "TX" ? "visits" : "complaint visits")}${
            alsoRoutine > 0 ? ` (${alsoRoutine} also ${alsoRoutine === 1 ? "a routine inspection" : "routine inspections"})` : ""
          }`;
    facts.push({
      // HHSC's file marks an investigation, not whether it began as a complaint or the home's own report.
      label: stateCode === "TX" ? "Complaint or incident investigations, 3 years" : "Complaints, 3 years",
      value:
        unknown === outcomes.length
          ? investigated
          : `${investigated}, ${upheld} with a claim the state substantiated${
              unknown > 0 ? `, ${unknown} with no outcome on file` : ""
            }`,
    });
  }

  // Findings
  type Candidate = { def: DeficiencyRow; insp: InspectionRow; level: BriefLevel | null; rank: number; code: string | null };
  const candidates: Candidate[] = [];
  let cited = 0;
  let pdfVisits = 0;
  const pdfLinks: { href: string; label: string }[] = [];
  if (!withheld) {
    for (const insp of visits) {
      const rows = (input.deficienciesByInspection.get(insp.id) ?? []).filter((row) =>
        isCountableCitationFor(stateCode, row.code),
      );
      if (rows.some(isPdfPointer)) {
        pdfVisits += 1;
        const href = rows.map((row) => flat(row.inspector_narrative)).find((text) => /^https:\/\//i.test(text));
        if (href) pdfLinks.push({ href, label: `${agencyLabelForInspection(insp, cfg).short} report, ${dateOf(insp)}` });
      }
      for (const def of rows) {
        if (isPdfPointer(def)) continue;
        cited += 1;
        const level = findingLevel(stateCode, def, cfg);
        const substantiated = def.code === MN_SUBSTANTIATED;
        candidates.push({
          def,
          insp,
          level,
          rank: substantiated ? 2 : (level?.rank ?? 0),
          code: isRuleCode(def.code) ? flat(def.code).toUpperCase() : null,
        });
      }
    }
  }
  const visitsByCode = new Map<string, Set<string>>();
  for (const { code, insp } of candidates) {
    if (code) visitsByCode.set(code, (visitsByCode.get(code) ?? new Set()).add(visitKey(insp)));
  }
  const repeats = (c: Candidate) => (c.code ? (visitsByCode.get(c.code)?.size ?? 1) : 1);

  const ordered = [...candidates].sort(
    (a, b) =>
      b.rank - a.rank ||
      Number(repeats(b) > 1) - Number(repeats(a) > 1) ||
      b.insp.inspection_date.localeCompare(a.insp.inspection_date) ||
      // Rows arrive in no fixed order, and the page should not change between builds.
      a.def.id.localeCompare(b.def.id),
  );
  const findings: BriefFinding[] = [];
  const usedCodes = new Set<string>();
  const usedHeadings = new Set<string>();
  for (const pass of ["new topic", "any"] as const) {
    for (const c of ordered) {
      if (findings.length >= MAX_FINDINGS) break;
      if (findings.some((f) => f.id === c.def.id)) continue;
      if (c.code && usedCodes.has(c.code)) continue;
      const substantiated = c.def.code === MN_SUBSTANTIATED;
      const found = substantiated
        ? summaryOf(c.insp)
        : findingText(c.def, minWords);
      const text = found?.text ?? null;
      const topic = topicFor(text);
      const heading = substantiated ? "Substantiated complaint" : (topic?.heading ?? null);
      const report = stateReportLink(c.insp.source_url);
      // The second pass only fills slots left when every topic is already shown.
      if (pass === "new topic" && heading && usedHeadings.has(heading)) continue;
      const ask = topic?.ask ?? DEFAULT_ASK;
      findings.push({
        id: c.def.id,
        visitId: c.insp.id,
        date: dateOf(c.insp),
        visitKind: withKind(stateCode, c.insp, "").replace(/^, /, "") || null,
        level: c.level,
        rule: ruleLabel(stateCode, c.def.code, cfg.citationPrefix),
        fine: Number(c.def.civil_money_penalty) > 0 ? Number(c.def.civil_money_penalty) : null,
        heading,
        text: text ? clip(text, EXCERPT_CHARS) : null,
        textKind: found?.ruleOnly
          ? "rule"
          : citationTextKind({
              stateCode: cfg.code,
              code: c.def.code,
              inspectorNarrative: c.def.inspector_narrative,
              ruleOnlyState: !!cfg.deficiencyTextIsRuleOnly,
            }),
        repeatVisits: repeats(c),
        report,
        lookupUrl: report ? null : (cfg.regulatorPortalUrl ?? null),
        agencyShort: agencyLabelForInspection(c.insp, cfg).short,
        ask: findings.some((f) => f.ask === ask) ? null : ask,
      });
      if (heading) usedHeadings.add(heading);
      if (c.code) usedCodes.add(c.code);
    }
  }
  const also: RecordBrief["also"] = [];
  for (const c of candidates) {
    if (c.def.code === MN_SUBSTANTIATED) continue;
    const heading = topicFor(findingText(c.def, minWords)?.text ?? null)?.heading;
    if (!heading || usedHeadings.has(heading) || also.length >= MAX_ALSO) continue;
    usedHeadings.add(heading);
    also.push({ heading, date: dateOf(c.insp), visitId: c.insp.id });
  }
  const anyRank = candidates.some((c) => c.level !== null);
  const findingsRule =
    findings.length === 0
      ? null
      : candidates.length <= findings.length
        ? null
        : anyRank
          ? "Chosen by rule, one per topic: the most serious level the inspectors gave, then rules cited on more than one visit, then the newest."
          : "This file does not record how serious each finding is. Chosen by rule, one per topic: rules cited on more than one visit, then the newest.";

  // What the record leaves out
  if (age >= STALE_MONTHS) {
    gaps.push({
      text: `The newest visit on file is ${age} months old. We hold nothing about the home since then.`,
      ask: "Ask when the state last came, and to see that report.",
    });
  }
  if (lastRoutine) {
    if (unfinished) {
      const next = visits.filter((insp) => insp.inspection_date > lastRoutine.inspection_date).at(-1);
      gaps.push({
        text: `The ${dateOf(lastRoutine)} inspection was not finished. The inspector wrote: \u201c${clip(unfinished, 150)}\u201d ${
          next
            ? `The next visit on file is ${withKind(stateCode, next, dateOf(next))}.`
            : "No later visit is on file."
        }`,
        ask: "Ask whether the state came back to finish, and what it still has to check.",
      });
    }
  } else if (["CA", "AZ", "MN", "WA", "OR", "MO"].includes(stateCode) && routineKnown.some((k) => k === false)) {
    gaps.push({
      text: "No routine inspection from the last three years is on file. The visits below are complaints and other checks.",
      ask: "Ask for the date of the last full inspection.",
    });
  }
  if (withheld) {
    gaps.push({
      text: "The text of Oregon findings is not on this page yet. Each visit links to the state\u2019s report where there is one.",
      ask: "Ask the home for its last inspection report and what it corrected.",
    });
  }
  const unread = visits.filter(
    (insp) =>
      !withheld &&
      isComplaintVisit(stateCode, insp) &&
      insp.raw_data?.outcome === "Substantiated" &&
      (input.deficienciesByInspection.get(insp.id) ?? []).length === 0,
  ).length;
  if (unread > 0) {
    gaps.push({
      text: `The state substantiated ${plural(unread, "complaint", "complaints")} here without a citation in this file.`,
      ask: "Ask what the complaint was and what the home did about it.",
    });
  }
  if (pdfVisits > 0) {
    gaps.push({
      text: `${plural(pdfVisits, "visit has", "visits have")} a state report we have only as a link to a PDF. Anything cited in ${pdfVisits === 1 ? "it" : "them"} is not counted here.`,
      ask: null,
      links: pdfLinks,
    });
  }
  const ruleOnly = findings.filter((f) => f.textKind === "rule" || f.textKind === "plain-rule" || f.text === null).length;
  if (ruleOnly > 0 && ruleOnly === findings.length) {
    gaps.push({
      text: "The file gives the rule that was cited, not what happened.",
      ask: `Ask the home for the full report of the ${findings[0]?.date} visit.`,
    });
  }
  // Pennsylvania visits loaded from the full report carry the state's reason for the visit. Older ones do not.
  const reasonsUnknown = stateCode === "PA" && !visits.every((insp) => insp.raw_data?.reader === "pa_lis_reader");
  if (reasonsUnknown || visits.every((insp) => insp.source_agency === "CMS" && !insp.inspection_type)) {
    gaps.push({
      text: "This file does not mark which visits began with a complaint.",
      ask: null,
    });
  }
  const uncounted = visits.filter((insp) => visitCountNotStated(stateCode, insp)).length;
  if (uncounted > 0) {
    gaps.push({
      text: `The state\u2019s file doesn\u2019t say what was cited on ${plural(uncounted, "visit", "visits")}. That does not mean inspectors found nothing.`,
      ask: "Ask the home for the report of that visit.",
    });
  }
  if (!withheld && cited === 0 && pdfVisits === 0 && uncounted < visits.length) {
    const zeroNote = onlineState(stateCode)?.zeroNote;
    gaps.push({
      text: `${plural(visits.length - uncounted, "visit", "visits")} in three years, no citation on file. That covers what an inspector saw on ${
        visits.length - uncounted === 1 ? "that day" : "those days"
      }. It is not proof of good care.${zeroNote ? ` ${zeroNote}` : ""}`,
      ask: `Ask ${stateName}\u2019s inspectors or the home whether any complaint is open now.`,
    });
  }

  return {
    facts,
    findings,
    findingsRule,
    also,
    otherFindings: Math.max(0, cited - findings.length),
    gaps,
  };
}

export function topicHeading(text: string | null): string | null {
  return topicFor(text)?.heading ?? null;
}
