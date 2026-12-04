import { ImageResponse } from "next/og";
import { PaInsightsOgTemplate } from "@/lib/og/paInsightsTemplate";

export const alt =
  "Chester and Montgomery county inspection records — StarlynnCare";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    <PaInsightsOgTemplate
      heroStat="PA DHS OLTL"
      headline="Chester and Montgomery county inspection records"
      eyebrow="County comparison · PA DHS OLTL"
    />,
    { ...size },
  );
}
