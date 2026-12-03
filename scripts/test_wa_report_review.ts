/**
 * Why this suite exists:
 * A follow-up letter that closes a complaint or an earlier follow-up is one
 * visit: the cited report. Storing the letter as a second, empty visit would
 * publish a date the department did not inspect. A missing DSHS file cannot
 * be approved. The proxy may fetch the working Anchor of Hope PDF and no
 * other host.
 *
 * Run: npm run test:wa-review
 */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { findBannedPhrases } from "../src/lib/wa-review/bannedPhrases";
import { decide, formStart, visitsFromPrefill } from "../src/lib/wa-review/decide";
import { MISSING_FILE_LABEL, PREFILL_BOX_LABEL, reviewRecords } from "../src/lib/wa-review/loadQueue";
import { fortressPdfAllowed, pdfBytes } from "../src/lib/wa-review/pdfProxy";
import { INSPECTION_TYPES, type LoaderGuess } from "../src/lib/wa-review/types";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const EC_PDF =
  "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755641/inspections/2025/R%20Anchor%20of%20Hope%205%20LLC%2064892%20-%20ec.pdf";

function byLicense(license: string) {
  const row = reviewRecords().find((item) => item.queue.license === license);
  assert.ok(row, license);
  return row;
}

const complaint = byLicense("0000754358");
const followUpReport = byLicense("0000754935");
const missingA = byLicense("0000755875");
const missingB = byLicense("0000758587");
const replacement = byLicense("0000755641");

assert.equal(reviewRecords().length, 55);

assert.deepEqual(INSPECTION_TYPES.includes("complaint"), true);

const complaintVisits = visitsFromPrefill(complaint.prefill, false);
assert.equal(complaintVisits.length, 1);
assert.equal(complaintVisits[0].inspection_date, "2026-06-12");
assert.equal(complaintVisits[0].inspection_type, "complaint");
assert.equal(complaintVisits[0].is_complaint, true);
assert.deepEqual(complaintVisits[0].cited_sections, ["388-76-10400"]);
assert.equal(complaintVisits[0].citation_count, 1);
assert.notEqual(complaintVisits[0].inspection_date, complaint.prefill.this_letter_date);

const followVisits = visitsFromPrefill(followUpReport.prefill, false);
assert.equal(followVisits.length, 1);
assert.equal(followVisits[0].inspection_date, "2026-04-07");
assert.equal(followVisits[0].inspection_type, "follow_up");
assert.equal(followVisits[0].is_complaint, false);
assert.deepEqual(followVisits[0].cited_sections, ["388-76-10430"]);
assert.notEqual(followVisits[0].inspection_date, followUpReport.prefill.this_letter_date);

for (const record of reviewRecords()) {
  if (!record.prefill.letter_kind) continue;
  const visits = visitsFromPrefill(record.prefill, record.queue.source_missing);
  assert.ok(visits.length <= 1, record.queue.license);
  if (record.prefill.letter_kind !== "follow_up") continue;
  assert.equal(visits.length, 1);
  assert.equal(visits[0].inspection_date, record.prefill.cited_report_date);
  assert.equal(visits[0].inspection_type, record.prefill.cited_report_kind);
  assert.equal(visits[0].is_complaint, record.prefill.cited_report_kind === "complaint");
  assert.notEqual(visits[0].inspection_date, record.prefill.this_letter_date);
}

const loader: LoaderGuess = {
  visit_date: "2020-01-01",
  inspection_type: "full",
  sections: ["388-76-10000"],
};
const started = formStart(complaint.prefill, loader);
assert.equal(started.source, "prefill");
assert.equal(started.inspection_date, "2026-06-12");
assert.equal(started.inspection_type, "complaint");

const fromLoader = formStart(null, loader);
assert.equal(fromLoader.source, "loader");
assert.equal(fromLoader.inspection_date, "2020-01-01");
assert.deepEqual(fromLoader.sections, ["388-76-10000"]);

