import { cache } from "react";

/**
 * Per-request memo for a loader whose arguments are strings.
 *
 * React's `cache()` compares arguments with `Object.is`. Two object
 * arguments that look the same are still two calls. String arguments hit.
 * `loadCityHubSource` and the facility profile use this so `generateMetadata`
 * and the page share one read.
 */
export function memoizeRequest<T>(
  load: (a: string, b: string) => Promise<T>,
): (a: string, b: string) => Promise<T> {
  return cache(load);
}
