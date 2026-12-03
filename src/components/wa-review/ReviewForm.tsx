"use client";

import { useActionState } from "react";
import { submitReview, type ReviewActionState } from "@/app/internal/wa-review/actions";
import { INSPECTION_TYPES, type FormStart, type ReviewStatus } from "@/lib/wa-review/types";

const inputClass =
  "w-full rounded-lg border px-3 py-2 text-[15px] outline-none";

export function ReviewForm({
  license,
  start,
  summaryDraft,
  sourceMissing,
  closesCitedReport,
  currentStatus,
}: {
  license: string;
  start: FormStart;
  summaryDraft: string;
  sourceMissing: boolean;
  closesCitedReport: boolean;
  currentStatus: ReviewStatus;
}) {
  const [state, action, pending] = useActionState<ReviewActionState | null, FormData>(
    submitReview,
    null,
  );
  const shownStatus: ReviewStatus =
    state?.status === "needs_second_look" || state?.status === "pending"
      ? state.status
      : currentStatus;
  const secondLook = shownStatus === "needs_second_look";

  return (
    <form action={action} className="space-y-4">
      <input type="hidden" name="license" value={license} />
      <input type="hidden" name="current_status" value={shownStatus} />

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Summary
        <textarea
          className={`${inputClass} mt-1 text-[16px] leading-relaxed`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="summary"
          rows={8}
          defaultValue={summaryDraft}
          disabled={sourceMissing}
        />
      </label>

      <p className="text-[13px]" style={{ color: "var(--color-ink-3)" }}>
        {start.source === "prefill"
          ? "These fields start from the machine reading. Change anything that the PDF does not support."
          : "No machine reading to start from. These fields start from the loader guess."}
      </p>
      {closesCitedReport && (
        <p className="text-[13px]" style={{ color: "var(--color-ink-3)" }}>
          A follow-up letter is not its own visit. Approving stores the cited report once.
        </p>
      )}
      {secondLook && (
        <p className="text-[14px]" style={{ color: "var(--color-rust)" }}>
          This row needs a second look. Change that status before approving.
        </p>
      )}

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Report date
        <input
          className={`${inputClass} mt-1`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="inspection_date"
          defaultValue={start.inspection_date}
          placeholder="YYYY-MM-DD"
          disabled={sourceMissing}
        />
      </label>

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Report kind
        <select
          className={`${inputClass} mt-1`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="inspection_type"
          defaultValue={start.inspection_type}
          disabled={sourceMissing}
        >
          <option value="">Choose a kind</option>
          {INSPECTION_TYPES.map((kind) => (
            <option key={kind} value={kind}>
              {kind}
            </option>
          ))}
        </select>
      </label>

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Cited sections
        <textarea
          className={`${inputClass} mt-1 font-[family-name:var(--font-mono)] text-[13px]`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="sections"
          rows={4}
          defaultValue={start.sections.join(", ")}
          disabled={sourceMissing}
        />
      </label>

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Reviewer
        <input
          className={`${inputClass} mt-1`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="reviewer"
          autoComplete="name"
          disabled={sourceMissing}
        />
      </label>

      <label className="block text-[13px]" style={{ color: "var(--color-ink-2)" }}>
        Reviewer note
        <textarea
          className={`${inputClass} mt-1`}
          style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper)" }}
          name="note"
          rows={3}
        />
      </label>

      {state?.error && !state.status && (
        <p className="text-[14px]" style={{ color: "var(--color-rust)" }}>
          {state.error}
        </p>
      )}
      {state?.status === "approved" && (
        <p className="text-[14px]" style={{ color: "var(--color-teal)" }}>
          Approved as one visit: {state.visitLabel}
          {state.stored ? "" : ` ${state.error ?? "The table did not store it."}`}
        </p>
      )}
      {state?.status === "skipped" && (
        <p className="text-[14px]" style={{ color: "var(--color-teal)" }}>
          Marked skip.
          {state.stored ? "" : ` ${state.error ?? "The table did not store it."}`}
        </p>
      )}
      {state?.status === "needs_second_look" && (
        <p className="text-[14px]" style={{ color: "var(--color-teal)" }}>
          Marked for a second look.
          {state.stored ? "" : ` ${state.error ?? "The table did not store it."}`}
        </p>
      )}
      {state?.status === "pending" && (
        <p className="text-[14px]" style={{ color: "var(--color-teal)" }}>
          Status changed. You can approve this report.
          {state.stored ? "" : ` ${state.error ?? "The table did not store it."}`}
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <button
          type="submit"
          name="action"
          value="approve"
          disabled={sourceMissing || pending || secondLook}
          className="rounded-lg px-4 py-2 text-[14px] text-white disabled:opacity-40"
          style={{ background: "var(--color-teal)" }}
        >
          Approve this report
        </button>
        <button
          type="submit"
          name="action"
          value="needs_second_look"
          disabled={sourceMissing || pending || secondLook}
          className="rounded-lg border px-4 py-2 text-[14px] disabled:opacity-40"
          style={{ borderColor: "var(--color-ink)", color: "var(--color-ink)" }}
        >
          Needs a second look
        </button>
        {secondLook && (
          <button
            type="submit"
            name="action"
            value="reopen"
            disabled={pending}
            className="rounded-lg border px-4 py-2 text-[14px]"
            style={{ borderColor: "var(--color-teal)", color: "var(--color-teal)" }}
          >
            Change status
          </button>
        )}
        <button
          type="submit"
          name="action"
          value="skip"
          disabled={pending}
          className="rounded-lg border px-4 py-2 text-[14px]"
          style={{ borderColor: "var(--color-ink)", color: "var(--color-ink)" }}
        >
          Mark skip
        </button>
      </div>
    </form>
  );
}
