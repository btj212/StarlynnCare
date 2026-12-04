import { clearDbCooldown, tripDbCooldown } from "@/lib/cache/failureCooldown";
import { LruMap } from "@/lib/cache/lruMap";

/**
 * Keep the last complete hub payload.
 *
 * A good read is stored and clears the shared cooldown. A bad read does not
 * replace that payload: the caller gets the stored one, or the bad value
 * when nothing has succeeded yet. The caller then opts that render out of
 * ISR with `connection()`.
 */
export function settleLastGood<T>(args: {
  key: string;
  value: T;
  good: boolean;
  store: LruMap<string, T>;
  now: number;
}): { value: T; servedStale: boolean; degraded: boolean } {
  if (args.good) {
    args.store.set(args.key, args.value);
    clearDbCooldown();
    return { value: args.value, servedStale: false, degraded: false };
  }
  tripDbCooldown(args.now);
  const cached = args.store.get(args.key);
  if (cached !== undefined) {
    return { value: cached, servedStale: true, degraded: false };
  }
  return { value: args.value, servedStale: false, degraded: true };
}

/** Page components call this so `Date.now` stays outside the render function. */
export function settleLastGoodNow<T>(
  args: Omit<Parameters<typeof settleLastGood<T>>[0], "now">,
): { value: T; servedStale: boolean; degraded: boolean } {
  return settleLastGood({ ...args, now: Date.now() });
}
