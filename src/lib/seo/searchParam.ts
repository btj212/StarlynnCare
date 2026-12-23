/**
 * Next.js searchParams values are a string when a key appears once and a
 * string array when the same key is repeated (`?q=a&q=b`). Callers must
 * normalize before trimming, or the route throws.
 */
export type SearchParamValue = string | string[] | undefined;

/** First non-empty string in a search param, trimmed. Empty when none. */
export function firstSearchParam(value: SearchParamValue): string {
  if (Array.isArray(value)) {
    for (const item of value) {
      if (typeof item === "string") {
        const trimmed = item.trim();
        if (trimmed.length > 0) return trimmed;
      }
    }
    return "";
  }
  return (value ?? "").trim();
}
