import type { MetadataRoute } from "next";

const DISALLOWED = ["/admin", "/admin/", "/internal", "/internal/", "/api/", "/unlock", "/sign-in", "/preferences", "/unsubscribe"];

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
