import { cookies } from "next/headers";
import { NextResponse } from "next/server";
import { reviewRecord } from "@/lib/wa-review/loadQueue";
import { REVIEW_COOKIE, reviewCookieMatches } from "@/lib/wa-review/password";
import { fortressPdfAllowed, pdfBytes } from "@/lib/wa-review/pdfProxy";

export const dynamic = "force-dynamic";

export async function GET(request: Request): Promise<Response> {
  const jar = await cookies();
  if (!reviewCookieMatches(jar.get(REVIEW_COOKIE)?.value)) {
    return new NextResponse("This review is locked.", { status: 401 });
  }

  const license = new URL(request.url).searchParams.get("license") ?? "";
  const record = reviewRecord(license);
  if (!record) {
    return new NextResponse("That license is not in this queue.", { status: 404 });
  }
  if (record.queue.source_missing) {
    return new NextResponse("Source file missing at DSHS", { status: 404 });
  }
  if (!fortressPdfAllowed(record.queue.url)) {
    return new NextResponse("That address is outside the DSHS forms prefix.", { status: 400 });
  }

  const upstream = await fetch(record.queue.url, { redirect: "manual" });
  if (upstream.status >= 300 && upstream.status < 400) {
    return new NextResponse("Source file missing at DSHS", { status: 404 });
  }
  const body = new Uint8Array(await upstream.arrayBuffer());
  if (!upstream.ok || !pdfBytes(body)) {
    return new NextResponse("Source file missing at DSHS", { status: 404 });
  }

  return new NextResponse(body, {
    status: 200,
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition": `inline; filename="${license}.pdf"`,
      "Cache-Control": "private, no-store",
      "X-Content-Type-Options": "nosniff",
    },
  });
}
