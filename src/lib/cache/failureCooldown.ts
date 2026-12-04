/**
 * One cooldown for this server process, shared by snapshot and hub reads.
 *
 * A statement timeout means the database is saturated for every key on this
 * instance, not for one facility. A per-key window would still let the city
 * hub, the state hub, and the next facility each open a new query during the
 * same outage. One success — any snapshot or hub read that comes back
 * complete — clears the window for all of them.
 */
export const DB_FAILURE_COOLDOWN_MS = 45_000;

let openUntil = 0;

export function dbCooldownOpen(now: number): boolean {
  return now < openUntil;
}

/** Page components call this so `Date.now` stays outside the render function. */
export function cooldownOpenNow(): boolean {
  return dbCooldownOpen(Date.now());
}

export function tripDbCooldown(now: number): void {
  const until = now + DB_FAILURE_COOLDOWN_MS;
  if (until > openUntil) openUntil = until;
}

export function clearDbCooldown(): void {
  openUntil = 0;
}

/** Tests only. Production code clears the window with a successful read. */
export function resetDbCooldownForTests(): void {
  openUntil = 0;
}

/**
 * Skip `load` while the cooldown is open and return `fallback` instead.
 * A value `ok` accepts clears the window. Anything else, including a throw,
 * opens it.
 */
export async function readWithCooldown<T>(args: {
  now: number;
  load: () => Promise<T>;
  fallback: () => T;
  ok: (value: T) => boolean;
}): Promise<{ value: T; skipped: boolean }> {
  if (dbCooldownOpen(args.now)) {
    return { value: args.fallback(), skipped: true };
  }
  try {
    const value = await args.load();
    if (args.ok(value)) clearDbCooldown();
    else tripDbCooldown(args.now);
    return { value, skipped: false };
  } catch (err) {
    tripDbCooldown(args.now);
    throw err;
  }
}
