import { createHmac, timingSafeEqual } from "node:crypto";

export const REVIEW_COOKIE = "wa_review_auth";

function token(password: string): string {
  const secret = process.env.WA_REVIEW_SECRET ?? password;
  return createHmac("sha256", secret).update(password).digest("hex");
}

export function reviewPasswordConfigured(): boolean {
  return Boolean(process.env.WA_REVIEW_PASSWORD);
}

export function reviewCookieValue(): string | null {
  const password = process.env.WA_REVIEW_PASSWORD;
  if (!password) return null;
  return token(password);
}

export function reviewCookieMatches(cookieValue: string | undefined): boolean {
  const expected = reviewCookieValue();
  if (!expected || !cookieValue) return false;
  const left = Buffer.from(cookieValue);
  const right = Buffer.from(expected);
  if (left.length !== right.length) return false;
  return timingSafeEqual(left, right);
}

export function passwordMatches(attempt: string): boolean {
  const password = process.env.WA_REVIEW_PASSWORD;
  if (!password) return false;
  const left = Buffer.from(attempt);
  const right = Buffer.from(password);
  if (left.length !== right.length) return false;
  return timingSafeEqual(left, right);
}
