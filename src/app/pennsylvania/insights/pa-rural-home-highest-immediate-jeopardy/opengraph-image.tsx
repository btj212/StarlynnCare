import { ImageResponse } from "next/og";
import { PaInsightsOgTemplate } from "@/lib/og/paInsightsTemplate";

export const alt =
  "Penn Highlands Jefferson Manor, Brookville: 21 immediate-jeopardy findings — StarlynnCare";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    <PaInsightsOgTemplate
      heroStat="21 IJ findings"
      headline="Penn Highlands Jefferson Manor, Brookville: 21 immediate-jeopardy findings"
      eyebrow="Immediate jeopardy · PA DHS OLTL"
    />,
    { ...size },
  );
}
