import { ImageResponse } from "next/og";
import { PaInsightsOgTemplate } from "@/lib/og/paInsightsTemplate";

const TITLE =
  "Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records";

export const alt = `${TITLE} — StarlynnCare`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    <PaInsightsOgTemplate
      heroStat="PA DHS"
      headline={TITLE}
      eyebrow="Personal care home · Brookville"
    />,
    { ...size },
  );
}
