import { getServiceClient } from "@/lib/supabase/server";
import type { ReviewStatus, StoredVisit } from "@/lib/wa-review/types";

export type SaveResult = { stored: true } | { stored: false; reason: string };

/**
 * Writes one decision when the review table exists. The migration is not
 * applied by this app, so a missing table leaves the decision unstored.
 */
const STATUSES: readonly ReviewStatus[] = [
  "pending",
  "approved",
  "skipped",
  "needs_second_look",
];

export async function readStatus(license: string): Promise<ReviewStatus | null> {
  if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.SUPABASE_SERVICE_ROLE_KEY) {
    return null;
  }
  const supabase = getServiceClient();
  const { data, error } = await supabase
    .from("wa_report_reviews")
    .select("status")
    .eq("license", license)
    .maybeSingle();
  if (error || !data) return null;
  const status = String(data.status);
  return STATUSES.find((item) => item === status) ?? null;
}

export async function saveDecision(input: {
  license: string;
  status: ReviewStatus;
  visit: StoredVisit | null;
  summary: string;
  reviewer: string;
  note: string;
}): Promise<SaveResult> {
  if (!process.env.NEXT_PUBLIC_SUPABASE_URL || !process.env.SUPABASE_SERVICE_ROLE_KEY) {
    return {
      stored: false,
      reason: "The decision is checked. The review table is not connected, so it was not saved.",
    };
  }
  const supabase = getServiceClient();
  const patch =
    input.status === "approved" && input.visit
      ? {
          status: "approved",
          inspection_date: input.visit.inspection_date,
          inspection_type: input.visit.inspection_type,
          cited_sections: input.visit.cited_sections,
          citation_count: input.visit.citation_count,
          is_complaint: input.visit.is_complaint,
          summary: input.summary,
          reviewer: input.reviewer,
          reviewer_note: input.note,
          decided_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }
      : {
          status: input.status,
          summary: input.summary,
          reviewer: input.reviewer,
          reviewer_note: input.note,
          decided_at: input.status === "pending" ? null : new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };
  const { data, error } = await supabase
    .from("wa_report_reviews")
    .update(patch)
    .eq("license", input.license)
    .select("license");
  if (error || !data || data.length === 0) {
    return {
      stored: false,
      reason: "The decision is checked. The review table did not take the write.",
    };
  }
  return { stored: true };
}
