/**
 * Why this exists:
 * Googlebot spent 78% of its requests on `?_rsc=` files (Search Console
 * Crawl stats, 2026-12). Those are the data files next/link prefetches. They
 * are never indexed, and every one is a request not spent on a facility page.
 *
 * A crawler named in its own robots.txt group ignores the `*` group, so the
 * block has to be in every group that allows crawling. A new AI agent added
 * without it would go back to fetching those files. Real pages, including
 * paginated ones, must stay open.
 *
 * Run: npm run test:robots
 */
import assert from "node:assert/strict";
import robots from "../src/app/robots.ts";

type Rule = { userAgent?: string | string[]; allow?: string | string[]; disallow?: string | string[] };

const list = (value: string | string[] | undefined): string[] =>
  value === undefined ? [] : Array.isArray(value) ? value : [value];

const raw = robots().rules;
const rules: Rule[] = Array.isArray(raw) ? raw : [raw];
const agents = (rule: Rule) => list(rule.userAgent);

/** Google's matching: longest pattern wins, Allow wins a tie, `*` is any run, a final `$` ends. */
function allowed(rule: Rule, path: string): boolean {
  const toRegex = (pattern: string) =>
    new RegExp("^" + pattern.replace(/[.+?^{}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*"));
  let best = { length: -1, allow: true };
  for (const [patterns, allow] of [
    [list(rule.allow), true],
    [list(rule.disallow), false],
  ] as const) {
    for (const pattern of patterns) {
      if (!toRegex(pattern).test(path)) continue;
      if (pattern.length > best.length || (pattern.length === best.length && allow)) {
        best = { length: pattern.length, allow };
      }
    }
  }
  return best.allow;
}

const open = rules.filter((rule) => list(rule.allow).length > 0);
assert.ok(open.some((rule) => agents(rule).includes("*")), "the * group allows crawling");
assert.ok(open.some((rule) => agents(rule).includes("OAI-SearchBot")), "AI agents keep their own groups");

for (const rule of open) {
  const who = agents(rule).join(", ");
  assert.ok(list(rule.disallow).includes("/*?_rsc="), `${who} blocks ?_rsc=`);
  assert.ok(list(rule.disallow).includes("/*&_rsc="), `${who} blocks &_rsc=`);

  assert.equal(allowed(rule, "/california/oakland/example-home?_rsc=1x2y3"), false, `${who}: RSC file blocked`);
  assert.equal(allowed(rule, "/california/facilities?page=2&_rsc=1x2y3"), false, `${who}: RSC file after a query blocked`);
  assert.equal(allowed(rule, "/california/oakland/example-home"), true, `${who}: profile open`);
  assert.equal(allowed(rule, "/california/oakland/example-home/inspections"), true, `${who}: reports page open`);
  assert.equal(allowed(rule, "/california/facilities?page=2"), true, `${who}: paginated browse page open`);
  assert.equal(allowed(rule, "/admin"), false, `${who}: admin still blocked`);
}

for (const rule of open.filter((rule) => !agents(rule).includes("*"))) {
  assert.equal(allowed(rule, "/api/facilities/example-home"), true, "AI agents can still read the facility JSON");
}

const closed = rules.find((rule) => agents(rule).includes("SemrushBot"));
assert.ok(closed, "low-value crawlers keep their group");
assert.equal(allowed(closed, "/california"), false, "low-value crawlers stay fully blocked");

console.log("test_robots: ok");
