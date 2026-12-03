/**
 * Unpublished homes render only on a Vercel preview, and only on the /draft routes.
 * Production and an unset environment keep today's publishable pages.
 */
export function draftPreviewEnabled(env?: { VERCEL_ENV?: string | undefined }): boolean {
  const value = env ? env.VERCEL_ENV : process.env.VERCEL_ENV;
  return value === "preview";
}
