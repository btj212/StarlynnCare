/**
 * Count records-offer signups per label arm (offers.ts offerLabelArm).
 *
 * Input on stdin: a JSON array of facility_id strings, one per signup, e.g.
 *   select json_agg(facility_id) from facility_watchers
 *   where source = 'offer_records' and created_at >= '2026-12-13T19:00:00Z';
 *
 * Run: npx tsx scripts/offer_label_split.ts < ids.json
 */
import { readFileSync } from "node:fs";
import { offerLabelArm } from "../src/lib/facility/offers.ts";

const ids: unknown = JSON.parse(readFileSync(0, "utf8"));
if (!Array.isArray(ids)) throw new Error("Expected a JSON array of facility ids");
const counts = { control: 0, email: 0 };
for (const raw of ids) {
  if (typeof raw === "string") counts[offerLabelArm(raw)] += 1;
}
console.log(JSON.stringify(counts));
