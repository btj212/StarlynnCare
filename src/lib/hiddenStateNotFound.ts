import { NextResponse, type NextRequest } from "next/server";
import { isHiddenPublicPath } from "@/lib/states";

/**
 * Rewrite target. The page calls notFound(), which is what makes the
 * final HTTP status 404 and renders the branded not-found page.
 * A rewrite status on its own is not passed through to the client.
 */
export const HIDDEN_STATE_NOT_FOUND_PATH = "/hidden-state";

export function hiddenStateNotFound(req: NextRequest): NextResponse | null {
  if (!isHiddenPublicPath(req.nextUrl.pathname)) return null;
  const url = req.nextUrl.clone();
  url.pathname = HIDDEN_STATE_NOT_FOUND_PATH;
  url.search = "";
  return NextResponse.rewrite(url);
}
