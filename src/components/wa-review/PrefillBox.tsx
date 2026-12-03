import { PREFILL_BOX_LABEL } from "@/lib/wa-review/loadQueue";
import type { AgentPrefill } from "@/lib/wa-review/types";

function line(value: string | number | null): string {
  if (value === null || value === "") return "—";
  return String(value);
}

function list(values: string[]): string {
  return values.length > 0 ? values.join(", ") : "—";
}

export function PrefillBox({ prefill }: { prefill: AgentPrefill }) {
  const rows: [string, string][] = [
    ["This letter", line(prefill.this_letter_date)],
    ["Letter kind", line(prefill.letter_kind)],
    ["Letter count", line(prefill.letter_count)],
    ["Cited report date", line(prefill.cited_report_date)],
    ["Cited report kind", line(prefill.cited_report_kind)],
    ["Cited sections", list(prefill.cited_report_sections)],
    ["Back in compliance", line(prefill.back_in_compliance_date)],
    ["Older statement sections", list(prefill.older_statement_sections)],
    ["Note", prefill.note],
  ];

  return (
    <aside
      className="rounded-xl border px-5 py-4"
      style={{
        borderColor: "var(--color-gold)",
        background: "var(--color-gold-soft)",
      }}
    >
      <p
        className="font-[family-name:var(--font-mono)] text-[12px] uppercase tracking-[0.08em]"
        style={{ color: "var(--color-ink)" }}
      >
        {PREFILL_BOX_LABEL}
      </p>
      <dl className="mt-3 space-y-2">
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt
              className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.06em]"
              style={{ color: "var(--color-ink-3)" }}
            >
              {label}
            </dt>
            <dd className="text-[14px] leading-relaxed" style={{ color: "var(--color-ink)" }}>
              {value}
            </dd>
          </div>
        ))}
      </dl>
    </aside>
  );
}
