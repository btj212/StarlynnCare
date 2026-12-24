import { LONG_BEACH } from "./long-beach";
import type { LocalReport } from "./types";

/** One entry per published area. The route and the sitemap both read this list. */
export const LOCAL_REPORTS: LocalReport[] = [LONG_BEACH];

export const getLocalReport = (slug: string) => LOCAL_REPORTS.find((r) => r.slug === slug);
