import {
  clerkClient,
  clerkMiddleware,
  createRouteMatcher,
  type ClerkMiddlewareAuth,
} from "@clerk/nextjs/server";
import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { unlockCookieMatches } from "@/lib/security/unlockCookie";

const isAdminRoute = createRouteMatcher(["/admin(.*)"]);
const isAdminApiRoute = createRouteMatcher(["/api/admin(.*)"]);

function adminEmailsFromEnv(): string[] {
  const raw = process.env.ADMIN_EMAILS ?? "";
  return raw
    .split(",")
    .map((e) => e.trim().toLowerCase())
    .filter(Boolean);
}

/** `currentUser()` is not supported in middleware (Edge); use BAPI after `auth.protect()`. */
async function redirectIfNotAllowlisted(
  auth: ClerkMiddlewareAuth,
  req: NextRequest,
): Promise<NextResponse | null> {
  const allow = adminEmailsFromEnv();
  const deny = () => {
    const url = req.nextUrl.clone();
    url.pathname = "/sign-in";
    url.searchParams.set("error", "not_admin");
    return NextResponse.redirect(url);
  };
  if (allow.length === 0) {
    return deny();
  }
  const { userId } = await auth();
  if (!userId) {
    return deny();
  }
  try {
    const client = await clerkClient();
    const user = await client.users.getUser(userId);
    const emails = user.emailAddresses.map((e) =>
      e.emailAddress.toLowerCase(),
    );
    if (!emails.some((e) => allow.includes(e))) {
      return deny();
    }
  } catch {
    return deny();
  }
  return null;
}

const UNLOCK_COOKIE = "sl_auth";

// Paths that always bypass the password gate
function isPublicPath(pathname: string): boolean {
  return (
    pathname.startsWith("/unlock") ||
    pathname.startsWith("/api/unlock") ||
    pathname.startsWith("/_next") ||
    pathname === "/favicon.ico" ||
    /\.(?:svg|png|jpg|jpeg|gif|webp|ico|txt|xml)$/.test(pathname)
  );
}

async function previewPasswordGate(req: NextRequest): Promise<NextResponse | null> {
  const { pathname } = req.nextUrl;
  // Compares an HMAC of the password (constant-time) instead of the literal
  // value to prevent leaked cookies from exposing the preview password
  // (audit H8).
  const sitePassword = process.env.SITE_UNLOCK_PASSWORD;
  if (!sitePassword || isPublicPath(pathname)) return null;
  const cookie = req.cookies.get(UNLOCK_COOKIE)?.value;
  if (await unlockCookieMatches(cookie, sitePassword)) return null;
  const url = req.nextUrl.clone();
  url.pathname = "/unlock";
  url.searchParams.set("from", pathname);
  return NextResponse.redirect(url);
}

async function protectAdmin(
  auth: ClerkMiddlewareAuth,
  req: NextRequest,
): Promise<NextResponse | null> {
  const locked = await previewPasswordGate(req);
  if (locked) return locked;
  if (isAdminRoute(req) || isAdminApiRoute(req)) {
    await auth.protect();
    return redirectIfNotAllowlisted(auth, req);
  }
  return null;
}

export default process.env.CLERK_SECRET_KEY
  ? clerkMiddleware(
      async (auth: ClerkMiddlewareAuth, req) => {
        const denied = await protectAdmin(auth, req);
        if (denied) return denied;
      },
      {
        signInUrl: "/sign-in",
        signUpUrl: "/sign-in",
      },
    )
  : async function proxy(req: NextRequest) {
      return (await previewPasswordGate(req)) ?? NextResponse.next();
    };

// Public facility, city, and state pages are absent on purpose. A match
// starts a function even when the CDN already has the page. Admin auth and
// the preview password gate still run for the paths listed here. The
// password is unset on the project, so it does not lock the public site.
export const config = {
  matcher: ["/admin/:path*", "/api/admin/:path*", "/sign-in/:path*"],
};
