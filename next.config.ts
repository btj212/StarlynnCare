import type { NextConfig } from "next";
import path from "path";
import { CA_SUCCESSOR_REDIRECTS } from "./src/lib/redirects/caSuccessorRedirects";
import { saintCityAliasRedirects } from "./src/lib/redirects/saintCityAliases";
import { isHiddenState } from "./src/lib/states";

const nextConfig: NextConfig = {
  turbopack: {
    root: path.resolve(__dirname),
  },
  // Immutable Cache-Control on static chunks — prevents cross-deploy chunk 404s
  // when Ahrefs (or a user's browser) holds a reference to a chunk hash from a
  // previous deploy. Next.js content-hashes every file in /_next/static/ so
  // immutable caching is safe: different content = different URL.
  //
  // Site-wide security headers — audit finding H2. CSP is in Report-Only for now
  // so we can confirm Clerk + Supabase + Ahrefs + Clarity all stay on the
  // allowed origins; flip to Content-Security-Policy (no -Report-Only) once
  // reports come back clean for a few days.
  async headers() {
    const isPreview = process.env.VERCEL_ENV !== "production";
    const securityHeaders = [
      {
        key: "Strict-Transport-Security",
        value: "max-age=63072000; includeSubDomains; preload",
      },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      {
        key: "Permissions-Policy",
        value: "camera=(), microphone=(), geolocation=(), browsing-topics=()",
      },
      {
        key: "Content-Security-Policy-Report-Only",
        value: [
          "default-src 'self'",
          // 'unsafe-inline' is required by Clerk's bootstrap script and the
          // Clarity tag in app/layout.tsx. Tighten with a nonce later.
          "script-src 'self' 'unsafe-inline' https://*.clerk.accounts.dev https://*.clerk.com https://analytics.ahrefs.com https://www.clarity.ms https://*.clarity.ms",
          "connect-src 'self' https://*.supabase.co https://*.clerk.accounts.dev https://*.clerk.com https://analytics.ahrefs.com https://*.clarity.ms https://api.mapbox.com https://*.tiles.mapbox.com https://events.mapbox.com",
          "img-src 'self' data: blob: https:",
          "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://api.mapbox.com",
          "font-src 'self' https://fonts.gstatic.com data:",
          "worker-src 'self' blob:",
          "frame-ancestors 'none'",
          "base-uri 'self'",
          "form-action 'self'",
        ].join("; "),
      },
    ];
    return [
      {
        source: "/_next/static/:path*",
        headers: [
          {
            key: "Cache-Control",
            value: "public, max-age=31536000, immutable",
          },
        ],
      },
      {
        source: "/:path*",
        headers: [
          ...securityHeaders,
          // Prevent Vercel preview deployments from being indexed. VERCEL_ENV is
          // "production" only on the production deployment; preview builds get "preview".
          ...(isPreview ? [{ key: "X-Robots-Tag", value: "noindex" }] : []),
        ],
      },
    ];
  },
  // Per-state facility sitemaps are served by one dynamic route.
  async rewrites() {
    return [
      {
        source: "/sitemap-facilities-:state.xml",
        destination: "/sitemap-facilities/:state",
      },
    ];
  },
  // Clerk + app use /sign-in; common mistype /signin would 404 without this.
  async redirects() {
    return [
      { source: "/signin", destination: "/sign-in", permanent: true },
      { source: "/signup", destination: "/sign-in", permanent: true },
      // saint-* city hubs → canonical st-* (explicit pairs only). Listed
      // before /mn/:path* so /mn/saint-paul lands on /minnesota/st-paul
      // in one hop. /facilities skips the unfiltered browse URL.
      ...saintCityAliasRedirects(),
      {
        source: "/library/memory-care-cost-california",
        destination: "/california/cost-guide",
        permanent: true,
      },
      {
        source: "/california/cirtus-heights",
        destination: "/california/citrus-heights",
        permanent: true,
      },
      {
        source: "/california/cirtus-heights/:path*",
        destination: "/california/citrus-heights/:path*",
        permanent: true,
      },
      // This Utah comparison page was crawled before it existed. The licensing page is live.
      {
        source: "/utah/memory-care-vs-nursing-home",
        destination: "/utah",
        permanent: true,
      },
      // Two-letter state abbreviations → full slugs (analytics saw /mo/belton 404s).
      // Keep in sync with STATES in src/lib/states.ts.
      { source: "/ca", destination: "/california", permanent: true },
      { source: "/ca/:path*", destination: "/california/:path*", permanent: true },
      // /tx redirects run before proxy. While Texas is hidden they would
      // turn a 404 into a redirect, so they stay off until TX leaves HIDDEN_STATE_CODES.
      ...(isHiddenState("tx")
        ? []
        : [
            { source: "/tx", destination: "/texas", permanent: true as const },
            { source: "/tx/:path*", destination: "/texas/:path*", permanent: true as const },
          ]),
      { source: "/or", destination: "/oregon", permanent: true },
      { source: "/or/:path*", destination: "/oregon/:path*", permanent: true },
      { source: "/mn", destination: "/minnesota", permanent: true },
      { source: "/mn/:path*", destination: "/minnesota/:path*", permanent: true },
      { source: "/wa", destination: "/washington", permanent: true },
      { source: "/wa/:path*", destination: "/washington/:path*", permanent: true },
      { source: "/ut", destination: "/utah", permanent: true },
      { source: "/ut/:path*", destination: "/utah/:path*", permanent: true },
      { source: "/il", destination: "/illinois", permanent: true },
      { source: "/il/:path*", destination: "/illinois/:path*", permanent: true },
      { source: "/pa", destination: "/pennsylvania", permanent: true },
      { source: "/pa/:path*", destination: "/pennsylvania/:path*", permanent: true },
      { source: "/az", destination: "/arizona", permanent: true },
      { source: "/az/:path*", destination: "/arizona/:path*", permanent: true },
      { source: "/mo", destination: "/missouri", permanent: true },
      { source: "/mo/:path*", destination: "/missouri/:path*", permanent: true },
      { source: "/co", destination: "/colorado", permanent: true },
      { source: "/co/:path*", destination: "/colorado/:path*", permanent: true },
      // CA change-of-ownership: closed license page → new license page (same address).
      ...CA_SUCCESSOR_REDIRECTS.map(({ source, destination }) => ({
        source,
        destination,
        permanent: true,
      })),
    ];
  },
};

export default nextConfig;
