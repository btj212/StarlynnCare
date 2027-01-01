import { onlineState } from "@/lib/states/online";
import { formatInspectionListDate } from "@/lib/format/formatRecordDate";

/** The state's source line, with the day this home's record was read. */
export function onlineSourceCredit(credit: string, checkedAt: string | null | undefined): string {
  const day = checkedAt?.slice(0, 10);
  if (day) return credit.replace("{date}", formatInspectionListDate(day, "day"));
  return credit.replace(/ (?:Read|Accessed) \{date\}\./, "");
}

/**
 * What the state's file leaves out, and the credit the state asks for. Printed
 * under the visit list. Nothing for a state that is not in `states/online`.
 */
export function OnlineStateNotes({
  stateCode,
  checkedAt,
}: {
  stateCode: string | null | undefined;
  checkedAt?: string | null;
}) {
  const state = onlineState(stateCode);
  if (!state) return null;
  return (
    <div className="mt-8 border-t border-clearing-rule pt-5 font-[family-name:var(--font-sans)] text-[14px] leading-relaxed text-ink-3">
      <p className="m-0 font-semibold text-ink-2">About this record</p>
      <ul className="my-2 list-disc space-y-1 pl-5">
        {state.caveats.map((caveat) => (
          <li key={caveat}>{caveat}</li>
        ))}
      </ul>
      <p className="m-0">{onlineSourceCredit(state.sourceCredit, checkedAt)}</p>
    </div>
  );
}
