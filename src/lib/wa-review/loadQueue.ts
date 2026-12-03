import prefillJson from "../../../data/wa_review_prefill_20261203.json";
import queueJson from "../../../data/wa_review_queue_20261203.json";
import type { AgentPrefill, LoaderGuess, QueueRow } from "@/lib/wa-review/types";

export type ReviewRecord = {
  queue: QueueRow;
  prefill: AgentPrefill;
  loader: LoaderGuess;
};

function asPrefill(value: AgentPrefill): AgentPrefill {
  return value;
}

function asQueue(value: QueueRow): QueueRow {
  return value;
}

const prefills = (prefillJson as AgentPrefill[]).map(asPrefill);
const queue = (queueJson as QueueRow[]).map(asQueue);

const prefillByLicense = new Map(prefills.map((row) => [row.license, row]));

export function reviewRecords(): ReviewRecord[] {
  return queue.map((row) => {
    const prefill = prefillByLicense.get(row.license);
    if (!prefill) {
      throw new Error(`No agent prefill for license ${row.license}`);
    }
    return {
      queue: row,
      prefill,
      loader: {
        visit_date: row.loader_visit_date,
        inspection_type: row.loader_inspection_type,
        sections: row.loader_sections,
      },
    };
  });
}

export function reviewRecord(license: string): ReviewRecord | null {
  return reviewRecords().find((row) => row.queue.license === license) ?? null;
}

export const PREFILL_BOX_LABEL =
  "Unverified machine reading. Check against the PDF";

export const MISSING_FILE_LABEL = "Source file missing at DSHS";
