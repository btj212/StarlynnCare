export const INSPECTION_TYPES = [
  "full",
  "follow_up",
  "complaint",
  "consultation",
] as const;

export type InspectionType = (typeof INSPECTION_TYPES)[number];

export type LetterKind = "full" | "follow_up" | "consultation";

export type CitedKind = "full" | "complaint" | "follow_up";

/** One object per license. Dates are YYYY-MM-DD. A missing PDF leaves the dates null. */
export type AgentPrefill = {
  license: string;
  this_letter_date: string | null;
  letter_kind: LetterKind | null;
  letter_count: number | null;
  cited_report_date: string | null;
  cited_report_kind: CitedKind | null;
  cited_report_sections: string[];
  back_in_compliance_date: string | null;
  older_statement_sections: string[];
  note: string;
};

export type LoaderGuess = {
  visit_date: string | null;
  inspection_type: InspectionType | null;
  sections: string[];
};

export type ReviewStatus = "pending" | "approved" | "skipped" | "needs_second_look";

export const ASIS_LICENSE = "0000754652";

export const ASIS_COUNT_NOTE =
  "Stored count 12; letter lists 13 including 388-112A-0200. Check before approving.";

export type QueueRow = {
  license: string;
  facility_name: string;
  url: string;
  posted_month: string | null;
  cohort: string | null;
  reason: string | null;
  pages: string | null;
  source_missing: boolean;
  queued_url: string;
  loader_visit_date: string | null;
  loader_sections: string[];
  loader_inspection_type: InspectionType | null;
};

export type FormStart = {
  inspection_date: string;
  inspection_type: InspectionType | "";
  sections: string[];
  source: "prefill" | "loader";
};

export type StoredVisit = {
  inspection_date: string;
  inspection_type: InspectionType;
  cited_sections: string[];
  citation_count: number;
  is_complaint: boolean;
};

export function isInspectionType(value: string): value is InspectionType {
  return (INSPECTION_TYPES as readonly string[]).includes(value);
}

/** A complaint report is the only kind that sets the complaint flag. */
export function isComplaintKind(kind: string): boolean {
  return kind === "complaint";
}
