/**
 * Why this test exists:
 * Frequency used to divide every 36-month citation by routine visits only,
 * so complaint citations sat in the numerator while those visits were left
 * out of the denominator. The old <= 24 peer band also mixed <= 6-bed homes
 * with 7-24 bed homes, and it put homes with no reported bed count in that
 * same group. Illinois published homes have beds IS NULL and must stay in
 * their own band, never labeled as <= 6.
 *
 * There is no Postgres harness here, and this test does not connect to a
 * database. It checks sizeBand boundaries and the text of draft migration
 * 0106. That SQL file was not applied.
 *
 * Run: npx tsx scripts/test_facility_snapshot_frequency_and_6bed_peers.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { sizeBand } from "../src/lib/facility/peerCohort.ts";

const sqlPath = "supabase/migrations/0106_facility_snapshot_frequency_and_6bed_peers.sql";
const sql = readFileSync(sqlPath, "utf8");
const priorPath = "supabase/migrations/0091_facility_snapshot_null_facility_type.sql";
const priorSql = readFileSync(priorPath, "utf8");

assert.equal(sql.includes("DRAFT — Blake applies this"), true);
assert.equal(sql.includes("facility_snapshot_store must be refreshed"), true);
assert.equal(sql.includes("CREATE OR REPLACE FUNCTION public.facility_snapshot"), true);

assert.equal(sizeBand(null), "unknown");
assert.equal(sizeBand(undefined), "unknown");
assert.notEqual(sizeBand(null), "xs");
assert.equal(sizeBand(1), "xs");
assert.equal(sizeBand(6), "xs");
assert.equal(sizeBand(7), "small");
assert.equal(sizeBand(24), "small");
assert.equal(sizeBand(25), "medium");
assert.equal(sizeBand(60), "medium");
assert.equal(sizeBand(61), "large");
assert.equal(sizeBand(100), "large");
assert.equal(sizeBand(101), "xl");

function functionBody(source: string): string {
  const start = source.indexOf("AS $function$");
  const end = source.indexOf("$function$;");
  assert.ok(start >= 0 && end > start, "function body markers missing");
  return source.slice(start, end);
}

const body = functionBody(sql);
const priorBody = functionBody(priorSql);

function inspCountBlocks(source: string): string[] {
  const blocks: string[] = [];
  const marker = "insp_counts as (";
  let from = 0;
  while (true) {
    const start = source.indexOf(marker, from);
    if (start < 0) break;
    const end = source.indexOf("group  by facility_id", start);
    assert.ok(end > start, "insp_counts block missing group by");
    blocks.push(source.slice(start, end));
    from = end + 1;
  }
  return blocks;
}

const freqBlocks = inspCountBlocks(body);
assert.equal(freqBlocks.length, 2);
for (const block of freqBlocks) {
  assert.equal(block.includes("not is_complaint"), false);
  assert.equal(block.includes("inspection_date >= v_since36"), true);
}

const priorFreqBlocks = inspCountBlocks(priorBody);
assert.equal(priorFreqBlocks.length, 2);
assert.equal(priorFreqBlocks.every((block) => block.includes("not is_complaint")), true);

const vBucket = `v_bucket := case
    when v_fac.beds is null then 'unknown'
    when v_fac.beds <= 6 then 'xs'
    when v_fac.beds <= 24 then 'small'
    when v_fac.beds <= 60  then 'medium'
    when v_fac.beds <= 100 then 'large'
    else 'xl'
  end;`;
assert.equal(body.includes(vBucket), true);
assert.equal(body.includes("v_fac.beds is null or v_fac.beds <= 24"), false);
assert.equal(body.includes("v_fac.beds is null or v_fac.beds <= 6"), false);

const peerCase = `(case when beds is null then 'unknown'
               when beds <= 6 then 'xs'
               when beds <= 24 then 'small'
               when beds <= 60  then 'medium'
               when beds <= 100 then 'large'
               else 'xl' end) = v_bucket`;
assert.equal(body.split(peerCase).length - 1, 3);
assert.equal(body.includes("beds is null or beds <= 24"), false);
assert.equal(body.includes("beds is null or beds <= 6"), false);

assert.equal(body.includes("v_since36   date := (current_date - interval '36 months')::date;"), true);
assert.equal(priorBody.includes("v_since36   date := (current_date - interval '36 months')::date;"), true);
assert.equal(body.includes("status = 'corrected'"), false);
assert.equal(body.includes("status <> 'corrected'"), false);
assert.equal((body.match(/i\.inspection_date >= v_since36/g) ?? []).length, (priorBody.match(/i\.inspection_date >= v_since36/g) ?? []).length);

const methodology = readFileSync("src/app/methodology/page.tsx", "utf8");
assert.equal(
  methodology.includes(
    "Peer comparison uses licensed bed count in these bands: ≤ 6, 7–24,\n              25–60, 61–100, and 101+ beds, with facilities without a reported\n              licensed bed count grouped separately.",
  ),
  true,
);
assert.equal(
  methodology.includes(
    "Frequency divides total citations in the 36-month window by all visits and inspections in that window, including complaint investigations.",
  ),
  true,
);
assert.equal(methodology.includes("facilities.capacity_tier"), false);
assert.equal(methodology.includes("updated_at"), false);
assert.equal(
  methodology.includes(
    "Those three labels are the size filters on city and county lists: ≤ 6 beds, 7–49 beds, and 50+ beds. They are not the peer-comparison groups.",
  ),
  true,
);

const comments = [...sql.matchAll(/comment on function public\.facility_snapshot\(uuid\) is\s+'([^']*(?:''[^']*)*)';/gi)];
assert.equal(comments.length, 1);
assert.equal((comments[0]?.[1] ?? "").includes("DRAFT"), false);
assert.match(comments[0]?.[1] ?? "", /including complaint visits/);
assert.match(comments[0]?.[1] ?? "", /xs/);
assert.match(comments[0]?.[1] ?? "", /unknown when beds is null/);

console.log("test_facility_snapshot_frequency_and_6bed_peers: ok");
