import { timingSafeEqual } from "node:crypto";
import { revalidatePath, revalidateTag } from "next/cache";
import { NextRequest, NextResponse } from "next/server";
import { stateFromSlug } from "@/lib/states";

export const dynamic = "force-dynamic";

const MAX_PATHS = 400;
const MAX_IDS = 200;
const SLUG = /^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function authorized(request: NextRequest): boolean {
  const secret = process.env.REVALIDATE_SECRET;
  if (!secret) return false;
  const header = request.headers.get("authorization") ?? "";
  const token = header.startsWith("Bearer ") ? header.slice("Bearer ".length) : "";
  const left = Buffer.from(token);
  const right = Buffer.from(secret);
  if (left.length !== right.length || left.length === 0) return false;
  return timingSafeEqual(left, right);
}

function isSlug(value: string): boolean {
  return value.length > 0 && value.length <= 160 && SLUG.test(value);
}

/**
 * A facility profile, its inspections page, or the city hub for a home an
 * ingest touched. Nothing else.
 */
function acceptedPaths(value: unknown): string[] | null {
  if (!Array.isArray(value) || value.length === 0 || value.length > MAX_PATHS) return null;
  const paths: string[] = [];
  for (const item of value) {
    if (typeof item !== "string" || item.length > 400) return null;
    const parts = item.split("/");
    if (parts[0] !== "") return null;
    const cityHub = parts.length === 3;
    const profile = parts.length === 4;
    const inspections = parts.length === 5 && parts[4] === "inspections";
    if (!cityHub && !profile && !inspections) return null;
    if (!stateFromSlug(parts[1]) || !isSlug(parts[2])) return null;
    if (!cityHub && !isSlug(parts[3])) return null;
    paths.push(item);
  }
  return paths;
}

function acceptedIds(value: unknown): string[] | null {
  if (value == null) return [];
  if (!Array.isArray(value) || value.length > MAX_IDS) return null;
  const ids: string[] = [];
  for (const item of value) {
    if (typeof item !== "string" || !UUID.test(item)) return null;
    ids.push(item);
  }
  return ids;
}

export async function POST(request: NextRequest) {
  if (!process.env.REVALIDATE_SECRET) {
    return NextResponse.json({ error: "REVALIDATE_SECRET is not set" }, { status: 503 });
  }
  if (!authorized(request)) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "invalid json" }, { status: 400 });
  }
  if (body == null || typeof body !== "object") {
    return NextResponse.json({ error: "invalid json" }, { status: 400 });
  }
  const record = body as { paths?: unknown; facilityIds?: unknown };
  const paths = acceptedPaths(record.paths);
  const facilityIds = acceptedIds(record.facilityIds);
  if (!paths || !facilityIds) {
    return NextResponse.json({ error: "invalid paths or facility ids" }, { status: 400 });
  }

  for (const path of paths) revalidatePath(path);
  for (const id of facilityIds) {
    revalidateTag(`facility-snapshot:${id}`, { expire: 0 });
  }
  return NextResponse.json({ revalidated: paths.length, tags: facilityIds.length });
}
