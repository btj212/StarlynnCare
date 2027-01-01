/**
 * Visit labels for the inspection record.
 * A facility-reported incident is not an annual compliance visit.
 * States that only store "inspection" or "routine" keep the annual label.
 *
 * A regulator string that names more than one kind keeps every kind.
 * Arizona "Complaint;Compliance (Annual)" is not a complaint investigation alone.
 * The complaint flag does not erase the other kind, and a second kind does
 * not erase the complaint.
 */

import { onlineStateForAgency } from "@/lib/states/online";

const SPECIFIC_VISIT_LABELS: Record<string, string> = {
  facility_reported_incident: "Facility-reported incident",
  desk_audit: "Desk audit",
  initial: "Initial licensing visit",
  special: "Special survey",
  focused: "Focused visit",
  "follow-up": "Follow-up visit",
  follow_up: "Follow-up visit",
  monitoring: "Monitoring visit",
  chow: "Change of ownership",
  "change of ownership": "Change of ownership",
};

const PART_DISPLAY: Record<string, string> = {
  "facility reported incident": "Facility-reported incident",
  "compliance (annual)": "Compliance (Annual)",
  "compliance (initial)": "Compliance (Initial)",
  "initial monitoring": "Initial Monitoring",
  monitoring: "Monitoring",
  "state licensure": "State licensure",
  "initial licensure": "Initial licensure",
  "licensure special survey": "Licensure special survey",
  "licensure initial survey": "Initial licensing visit",
  "licensure first probationary licensure survey": "Licensure first probationary survey",
  survey: "Survey",
  health: "Health survey",
  "general inspection": "General inspection",
  chow: "change of ownership",
  "change of ownership": "change of ownership",
};

/** Plural noun for the non-complaint kind, used in the summary sentence. */
const ALSO_PHRASE: Record<string, { plural: string; singular: string }> = {
  "compliance (annual)": {
    plural: "annual compliance inspections",
    singular: "an annual compliance inspection",
  },
  "compliance (initial)": {
    plural: "initial compliance inspections",
    singular: "an initial compliance inspection",
  },
  "initial monitoring": {
    plural: "initial monitoring visits",
    singular: "an initial monitoring visit",
  },
  monitoring: {
    plural: "monitoring visits",
    singular: "a monitoring visit",
  },
  "state licensure": {
    plural: "state licensure surveys",
    singular: "a state licensure survey",
  },
  "initial licensure": {
    plural: "initial licensure surveys",
    singular: "an initial licensure survey",
  },
  "facility reported incident": {
    plural: "facility-reported incidents",
    singular: "a facility-reported incident",
  },
  survey: { plural: "surveys", singular: "a survey" },
  health: { plural: "health surveys", singular: "a health survey" },
  "general inspection": {
    plural: "general inspections",
    singular: "a general inspection",
  },
  chow: {
    plural: "changes of ownership",
    singular: "a change of ownership",
  },
  "change of ownership": {
    plural: "changes of ownership",
    singular: "a change of ownership",
  },
};

const SURVEY_PLUS_COMPLAINT = new Set(["survey", "health", "general inspection"]);

export type VisitKindInput = {
  is_complaint: boolean;
  inspection_type: string | null;
  /** "NY-DOH". A state loaded from its own website names its visits in its own words. */
  source_agency?: string | null;
  raw_data?: {
    inspection_type_raw?: string | null;
    survey_category?: string | null;
    survey_subtype?: string | null;
    /** Texas HHSC visit history columns. */
    full_book_type?: string | null;
    visit_sequence?: string | null;
  } | null;
};

export type VisitDescription = {
  label: string;
  /** The official type names a complaint and at least one other kind. */
  combined: boolean;
  /** Shared plural for that other kind. Null when the other kinds differ. */
  alsoPhrase: string | null;
  alsoSingular: string | null;
};

type KindPart = {
  key: string;
  display: string;
  complaint: boolean;
};

function clean(value: string | null | undefined): string {
  return (value ?? "").replace(/\s+/g, " ").trim();
}

/** Colorado disambiguates two surveys on one day with " · event key". */
function storedType(inspectionType: string | null): string {
  const text = clean(inspectionType);
  const split = text.split(" · ");
  return split[0]?.trim() ?? "";
}

