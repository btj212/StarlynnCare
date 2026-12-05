import { NextResponse } from "next/server";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import {
  normalizeZip,
  pickCityHub,
  zipLookupResult,
  zipPrefixToState,
  type ZipHubRow,
} from "@/lib/search/zipLookup";
import { HIDDEN_STATE_CODES } from "@/lib/states";

export const revalidate = 3600;

const HEADERS = {
  "Cache-Control": "public, s-maxage=3600, stale-while-revalidate=86400",
  "X-Robots-Tag": "noindex",
};

export async function GET(req: Request) {
  const zip = normalizeZip(new URL(req.url).searchParams.get("zip") ?? "");
  if (!zip) {
    return NextResponse.json(
      { error: "zip must be 5 digits" },
      { status: 400, headers: HEADERS },
    );
  }

  const supabase = tryPublicSupabaseClient();
  if (!supabase) {
    return NextResponse.json({ error: "data layer unavailable" }, { status: 503, headers: HEADERS });
  }

  const publishable = await supabase
    .from("facilities")
    .select("city_slug, state_code")
    .eq("publishable", true)
    .or(`zip.eq.${zip},zip.like.${zip}-%`)
    .limit(1000);

  if (publishable.error) {
    console.error("[zip-lookup] publishable query failed:", publishable.error.message);
    return NextResponse.json(
      { error: "Unable to look up that ZIP" },
      { status: 500, headers: HEADERS },
    );
  }

  const hub = pickCityHub((publishable.data ?? []) as ZipHubRow[]);
  if (hub) {
    return NextResponse.json(zipLookupResult({ hub, fallbackStateCode: hub.stateCode }), {
      headers: HEADERS,
    });
  }

  let anyHomeQuery = supabase
    .from("facilities")
    .select("state_code")
    .or(`zip.eq.${zip},zip.like.${zip}-%`);
  if (HIDDEN_STATE_CODES.length > 0) {
    anyHomeQuery = anyHomeQuery.not("state_code", "in", `(${HIDDEN_STATE_CODES.join(",")})`);
  }
  const anyHome = await anyHomeQuery.limit(1);

  const fallbackStateCode =
    !anyHome.error && anyHome.data?.[0]?.state_code
      ? String(anyHome.data[0].state_code)
      : zipPrefixToState(zip);

  return NextResponse.json(zipLookupResult({ hub: null, fallbackStateCode }), {
    headers: HEADERS,
  });
}
