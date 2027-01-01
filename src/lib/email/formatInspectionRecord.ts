/**
 * The records email quotes the state file where it holds the state's words, and
 * labels our summaries as ours (2026-12-16). It does not rewrite citations,
 * and it does not include the per-bed comparison the profile page can show.
 *
 * Gmail hides the rest of a message near 102KB. The cap stops on a finding
 * boundary and says the remainder is on the profile.
 */

import {
  isCountableCitationFor,
  OR_REPORT_TEXT_NOT_LOADED,
  orHomeWithholdsCitationClaims,
  orTextHasRuleCode,
} from "@/lib/facility/orHold";
import { stateReportLink } from "@/lib/facility/stateReportLink";
import { unfinishedInspectionSentence } from "@/lib/facility/unfinishedInspection";
import { visitKindLabel } from "@/lib/facility/visitLabel";
import {
  CITATION_TEXT_LABEL,
  CITATION_TEXT_NOTE,
  citationTextKind,
  isPdfPointer,
  isRuleCode,
  levelIsOurs,
  prefixedRuleCode,
} from "@/lib/facility/citationTextKind";
import type { StateProfileConfig } from "@/lib/states/profileConfig";
import type { Deficiency } from "@/lib/types";

/** Offer window. Visits before this stay on the profile, and the email says so. */
export const RECORDS_SINCE = "2021-01-01";

/**
 * Body cap. The template around this text takes part of Gmail's clip point,
 * so the quoted file stops before 102KB.
 */
export const RECORDS_EMAIL_CHAR_CAP = 80_000;

/** Sent for the old template slot. The sentence itself stays off every email. */
export const EMAIL_PEER_COMPARISON_LINE = "";

export type RecordVisit = {
  id: string;
  inspectionDate: string;
  inspectionType: string | null;
  isComplaint: boolean;
  narrativeSummary: string | null;
  sourceUrl: string | null;
  raw: {
    outcome?: string | null;
    narrative?: string | null;
    inspection_type_raw?: string | null;
    survey_category?: string | null;
    survey_subtype?: string | null;
    full_book_type?: string | null;
    visit_sequence?: string | null;
  } | null;
};

export type RecordFinding = {
  id: string;
  inspectionId: string;
  class: string | null;
  code: string | null;
  severity: number | null;
  scopeSeverityCode: string | null;
  immediateJeopardy: boolean;
  description: string | null;
  inspectorNarrative: string | null;
  stateSeverityRaw: string | null;
  isRepeat: boolean;
  planOfCorrection: string | null;
  civilMoneyPenalty: string | number | null;
  status: string | null;
};

export type FormattedInspectionRecord = {
  recordSummary: string;
  recentEventsText: string;
  truncated: boolean;
};

type Piece = {
  text: string;
  visitId: string;
  findingCount: number;
};

const SEPARATOR = "\n\n";

function joinParts(parts: readonly string[]): string {
  return parts.filter((part) => part.length > 0).join(SEPARATOR);
}

function dayKey(iso: string): string {
  return iso.slice(0, 10);
}

function formatLongDate(iso: string): string {
  const day = dayKey(iso);
  const date = new Date(`${day}T12:00:00Z`);
  if (Number.isNaN(date.getTime())) return day;
  return new Intl.DateTimeFormat("en-US", {
    timeZone: "UTC",
    year: "numeric",
    month: "long",
    day: "numeric",
  }).format(date);
}

/** Same gate as summaryIsUsable. Local so this file does not import the profile page. */
function storedSummaryIsUsable(summary: string | null): boolean {
  if (!summary) return false;
  const text = summary.trim();
  if (text.length < 80) return false;
  if (/^—:\s*WA DSHS report:/i.test(text)) return false;
  if (/^(I don't have enough|I cannot write|I can't write)\b/i.test(text)) return false;
  return true;
}