function officialText(input: VisitKindInput): string | null {
  const raw = input.raw_data;
  const arizona = clean(raw?.inspection_type_raw);
  if (arizona.includes(";")) return arizona;
  const missouri = clean(raw?.survey_category);
  if (missouri.includes(",")) return missouri;
  const illinois = clean(raw?.survey_subtype);
  if (illinois.includes(";")) return illinois;
  const stored = storedType(input.inspection_type);
  if (!stored) return null;
  if (stored.includes(",")) return stored;
  if (/\(combined\)/i.test(stored)) return stored;
  if (/\band\b/i.test(stored) && /complaint/i.test(stored)) return stored;
  return null;
}

function kindKey(part: string): string {
  const key = part.toLowerCase();
  if (key === "complaint original investigation" || key === "complaint investigation") {
    return "complaint";
  }
  if (key === "facility-reported incident") return "facility reported incident";
  if (key === "chow" || key === "change of ownership") return "chow";
  return key;
}

function complaintDisplay(original: string): string {
  return /^complaint$/i.test(original) ? "Complaint" : "Complaint investigation";
}

function displayFor(original: string, key: string): string {
  if (key === "complaint") return complaintDisplay(original);
  if (key === "facility reported incident") return "Facility-reported incident";
  if (key === "health") return "Health survey";
  if (key === "survey") return "Survey";
  if (key === "general inspection") return "General inspection";
  if (key === "chow") return "change of ownership";
  if (original !== original.toUpperCase()) return original;
  const known = PART_DISPLAY[key];
  if (known) return known;
  return original.toLowerCase().replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
}

function partsFromText(text: string): KindPart[] {
  const pieces = text.includes(";")
    ? text.split(";").map((piece) => {
        const eq = piece.indexOf("=");
        return clean(eq >= 0 ? piece.slice(eq + 1) : piece);
      })
    : text.includes(",")
      ? text.split(",").map((piece) => clean(piece))
      : [clean(text)];
  const seen = new Set<string>();
  const parts: KindPart[] = [];
  for (const piece of pieces) {
    if (!piece) continue;
    const key = kindKey(piece);
    if (seen.has(key)) continue;
    seen.add(key);
    parts.push({
      key,
      display: displayFor(piece, key),
      complaint: key === "complaint" || key.startsWith("complaint "),
    });
  }
  return parts;
}

function joinParts(parts: KindPart[]): string {
  const words = parts.map((part) => part.display);
  if (words.length <= 1) return words[0] ?? "";
  if (words.length === 2) return `${words[0]} and ${words[1]}`;
  return `${words.slice(0, -1).join(", ")}, and ${words[words.length - 1]}`;
}

function alsoFor(parts: KindPart[]): { plural: string; singular: string } | null {
  const extras = parts.filter((part) => !part.complaint);
  if (extras.length !== 1) return null;
  return ALSO_PHRASE[extras[0].key] ?? null;
}

function described(label: string, combined: boolean, also: { plural: string; singular: string } | null): VisitDescription {
  return {
    label,
    combined,
    alsoPhrase: combined ? also?.plural ?? null : null,
    alsoSingular: combined ? also?.singular ?? null : null,
  };
}

function singleLabel(input: VisitKindInput): string {
  const complaint =
    input.is_complaint || storedType(input.inspection_type).toLowerCase() === "complaint";
  if (complaint) return "Complaint Investigation";
  const key = storedType(input.inspection_type).toLowerCase();
  if (key === "other") return "Other Visit";
  return SPECIFIC_VISIT_LABELS[key] ?? "Annual Compliance Visit";
}

/**
 * Texas HHSC visit history. A full inspection is for a license renewal or a
 * new license. "Investigation" covers both complaints and incidents the home
 * reported itself, and the file does not say which, so the label names both.
 */
function texasLabel(input: VisitKindInput): string | null {
  const type = clean(input.inspection_type);
  const safety = type === "Life Safety Code";
  if (!safety && type !== "Health Visit") return null;
  const full = clean(input.raw_data?.full_book_type).toLowerCase();
  const followUp = clean(input.raw_data?.visit_sequence).toLowerCase() === "follow-up";
  const kinds: string[] = [];
  if (full === "renewal") kinds.push("License renewal inspection");
  if (full === "initial") kinds.push("New license inspection");
  if (input.is_complaint) kinds.push("Complaint or incident investigation");
  if (kinds.length === 0) kinds.push(safety ? "Building safety inspection" : "Inspection");
  const [first, second] = kinds;
  const label = second ? `${first} and ${second.toLowerCase()}` : first;
  const notes = [safety && !label.startsWith("Building") ? "building safety" : null, followUp ? "follow-up" : null].filter(Boolean);
  return notes.length > 0 ? `${label} (${notes.join(", ")})` : label;
}

