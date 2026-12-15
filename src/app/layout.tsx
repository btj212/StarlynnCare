import type { Metadata } from "next";
import Script from "next/script";
import { Instrument_Serif } from "next/font/google";
import localFont from "next/font/local";
import { ShortlistProvider } from "@/lib/shortlist/context";
import { ShortlistBar } from "@/components/shortlist/ShortlistBar";
import "./globals.css";

const instrumentSerif = Instrument_Serif({
  subsets: ["latin"],
  weight: ["400"],
  style: ["normal", "italic"],
  variable: "--font-display",
  display: "optional",
});

// Self-hosted: Vercel production builds failed on next/font/google's Inter
// Tight download (Dec 13, 2026). Same latin variable file Google serves; OFL in
// ./fonts/InterTight-OFL.txt.
const interTight = localFont({
  src: "./fonts/inter-tight-latin-wght.woff2",
  weight: "400 700",
  variable: "--font-sans",
  display: "swap",
});

// Self-hosted for the same reason (preview build of #326 failed on
// next/font/google's JetBrains Mono, Dec 13, 2026). Same latin variable file
// Google serves; OFL in ./fonts/JetBrainsMono-OFL.txt.
const jetbrainsMono = localFont({
  src: "./fonts/jetbrains-mono-latin-wght.woff2",
  weight: "400 500",
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://www.starlynncare.com"),
  title: "State inspection records for licensed elder-care homes | StarlynnCare",
  description:
    "State inspection records, citations and license data for licensed elder-care homes. Memory care is labeled where the state file supports it.",
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
      { url: "/favicon-32.png", type: "image/png", sizes: "32x32" },
      { url: "/favicon-16.png", type: "image/png", sizes: "16x16" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    apple: "/apple-touch-icon.png",
  },
  manifest: "/site.webmanifest",
  openGraph: {
    title: "StarlynnCare: state inspection records for licensed elder-care homes",
    description:
      "Real state inspection records for assisted living, residential care and memory care homes. Built for families.",
    url: "https://www.starlynncare.com",
    siteName: "StarlynnCare",
    type: "website",
    images: [
      {
        url: "/og-default.png",
        width: 1200,
        height: 630,
        alt: "StarlynnCare — asterisk mark with wordmark on paper background",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "StarlynnCare: state inspection records for licensed elder-care homes",
    description:
      "Real state inspection records for assisted living, residential care and memory care homes. Built for families.",
    images: ["/og-default.png"],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${instrumentSerif.variable} ${interTight.variable} ${jetbrainsMono.variable}`}>
      <body>
        {/* GovernanceBar rendered per-page inside page layouts, not globally, to avoid auth pages */}
        <ShortlistProvider>
          {children}
          <ShortlistBar />
        </ShortlistProvider>
        {/* Production host only, and never on /admin: local, preview and admin traffic was inflating pageviews. */}
        <Script id="ahrefs-analytics" strategy="afterInteractive">
          {`
            (function() {
              if (window.location.hostname !== 'www.starlynncare.com') return;
              if (window.location.pathname.indexOf('/admin') === 0) return;
              if (window.location.pathname.indexOf('/internal') === 0) return;
              var s = document.createElement('script');
              s.async = true;
              s.src = 'https://analytics.ahrefs.com/analytics.js';
              s.setAttribute('data-key', 'IjDNyQvSmnNGFMK02hdywA');
              document.head.appendChild(s);
            })();
          `}
        </Script>
        <Script id="microsoft-clarity" strategy="afterInteractive">
          {`
            (function() {
              if (window.location.hostname !== 'www.starlynncare.com') return;
              if (window.location.pathname.indexOf('/admin') === 0) return;
              if (window.location.pathname.indexOf('/internal') === 0) return;
              // Skip obvious bots/crawlers to keep Clarity bounce/dwell metrics clean.
              // Dashboard filters (Clarity > Filters > IP / User Agent) handle the rest:
              //   - Add UA filters for: Googlebot, bingbot, AhrefsBot, SemrushBot, DataForSeo
              //   - Add UA filter for: Windows NT.*Edge (inflated 85% bounce, 98s avg in audit)
              //   - Add UA filter for: Linux.*Chrome (100% bounce / 0s — crawler signature)
              var ua = navigator.userAgent;
              var botPattern = /bot|crawl|spider|slurp|ahrefsbot|semrush|bytespider|dataforseo/i;
              if (botPattern.test(ua)) return;
              (function(c,l,a,r,i,t,y){
                c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};
                t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
                y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
              })(window, document, "clarity", "script", "wroc9wbsaf");
            })();
          `}
        </Script>
      </body>
    </html>
  );
}