function findingHasRealText(finding: RecordFinding): boolean {
  for (const value of [finding.description, finding.inspectorNarrative]) {
    const text = value?.trim() ?? "";
    if (text.length < 50) continue;
    if (/^https?:\/\//i.test(text)) continue;
    if (text.startsWith("WA DSHS report:")) continue;
    if (/^—:\s*WA DSHS report:/i.test(text)) continue;
    return true;
  }
  return false;
}

function toDeficiency(finding: RecordFinding): Deficiency {
  const fine = finding.civilMoneyPenalty;
  return {
    id: finding.id,
    inspection_id: finding.inspectionId,
    ftag: null,
    code: finding.code,
    category: null,
    scope: null,
    severity: finding.severity,
    scope_severity_code: finding.scopeSeverityCode,
    class: finding.class,
    immediate_jeopardy: finding.immediateJeopardy,
    substandard_quality_of_care: false,
    is_repeat: finding.isRepeat,
    description: finding.description,
    inspector_narrative: finding.inspectorNarrative,
    harm_description: null,
    residents_affected: null,
    plan_of_correction: finding.planOfCorrection,
    poc_deadline: null,
    cited_date: null,
    corrected_date: null,
    status: finding.status,
    civil_money_penalty: fine == null ? null : String(fine),
    state_severity_raw: finding.stateSeverityRaw,
    created_at: "",
  };
}

/** Washington: the row links to a PDF nobody has read into the file. It is not a citation. */
function isPdfOnly(finding: RecordFinding): boolean {
  return isPdfPointer({ description: finding.description, inspector_narrative: finding.inspectorNarrative });
}

function followUpText(value: string | null): string | null {
  const text = value?.trim() ?? "";
  if (text.length < 40) return null;
  if (/^a plan of correction was not required\b/i.test(text)) return null;
  return text;
}

function formatFine(value: string | number | null): string | null {
  if (value == null || value === "") return null;
  const amount = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(amount) || amount <= 0) return null;
  const cents = Math.round(amount * 100) % 100;
  return amount.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: cents === 0 ? 0 : 2,
    maximumFractionDigits: 2,
  });
}

function followUpLines(cfg: StateProfileConfig, finding: RecordFinding): string[] {
  const followUp = cfg.followUp;
  if (!followUp) return [];
  const lines: string[] = [];
  if (followUp.showStatus) {
    if (finding.status === "corrected") lines.push("Marked corrected on the DHS report");
    else if (finding.status === "open") lines.push("Not marked corrected");
  }
  if (followUp.showFine) {
    const fine = formatFine(finding.civilMoneyPenalty);
    if (fine) lines.push(`Fine: ${fine}`);
  }
  if (followUp.label && !orHomeWithholdsCitationClaims({ state: cfg.code })) {
    const plan = followUpText(finding.planOfCorrection);
    if (plan) {
      lines.push(`${followUp.label}:`);
      lines.push(plan);
    }
  }
  return lines;
}

function formatFinding(finding: RecordFinding, cfg: StateProfileConfig): string {
  if (orHomeWithholdsCitationClaims({ state: cfg.code })) {
    return [OR_REPORT_TEXT_NOT_LOADED, ...followUpLines(cfg, finding)].join("\n");
  }
  const tag = levelIsOurs(cfg.code, finding.code) ? null : cfg.formatSeverityTag(toDeficiency(finding));
  const regCode = isRuleCode(finding.code) ? prefixedRuleCode(cfg.citationPrefix, finding.code) : null;
  const head = [tag?.label ?? null, regCode, finding.isRepeat ? "Repeat" : null].filter(
    (part): part is string => !!part,
  );
  const lines: string[] = [];
  if (head.length > 0) lines.push(head.join(" · "));

  const quote = (finding.inspectorNarrative ?? finding.description ?? "").trim();
  if (isPdfOnly(finding)) {
    lines.push("We hold this report only as a link to the state's PDF. Open it to see whether anything was cited.");
  } else if (!quote) {
    lines.push("The state file has no written note for this finding.");
  } else {
    const kind = citationTextKind({
      stateCode: cfg.code,
      code: finding.code,
      inspectorNarrative: finding.inspectorNarrative,
      ruleOnlyState: !!cfg.deficiencyTextIsRuleOnly,
    });
    const label = CITATION_TEXT_LABEL[kind];
    lines.push(regCode ? `${label} · ${regCode}:` : `${label}:`);
    lines.push(kind === "summary" || kind === "plain-rule" ? quote : `"${quote}"`);
    const note = CITATION_TEXT_NOTE[kind];
    if (note) lines.push(note);
  }
  lines.push(...followUpLines(cfg, finding));
  return lines.join("\n");
}

function visitNote(visit: RecordVisit, findings: RecordFinding[]): string | null {
  if (findings.some(findingHasRealText)) return null;
  const text = (visit.raw?.narrative ?? "")
    .replace(/^(\d+\s+)+/, "")
    .replace(/^\*\*\*report continues from LIC9099\*\*\*\s*/i, "")
    .trim();
  if (text.length < 100) return null;
  if (/^—:\s*WA DSHS report:/i.test(text)) return null;
  const lines = text.split(/\n+/).map((line) => line.trim()).filter(Boolean);
  if (lines.length > 0 && lines.every((line) => line.startsWith("—:"))) return null;
  return text;
}

