import { ImageResponse } from "next/og";
import { PaInsightsOgTemplate } from "@/lib/og/paInsightsTemplate";

const TITLE = "Chester and Montgomery county inspection records";

export const alt = `${TITLE} — StarlynnCare`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    <PaInsightsOgTemplate
      heroStat="PA DHS"
      headline={TITLE}
      eyebrow="County records · PA DHS OLTL"
    />,
    { ...size },
  );
}