const emptyReading = formStart(missingA.prefill, loader);
assert.equal(emptyReading.source, "prefill");
assert.equal(emptyReading.inspection_date, "");
assert.equal(emptyReading.inspection_type, "");

assert.equal(decide({
  action: "approve",
  sourceMissing: true,
  inspectionDate: "2026-01-01",
  inspectionType: "full",
  sections: [],
  note: "",
}).ok, false);

const skipped = decide({
  action: "skip",
  sourceMissing: true,
  inspectionDate: "",
  inspectionType: "",
  sections: [],
  note: "",
});
assert.equal(skipped.ok && skipped.status, "skipped");

assert.equal(missingA.queue.source_missing, true);
assert.equal(missingB.queue.source_missing, true);
assert.equal(
  reviewRecords().filter((row) => row.queue.source_missing).length,
  2,
);

assert.equal(fortressPdfAllowed(EC_PDF), true);
assert.equal(fortressPdfAllowed(replacement.queue.url), true);
assert.match(decodeURIComponent(replacement.queue.url), /64892 - ec\.pdf$/);
assert.equal(
  fortressPdfAllowed("https://example.com/dshs/adsaapps/lookup/RCSForms/x.pdf"),
  false,
);
assert.equal(
  fortressPdfAllowed("https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/../secret.pdf"),
  false,
);
assert.equal(
  fortressPdfAllowed("http://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/x.pdf"),
  false,
);
assert.equal(pdfBytes(new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d])), true);
assert.equal(pdfBytes(new TextEncoder().encode("<!DOCTYPE html>")), false);

const banned = decide({
  action: "approve",
  sourceMissing: false,
  inspectionDate: "2026-06-12",
  inspectionType: "complaint",
  sections: ["388-76-10400"],
  note: "This home is the best.",
});
assert.equal(banned.ok, false);
assert.deepEqual(findBannedPhrases("None on record"), ["None on record", "on record"]);
assert.deepEqual(findBannedPhrases("No deficiencies were written."), []);
assert.deepEqual(findBannedPhrases("No citations in the last 3 years."), []);

assert.equal(PREFILL_BOX_LABEL, "Unverified machine reading. Check against the PDF");
assert.equal(MISSING_FILE_LABEL, "Source file missing at DSHS");

const migration = readFileSync(
  path.join(ROOT, "supabase/migrations/0090_wa_report_reviews.sql"),
  "utf8",
);
assert.match(migration, /agent_prefill_note text/);
assert.match(migration, /agent_prefill jsonb/);
assert.match(migration, /'complaint'/);
assert.match(migration, /source_missing = false OR status <> 'approved'/);

const asis = byLicense("0000754652");
assert.equal(asis.prefill.cited_report_sections.length, 13);
assert.ok(asis.prefill.cited_report_sections.includes("388-112A-0200"));

const fields = [
  "license",
  "this_letter_date",
  "letter_kind",
  "letter_count",
  "cited_report_date",
  "cited_report_kind",
  "cited_report_sections",
  "back_in_compliance_date",
  "older_statement_sections",
  "note",
] as const;
const raw = JSON.parse(
  readFileSync(path.join(ROOT, "data/wa_review_prefill_20261203.json"), "utf8"),
) as Record<string, unknown>[];
assert.equal(raw.length, 55);
for (const row of raw) {
  for (const field of fields) {
    assert.ok(field in row, String(field));
  }
}

const dry = execFileSync("python3", ["scripts/seed_wa_report_reviews.py"], {
  cwd: ROOT,
  encoding: "utf8",
});
assert.match(dry, /dry run: 55 licenses/);
assert.doesNotMatch(dry, /pending rows/);

let applyCode = 0;
try {
  execFileSync("python3", ["scripts/seed_wa_report_reviews.py", "--apply"], {
    cwd: ROOT,
    encoding: "utf8",
    env: { ...process.env, DATABASE_URL: "" },
  });
} catch (err) {
  applyCode = (err as { status?: number }).status ?? 0;
}
assert.equal(applyCode, 2);

console.log("wa-review tests passed");