function visitPieces(visit: RecordVisit, findings: RecordFinding[], cfg: StateProfileConfig): Piece[] {
  const label = visitKindLabel({
    is_complaint: visit.isComplaint,
    inspection_type: visit.inspectionType,
    source_agency: `${cfg.code}-`,
    raw_data: visit.raw,
  });
  const header = `${formatLongDate(visit.inspectionDate)} — ${label}`;
  const withheld = orHomeWithholdsCitationClaims({ state: cfg.code });
  const extras: string[] = [];
  const outcome = visit.raw?.outcome?.trim() ?? "";
  if (outcome) extras.push(`Outcome on file: ${outcome}`);
  if (
    storedSummaryIsUsable(visit.narrativeSummary) &&
    !(withheld && orTextHasRuleCode(visit.narrativeSummary))
  ) {
    extras.push(`Plain-language summary:\n${visit.narrativeSummary?.trim()}`);
  }
  const note = withheld ? null : visitNote(visit, findings);
  if (note) extras.push(`Inspector note:\n${note}`);
  if (visit.isComplaint && outcome === "Substantiated" && findings.length === 0) {
    extras.push(
      "Substantiated — the state found a violation and issued a citation. Full citation details are on file with the state.",
    );
  }

  const unfinished = unfinishedInspectionSentence(cfg.code, {
    is_complaint: visit.isComplaint,
    inspection_type: visit.inspectionType,
    raw_data: { narrative: visit.raw?.narrative ?? undefined },
  });
  if (unfinished) extras.push(`This inspection was not finished. The inspector wrote: "${unfinished}"`);

  const link = stateReportLink(visit.sourceUrl);
  const report = link
    ? `${link.opensReport ? "Report" : "Report, listed by date on the state's page for this home"}: ${link.href}`
    : "";

  if (withheld) {
    const lines = [header, ...extras];
    const hasPlainSummary = extras.some((line) => line.startsWith("Plain-language summary:"));
    if (!hasPlainSummary) lines.push(OR_REPORT_TEXT_NOT_LOADED);
    if (report) lines.push(report);
    return [{ text: lines.join("\n"), visitId: visit.id, findingCount: findings.length }];
  }

  if (findings.length === 0) {
    const none = unfinished
      ? "No citations in the records we hold for the part that was inspected."
      : "No citations in the records we hold.";
    const lines = [header, ...extras, none];
    if (report) lines.push(report);
    return [{ text: lines.join("\n"), visitId: visit.id, findingCount: 0 }];
  }

  return findings.map((finding, index) => {
    const body = formatFinding(finding, cfg);
    const parts = index === 0 ? [header, ...extras, body] : [body];
    if (report && index === findings.length - 1) parts.push(report);
    return {
      text: parts.join("\n\n"),
      visitId: visit.id,
      findingCount: 1,
    };
  });
}

function countPhrase(count: number, singular: string, plural: string): string {
  return `${count} ${count === 1 ? singular : plural}`;
}

function recordSummary(visits: RecordVisit[], findings: RecordFinding[], olderVisitCount: number): string {
  if (visits.length === 0) {
    const older =
      olderVisitCount > 0
        ? ` ${countPhrase(olderVisitCount, "visit", "visits")} from before 2021 ${olderVisitCount === 1 ? "is" : "are"} on the profile.`
        : "";
    return `No inspections since January 1, 2021 are in the file we hold.${older}`;
  }

  const cited = findings.filter((finding) => !isPdfOnly(finding));
  const visitsWithFindings = new Set(cited.map((finding) => finding.inspectionId)).size;
  const pdfVisits = new Set(findings.filter(isPdfOnly).map((finding) => finding.inspectionId)).size;
  const pdf =
    pdfVisits === 0
      ? ""
      : ` For ${countPhrase(pdfVisits, "visit", "visits")} we hold only a link to the state's PDF, and nothing in it is counted here.`;
  const citations =
    cited.length === 0
      ? pdfVisits > 0
        ? pdf
        : " None of them has a citation in the file we hold."
      : ` ${countPhrase(visitsWithFindings, "of them has citations", "of them have citations")} (${cited.length} in all).${pdf}`;
  const complaints = visits.filter((visit) => visit.isComplaint).length;
  const complaint =
    complaints === 0
      ? " None of these visits is marked as a complaint investigation."
      : complaints === 1
        ? " 1 of these visits is marked as a complaint investigation."
        : ` ${complaints} of these visits are marked as a complaint investigation.`;
  const older =
    olderVisitCount > 0
      ? ` ${countPhrase(olderVisitCount, "visit", "visits")} from before 2021 ${olderVisitCount === 1 ? "is" : "are"} on the profile.`
      : "";
  const visitWord = visits.length === 1 ? "visit" : "visits";
  return `${visits.length} ${visitWord} since January 1, 2021.${citations}${complaint}${older}`;
}

