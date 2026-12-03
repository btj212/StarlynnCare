import { getServiceClient } from "@/lib/supabase/server";
import type { StoredVisit } from "@/lib/wa-review/types";

export type SaveResult = { stored: true } | { stored: false; reason: string };

/**
 * Writes one decision when the review table exists. The migration is not
 * applied by this app, so a missing table leaves the decision unstored.
 */
export async function saveDecision(input: {
  license: string;
  status: "approved" | "skipped";
  visit: StoredVisit | null;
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
          reviewer_note: input.note,
          decided_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }
      : {
          status: "skipped",
          reviewer_note: input.note,
          decided_at: new Date().toISOString(),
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
