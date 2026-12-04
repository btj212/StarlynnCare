/**
 * One cooldown per read family on this server process.
 *
 * `profile` covers the facility snapshot, the inspection bundle, and the
 * other profile reads (compliance flag, reviews, the Washington posted
 * report, Arizona address history, slug redirects). `hub` covers city hubs,
 * state hubs, the national homepage, and the facility browse lists.
 *
 * A failure in one family does not skip the other. A success clears only
 * its own family. The key is the family, not the facility: one timed-out
 * profile still pauses the next profile, and one timed-out hub still
 * pauses the next hub.
 */
export const DB_FAILURE_COOLDOWN_MS = 45_000;

export type CooldownFamily = "profile" | "hub";

const openUntil: Record<CooldownFamily, number> = { profile: 0, hub: 0 };

export function dbCooldownOpen(now: number, family: CooldownFamily = "hub"): boolean {
  return now < openUntil[family];
}

/** Page components call this so `Date.now` stays outside the render function. */
export function cooldownOpenNow(family: CooldownFamily = "hub"): boolean {
  return dbCooldownOpen(Date.now(), family);
}

export function tripDbCooldown(now: number, family: CooldownFamily = "hub"): void {
  const until = now + DB_FAILURE_COOLDOWN_MS;
  if (until > openUntil[family]) openUntil[family] = until;
}

export function clearDbCooldown(family: CooldownFamily = "hub"): void {
  openUntil[family] = 0;
}

/** Tests only. Production code clears a family with a successful read. */
export function resetDbCooldownForTests(): void {
  openUntil.profile = 0;
  openUntil.hub = 0;
}

/**
 * Skip `load` while the cooldown is open and return `fallback` instead.
 * A value `ok` accepts clears the window. Anything else, including a throw,
 * opens it.
 */
export async function readWithCooldown<T>(args: {
  now: number;
  /** Profile snapshot reads pass `profile`. Hub reads use the default. */
  family?: CooldownFamily;
  load: () => Promise<T>;
  fallback: () => T;
  ok: (value: T) => boolean;
}): Promise<{ value: T; skipped: boolean }> {
  const family = args.family ?? "hub";
  if (dbCooldownOpen(args.now, family)) {
    return { value: args.fallback(), skipped: true };
  }
  try {
    const value = await args.load();
    if (args.ok(value)) clearDbCooldown(family);
    else tripDbCooldown(args.now, family);
    return { value, skipped: false };
  } catch (err) {
    tripDbCooldown(args.now, family);
    throw err;
  }
}