function remainder(shown: Piece[], omitted: Piece[], profileUrl: string): string {
  const omittedFindings = omitted.reduce((total, piece) => total + piece.findingCount, 0);
  const shownVisits = new Set(shown.map((piece) => piece.visitId));
  const omittedVisits = new Set(
    omitted.filter((piece) => !shownVisits.has(piece.visitId)).map((piece) => piece.visitId),
  ).size;
  if (omittedFindings === 0 && omittedVisits === 0) return "";
  const visitNoun = shown.length === 0 ? "visit" : "older visit";
  const visitNouns = shown.length === 0 ? "visits" : "older visits";
  const missing: string[] = [];
  if (omittedFindings > 0) missing.push(countPhrase(omittedFindings, "finding", "findings"));
  if (omittedVisits > 0) missing.push(countPhrase(omittedVisits, visitNoun, visitNouns));
  const verb = missing.length === 1 && omittedFindings + omittedVisits === 1 ? "is" : "are";
  return `This email stops here so the message can be delivered. ${missing.join(" and ")} ${verb} not shown above. The rest is on the profile: ${profileUrl}`;
}

function pack(
  pieces: Piece[],
  suffix: string,
  cap: number,
  profileUrl: string,
): { text: string; truncated: boolean } {
  const full = joinParts([joinParts(pieces.map((piece) => piece.text)), suffix]);
  if (full.length <= cap) return { text: full, truncated: false };

  let taken = 0;
  let bodyLength = 0;
  for (let index = 0; index < pieces.length; index += 1) {
    const nextBody = bodyLength + (index > 0 ? SEPARATOR.length : 0) + pieces[index].text.length;
    const note = remainder(pieces.slice(0, index + 1), pieces.slice(index + 1), profileUrl);
    const tail = joinParts([note, suffix]);
    const total = nextBody + (tail ? SEPARATOR.length + tail.length : 0);
    if (total > cap) break;
    bodyLength = nextBody;
    taken = index + 1;
  }

  const shown = pieces.slice(0, taken);
  const omitted = pieces.slice(taken);
  const text = joinParts([
    joinParts(shown.map((piece) => piece.text)),
    remainder(shown, omitted, profileUrl),
    suffix,
  ]);
  if (text.length <= cap) return { text, truncated: true };

  const short = `This email stops here so the message can be delivered. The rest is on the profile: ${profileUrl}`;
  const fallback = joinParts([short, suffix]);
  return { text: fallback.length <= cap ? fallback : short, truncated: true };
}

export function formatInspectionRecord(input: {
  cfg: StateProfileConfig;
  visits: readonly RecordVisit[];
  findings: readonly RecordFinding[];
  olderVisitCount: number;
  alerts: boolean;
  facilityUrl: string;
  charCap?: number;
}): FormattedInspectionRecord {
  const visits = [...input.visits].sort(
    (a, b) => dayKey(b.inspectionDate).localeCompare(dayKey(a.inspectionDate)) || a.id.localeCompare(b.id),
  );
  const countable = input.findings.filter((finding) =>
    isCountableCitationFor(input.cfg.code, finding.code),
  );
  const byVisit = new Map<string, RecordFinding[]>();
  for (const finding of countable) {
    const list = byVisit.get(finding.inspectionId) ?? [];
    list.push(finding);
    byVisit.set(finding.inspectionId, list);
  }
  for (const list of byVisit.values()) {
    list.sort((a, b) => a.id.localeCompare(b.id));
  }

  const pieces: Piece[] = [];
  for (const visit of visits) {
    pieces.push(...visitPieces(visit, byVisit.get(visit.id) ?? [], input.cfg));
  }
  if (pieces.length === 0) {
    pieces.push({
      text: "No inspections since January 1, 2021 are in the file we hold.",
      visitId: "",
      findingCount: 0,
    });
  }

  const suffix = input.alerts
    ? "You are also signed up to hear when the state posts a new inspection of this home."
    : "";
  const preface =
    "Text marked verbatim is copied from the state file. Plain-language summaries, and any text marked as a summary, are written by StarlynnCare from that file.";
  const cap = input.charCap ?? RECORDS_EMAIL_CHAR_CAP;
  const room = Math.max(0, cap - preface.length - SEPARATOR.length);
  const packed = pack(pieces, suffix, room, input.facilityUrl);
  return {
    recordSummary: recordSummary(visits, countable, input.olderVisitCount),
    recentEventsText: joinParts([preface, packed.text]),
    truncated: packed.truncated,
  };
}
