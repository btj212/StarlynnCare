"use client";

import { useActionState } from "react";
import { submitReview, type ReviewActionState } from "@/app/internal/wa-review/actions";
import { INSPECTION_TYPES, type FormStart } from "@/lib/wa-review/types";

const inputClass =
  "w-full rounded-lg border px-3 py-2 text-[15px] outline-none";

export function ReviewForm({
  license,
  start,
  sourceMissing,
  closesCitedReport,
}: {
  license: string;
  start: FormStart;
  sourceMissing: boolean;
  closesCitedReport: boolean;
}) {
  const [state, action, pending] = useActionState<ReviewActionState | null, FormData>(
    submitReview,
    null,
  );

  return (
    <form action={action} className="space-y-4">
      <input type="hidden" name="license" value={license} />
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

      <div className="flex flex-wrap gap-3">
        <button
          type="submit"
          name="action"
          value="approve"
          disabled={sourceMissing || pending}
          className="rounded-lg px-4 py-2 text-[14px] text-white disabled:opacity-40"
          style={{ background: "var(--color-teal)" }}
        >
          Approve this report
        </button>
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
