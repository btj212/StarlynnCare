/**
 * Why this exists: the Illinois hub said "Data refreshed December 15" while the
 * newest Illinois visit was from May 9, and Colorado said May 18 with visits
 * through December 9. A hub states the newest visit and the last load, by source.
 *
 * Run: npm run test:state-record-dates
 */
import assert from "node:assert/strict";
import { newestVisitNote } from "../src/lib/city-hub/stats";
import { loadStateRecordDates, pickRecordDates, recordDateLines } from "../src/lib/data/stateRecordDates";

const added = [{ inspection_date: "2024-02-01", created_at: "2026-11-01T08:00:00Z" }];

// The two dates come from different rows, so an old load date cannot pose as a visit.
const illinois = pickRecordDates([{ inspection_date: "2026-05-09", created_at: "2026-10-30T08:00:00Z" }], added);
assert.deepEqual(illinois, { newestVisit: "2026-05-09", newestVisitPrecision: "day", lastAdded: "2026-11-01" });

// Minnesota stored a December 21 date on a row loaded December 20. That is not a visit we hold.
const minnesota = pickRecordDates(
  [
    { inspection_date: "2026-12-21", created_at: "2026-12-20T13:55:58Z" },
    { inspection_date: "2026-12-11", created_at: "2026-12-20T13:55:58Z" },
  ],
  [{ inspection_date: "2026-12-11", created_at: "2026-12-20T13:55:58Z" }],
);
assert.equal(minnesota?.newestVisit, "2026-12-11");

// Washington posts a month. The page must not print a day the state did not give.
const washington = pickRecordDates(
  [{ inspection_date: "2026-12-01", created_at: "2026-12-20T13:55:58Z", washington: true }],
  [{ inspection_date: "2026-12-01", created_at: "2026-12-20T13:55:58Z" }],
);
assert.deepEqual(recordDateLines({ state: washington, cms: null }, "DSHS"), [
  "DSHS records: newest visit December 2026, records last added December 20, 2026",
]);

// Nursing homes load from CMS on their own schedule and get their own line.
assert.deepEqual(
  recordDateLines(
    {
      state: { newestVisit: "2026-12-08", newestVisitPrecision: "day", lastAdded: "2026-12-20" },
      cms: { newestVisit: "2026-03-19", newestVisitPrecision: "day", lastAdded: "2026-05-25" },
    },
    "PA DHS",
  ),
  [
    "PA DHS records: newest visit December 8, 2026, records last added December 20, 2026",
    "CMS nursing home surveys: newest visit March 19, 2026, records last added May 25, 2026",
  ],
);

// No rows, or a failed read, prints no date.
assert.equal(pickRecordDates([], []), null);
assert.deepEqual(recordDateLines(null, "IDPH"), []);

// A city page does not print a CMS survey date as the state's. 253 cities had a CMS row on top.
const listed = new Set(["home", "nursing"]);
const visits = [
  { id: "1", facility_id: "home", inspection_date: "2025-12-08", source_agency: "PA-DHS-OLTL" },
  { id: "2", facility_id: "nursing", inspection_date: "2026-03-19", source_agency: "CMS" },
  { id: "3", facility_id: "unlisted", inspection_date: "2026-04-01", source_agency: "PA-DHS-OLTL" },
];
assert.equal(
  newestVisitNote(visits, listed, "PA"),
  "Newest state visit on file December 8, 2025 · Newest CMS nursing home survey on file March 19, 2026",
);
assert.equal(newestVisitNote(visits.slice(0, 1), listed, "PA"), "Newest visit on file December 8, 2025");
assert.equal(newestVisitNote(visits.slice(1, 2), listed, "PA"), "Newest CMS nursing home survey on file March 19, 2026");
assert.equal(
  newestVisitNote([{ id: "4", facility_id: "home", inspection_date: "2026-12-01", source_agency: "WA DSHS ADSA" }], listed, "WA"),
  "Newest visit on file December 2026",
);
assert.equal(newestVisitNote([], listed, "PA"), null);

/** Answers every read with one row, after `failures` timeouts per query. */
function stubClient(failures: number): Parameters<typeof loadStateRecordDates>[0] {
  const seen = new Map<string, number>();
  return {
    from() {
      const parts: string[] = [];
      const query = {
        select: () => query,
        eq: (column: string, value: unknown) => (parts.push(`${column}=${String(value)}`), query),
        neq: (column: string, value: unknown) => (parts.push(`${column}!=${String(value)}`), query),
        lte: () => query,
        order: (column: string) => (parts.push(column), query),
        limit: async () => {
          const key = parts.join("|");
          const tries = (seen.get(key) ?? 0) + 1;
          seen.set(key, tries);
          return tries <= failures
            ? { data: null, error: { message: "canceling statement due to statement timeout" } }
            : { data: [{ inspection_date: "2026-05-09", created_at: "2026-11-01T08:00:00Z" }], error: null };
        },
      };
      return query;
    },
  } as unknown as Parameters<typeof loadStateRecordDates>[0];
}

async function main() {
  // California's first uncached read passes the 3 second limit, and the repeat does not.
  const slow = await loadStateRecordDates(stubClient(2), "CA");
  assert.equal(slow?.state?.newestVisit, "2026-05-09");
  assert.equal(slow?.state?.lastAdded, "2026-11-01");

  // A read that keeps failing prints no date.
  const quiet = console.error;
  console.error = () => {};
  assert.equal(await loadStateRecordDates(stubClient(99), "CA"), null);
  console.error = quiet;

  console.log("state record dates: ok");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
