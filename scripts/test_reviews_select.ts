/**
 * Why this scan exists:
 * The sample-review queries selected reviews.body. That column is not on
 * the reviews table, so the query fails and the hub shows no review text.
 * The text column is overall_summary, mapped onto the same output field.
 *
 * Run: npx tsx scripts/test_reviews_select.ts
 */
import assert from "node:assert/strict";
import { readdirSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

/** Select lists on reviews that name the missing body column. */
export function reviewBodySelects(source: string): string[] {
  const hits: string[] = [];
  const fromRe = /\.from\(\s*["']reviews["']\s*\)/g;
  let match: RegExpExecArray | null;
  while ((match = fromRe.exec(source))) {
    const after = source.slice(match.index, match.index + 600);
    const select = after.match(/\.select\(\s*(["'`])([\s\S]*?)\1/);
    if (!select) continue;
    const list = select[2];
    if (/(?:^|[\s,])body(?:$|[\s,])/.test(list)) hits.push(list.replace(/\s+/g, " ").trim());
  }
  return hits;
}

assert.deepEqual(reviewBodySelects(`.from("reviews").select("id, body, rating")`), ["id, body, rating"]);
assert.deepEqual(
  reviewBodySelects(`.from("reviews").select("id, overall_summary, rating")`),
  [],
);
assert.deepEqual(reviewBodySelects(`.from("reviews").select("*")`), []);
assert.deepEqual(reviewBodySelects(`.from("facilities").select("id, body")`), []);

function walk(dir: string, out: string[]) {
  for (const name of readdirSync(dir)) {
    const full = path.join(dir, name);
    if (statSync(full).isDirectory()) {
      if (name === "node_modules") continue;
      walk(full, out);
      continue;
    }
    if (full.endsWith(".ts") || full.endsWith(".tsx")) out.push(full);
  }
}

const files: string[] = [];
walk(path.join(ROOT, "src"), files);
const failures: string[] = [];
for (const file of files) {
  const hits = reviewBodySelects(readFileSync(file, "utf8"));
  for (const hit of hits) failures.push(`${path.relative(ROOT, file)}: ${hit}`);
}
assert.deepEqual(failures, [], failures.join("\n"));
console.log("test_reviews_select: ok");
