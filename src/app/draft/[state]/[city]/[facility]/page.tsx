import type { Metadata } from "next";
import { notFound } from "next/navigation";
import {
  FacilityProfilePage,
  generateFacilityMetadata,
} from "@/app/[state]/[city]/[facility]/page";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";

export const dynamic = "force-dynamic";

type PageProps = {
  params: Promise<{ state: string; city: string; facility: string }>;
};

export async function generateMetadata(props: PageProps): Promise<Metadata> {
  if (!draftPreviewEnabled()) {
    return { title: "Not found", robots: { index: false, follow: false } };
  }
  const meta = await generateFacilityMetadata(props, { draft: true });
  return { ...meta, robots: { index: false, follow: false } };
}

export default async function DraftFacilityPage(props: PageProps) {
  if (!draftPreviewEnabled()) notFound();
  return FacilityProfilePage(props, { draft: true });
}
