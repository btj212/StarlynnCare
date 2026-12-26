/**
 * The contract and record review. Null keeps it free. A number shows that
 * price in US dollars everywhere the review is offered; nothing here charges a
 * card. Blake emails an invoice after the agreement arrives and starts when it
 * is paid. Turning it on is a decision, so it is a line in code and not an
 * environment variable. Before turning it on, add the invoice step to the
 * acknowledgment email in Loops, which promises a review in 2 business days.
 */
export const CONTRACT_REVIEW_PRICE_USD: number | null = null;

export const CONTRACT_REVIEW_PATH = "/tools/contract-review";

export function contractReviewTerms(price: number | null = CONTRACT_REVIEW_PRICE_USD): string {
  return price === null
    ? "Free for now. Not legal advice."
    : `$${price} for one agreement. We email an invoice first and start when it is paid. Not legal advice.`;
}

/** Session storage key for the home a review was requested from: `{ id, name }`. */
export const REVIEW_HOME_KEY = "contract-review-home";

export function contractReviewHref(facilityId: string): string {
  return `${CONTRACT_REVIEW_PATH}?ref=inspection_brief&home=${encodeURIComponent(facilityId)}`;
}
