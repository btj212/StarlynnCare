import type { MetadataRoute } from "next";

/**
 * React Server Component data files that next/link prefetches. They were 78%
 * of Googlebot's requests (Search Console Crawl stats, 2026-12) and are never
 * indexed. The page HTML already carries its own payload, so rendering does
 * not need them. Next.js adds `_rsc` after any existing query string, hence
 * both forms.
 */
const RSC_PAYLOAD_RULES = ["/*?_rsc=", "/*&_rsc="];

const DISALLOWED = [
  "/admin",
  "/admin/",
  "/internal",
  "/internal/",
  "/api/",
  "/unlock",
  "/sign-in",
  "/preferences",
  "/unsubscribe",
  ...RSC_PAYLOAD_RULES,
];

/**
 * These agents may read the facility JSON. `/api/facilities/` is the longer
 * match, so it wins over `Disallow: /api/`. Every other crawler still skips
 * `/api/`, and the responses stay noindex.
 */
const AI_AGENTS = [
  "GPTBot",
  "OAI-SearchBot",
  "ChatGPT-User",
  "ClaudeBot",
  "Claude-SearchBot",
  "Claude-User",
  "PerplexityBot",
  "Perplexity-User",
  "Google-Extended",
  "Applebot-Extended",
  "CCBot",
];

const LOW_VALUE_CRAWLERS = [
  "SemrushBot",
  "MJ12bot",
  "DotBot",
  "DataForSeoBot",
  "BLEXBot",
  "PetalBot",
  "YandexBot",
];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      ...AI_AGENTS.map((userAgent) => ({
        userAgent,
        allow: ["/", "/api/facilities/"],
        disallow: DISALLOWED,
      })),
      {
        userAgent: "*",
        allow: "/",
        disallow: DISALLOWED,
      },
      {
        userAgent: LOW_VALUE_CRAWLERS,
        disallow: "/",
      },
    ],
    sitemap: "https://www.starlynncare.com/sitemap.xml",
  };
}
