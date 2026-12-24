/**
 * Why this exists:
 * California serves a report by its position in the home's list, and the state
 * renumbers that list. A family who pressed "View official report" could open
 * another visit's report. California links must go to the home's own page, and
 * the words must not promise a single report. Other states keep their address.
 *
 * Run: npm run test:state-report-link
 */
import assert from "node:assert/strict";
import { cdssHomePage, stateReportLink } from "../src/lib/facility/stateReportLink.ts";

const position = "https://www.ccld.dss.ca.gov/transparencyapi/api/FacilityReports?facNum=019200513&inx=8";
assert.deepEqual(stateReportLink(position), {
  href: "https://www.ccld.dss.ca.gov/carefacilitysearch/FacDetail/019200513",
  opensReport: false,
});
// The license keeps its leading zero, or the state's page finds no home.
assert.equal(cdssHomePage(" 019200513 "), "https://www.ccld.dss.ca.gov/carefacilitysearch/FacDetail/019200513");

const oregon = "https://ltclicensing.oregon.gov/Inspections/Details/123";
assert.deepEqual(stateReportLink(oregon), { href: oregon, opensReport: true });

// The same path on another host is not the state's list.
const other = "https://example.test/transparencyapi/api/FacilityReports?facNum=1&inx=2";
assert.deepEqual(stateReportLink(other), { href: other, opensReport: true });

assert.equal(stateReportLink(null), null);
assert.equal(stateReportLink("  "), null);

console.log("state report link checks passed");
