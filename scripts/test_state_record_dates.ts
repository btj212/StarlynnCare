/**
 * Why this exists: the Illinois hub said "Data refreshed December 15" while the
 * newest Illinois visit was from May 9, and Colorado said May 18 with visits
 * through December 9. A hub states the newest visit and the last load, by source.
 *
 * Run: npm run test:state-record-dates
 */
import assert from "node:assert/strict";
import { newestVisitNote } from "../src/lib/city-hub/stats";
import { recordDateLines, stateRecordDates, type VisitDateRow } from "../src/lib/data/stateRecordDates";

type Client = Parameters<typeof stateRecordDates>[0];

/** Any query is a failure: every state but Washington reads its dates from rows already loaded. */
const noQueries = {
  from() {
    throw new Error("record dates must not query for this state");
  },
} as unknown as Client;

function washingtonClient(answer: { data: unknown; error: { message: string } | null }): Client {
  const query = { select: () => query, eq: () => query, maybeSingle: async () => answer };
  return { from: () => query } as unknown as Client;
}

const visit = (id: string, day: string, loaded: string, source = "IDPH-DAL"): VisitDateRow => ({
  id,
  inspection_date: day,
  created_at: `${loaded}T13:55:58Z`,
  source_agency: source,
});

async function main() {
  // The two dates come from different rows, so a load date cannot pose as a visit.
  assert.deepEqual(
    recordDateLines(
      await stateRecordDates(noQueries, "IL", [
        visit("1", "2026-05-09", "2026-10-30"),
        visit("2", "2025-02-01", "2026-11-01"),
      ]),
      "IDPH",
    ),
    ["IDPH records: newest visit May 9, 2026, records last added November 1, 2026"],
  );

  // Minnesota stored a December 21 date on a row loaded December 20. That is not a visit we hold.
  const minnesota = await stateRecordDates(noQueries, "MN", [
    visit("1", "2026-12-21", "2026-12-20"),
    visit("2", "2026-12-11", "2026-12-20"),
  ]);
  assert.equal(minnesota.state?.newestVisit, "2026-12-11");

  // CMS surveys are kept apart from the state's visits.
  const pennsylvania = await stateRecordDates(noQueries, "PA", [
    visit("1", "2025-12-08", "2026-12-20", "PA-DHS-OLTL"),
    visit("2", "2026-03-19", "2026-05-25", "CMS"),
  ]);
  assert.equal(pennsylvania.state?.newestVisit, "2025-12-08");
  assert.equal(pennsylvania.cms?.newestVisit, "2026-03-19");

  // Washington posts a month. The page must not print a day the state did not give.
  const waRows = [visit("1", "2026-12-01", "2026-12-20", "WA DSHS ADSA")];
  const posted = await stateRecordDates(
    washingtonClient({ data: { washington: true, posted_month: "2026-12" }, error: null }),
    "WA",
    waRows,
  );
  const unread = await stateRecordDates(washingtonClient({ data: null, error: { message: "timeout" } }), "WA", waRows);
  for (const washington of [posted, unread]) {
    assert.deepEqual(recordDateLines(washington, "DSHS"), [
      "DSHS records: newest visit December 2026, records last added December 20, 2026",
    ]);
  }

  // No rows print no date.
  assert.deepEqual(await stateRecordDates(noQueries, "IL", []), { state: null, cms: null });
  assert.deepEqual(recordDateLines(null, "IDPH"), []);

  console.log("state record dates: ok");
}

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

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
