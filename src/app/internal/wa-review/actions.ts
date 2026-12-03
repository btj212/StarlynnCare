"use server";

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { decide, parseSectionField } from "@/lib/wa-review/decide";
import { reviewRecord } from "@/lib/wa-review/loadQueue";
import {
  REVIEW_COOKIE,
  passwordMatches,
  reviewCookieValue,
} from "@/lib/wa-review/password";
import { saveDecision } from "@/lib/wa-review/store";

export async function unlockReview(formData: FormData): Promise<void> {
  const attempt = String(formData.get("password") ?? "");
  if (!passwordMatches(attempt)) {
    redirect("/internal/wa-review/unlock?error=1");
  }
  const value = reviewCookieValue();
  if (!value) {
    redirect("/internal/wa-review/unlock?error=1");
  }
  const jar = await cookies();
  jar.set(REVIEW_COOKIE, value, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/internal/wa-review",
    maxAge: 60 * 60 * 12,
  });
  redirect("/internal/wa-review");
}

export type ReviewActionState = {
  error?: string;
  status?: "approved" | "skipped";
  stored?: boolean;
  visitLabel?: string;
};

export async function submitReview(
  _prev: ReviewActionState | null,
  formData: FormData,
): Promise<ReviewActionState> {
  const license = String(formData.get("license") ?? "");
  const record = reviewRecord(license);
  if (!record) {
    return { error: "That license is not in this queue." };
  }
  const action = formData.get("action") === "skip" ? "skip" : "approve";
  const decision = decide({
    action,
    sourceMissing: record.queue.source_missing,
    inspectionDate: String(formData.get("inspection_date") ?? ""),
    inspectionType: String(formData.get("inspection_type") ?? ""),
    sections: parseSectionField(String(formData.get("sections") ?? "")),
    note: String(formData.get("note") ?? ""),
  });
  if (!decision.ok) {
    return { error: decision.error };
  }
  const saved = await saveDecision({
    license,
    status: decision.status,
    visit: decision.status === "approved" ? decision.visit : null,
    note: String(formData.get("note") ?? ""),
  });
  if (decision.status === "skipped") {
    return {
      status: "skipped",
      stored: saved.stored,
      error: saved.stored ? undefined : saved.reason,
    };
  }
  const visit = decision.visit;
  return {
    status: "approved",
    stored: saved.stored,
    visitLabel: `${visit.inspection_date} · ${visit.inspection_type} · ${visit.citation_count} ${visit.citation_count === 1 ? "section" : "sections"}`,
    error: saved.stored ? undefined : saved.reason,
  };
}