/**
 * The state's own visit type, in plain words where its file in `states/online`
 * gives them. It never falls through to "Annual Compliance Visit".
 */
function onlineVisit(input: VisitKindInput): VisitDescription | null {
  const state = onlineStateForAgency(input.source_agency);
  if (!state) return null;
  const type = clean(input.inspection_type);
  const label = state.visitTypes[type] ?? (type || "Visit, type not stated");
  if (!input.is_complaint || label === "Complaint Investigation") return described(label, false, null);
  return described(/complaint/i.test(label) ? label : `${label} and complaint investigation`, true, null);
}

export function describeVisit(input: VisitKindInput): VisitDescription {
  const online = onlineVisit(input);
  if (online) return online;
  const texas = texasLabel(input);
  if (texas) return described(texas, false, null);
  const official = officialText(input);
  if (official) {
    if (/\(combined\)/i.test(official)) {
      return described(official, true, null);
    }
    const parts = partsFromText(official);
    if (parts.length > 1) {
      const combined = parts.some((part) => part.complaint) || input.is_complaint;
      return described(joinParts(parts), combined, alsoFor(parts));
    }
    if (/\band\b/i.test(official) && /complaint/i.test(official)) {
      return described(official, true, null);
    }
  }

  const stored = storedType(input.inspection_type).toLowerCase();
  if (input.is_complaint && SURVEY_PLUS_COMPLAINT.has(stored)) {
    const display = PART_DISPLAY[stored] ?? stored;
    const phrase = ALSO_PHRASE[stored] ?? null;
    return described(`${display} and complaint investigation`, true, phrase);
  }

  return described(singleLabel(input), false, null);
}

export function visitKindLabel(insp: VisitKindInput): string {
  return describeVisit(insp).label;
}

/**
 * Photo caption. A complaint-only visit stays "(complaint)".
 * A visit that also names another official kind uses that full label.
 */
export function lastInspectionKindNote(label: string | null | undefined, isComplaint: boolean): string {
  if (!isComplaint) return "";
  const text = (label ?? "").trim();
  if (!text || text === "Complaint Investigation") return " (complaint)";
  return ` (${text.toLowerCase()})`;
}

/** "Complaint and Compliance (Annual)" -> "a complaint and compliance (annual)". */
export function withArticle(label: string): string {
  const phrase = label
    .trim()
    .toLowerCase()
    .replace(/\bchow\b/g, "change of ownership");
  if (!phrase) return "an inspection";
  const article = /^[aeiou]/.test(phrase) ? "an" : "a";
  return `${article} ${phrase}`;
}

export type VisitKindTally = {
  complaintOnly: number;
  combined: number;
  alsoPhrase: string | null;
  alsoSingular: string | null;
};

/** Counts for the tour question. A combined visit is not a complaint investigation alone. */
export function summarizeVisitKinds(rows: VisitKindInput[]): VisitKindTally {
  let complaintOnly = 0;
  let combined = 0;
  let phrase: string | null = null;
  let singular: string | null = null;
  let mixed = false;
  for (const row of rows) {
    const visit = describeVisit(row);
    if (!visit.combined) {
      if (visit.label === "Complaint Investigation") complaintOnly += 1;
      continue;
    }
    combined += 1;
    if (!visit.alsoPhrase || !visit.alsoSingular) {
      mixed = true;
      continue;
    }
    if (phrase == null) {
      phrase = visit.alsoPhrase;
      singular = visit.alsoSingular;
    } else if (phrase !== visit.alsoPhrase) {
      mixed = true;
    }
  }
  return {
    complaintOnly,
    combined,
    alsoPhrase: mixed ? null : phrase,
    alsoSingular: mixed ? null : singular,
  };
}

/** Summary sentence. Citation counts stay in the sentence that calls this. */
export function combinedVisitNote(
  count: number,
  alsoPhrase: string | null,
  alsoSingular: string | null,
): string | null {
  if (count < 1) return null;
  if (alsoPhrase && alsoSingular) {
    return count === 1
      ? `1 of those visits was also ${alsoSingular}.`
      : `${count} of those visits were also ${alsoPhrase}.`;
  }
  return count === 1
    ? "1 of those visits lists more than one official visit type."
    : `${count} of those visits list more than one official visit type.`;
}
