/**
 * Clarity custom events for the facility offer CTA test.
 *
 * Microsoft Clarity (loaded in layout.tsx as `window.clarity`) is the live
 * analytics instrument on this site. All functions are no-ops when Clarity
 * is absent so they are safe to call unconditionally in SSR/RSC code paths
 * (just don't import this in server components — keep it "use client" only).
 *
 * Reading results:
 *   Clarity dashboard → Segments → filter by Custom Tag "offerVariant" = "records" etc.
 *   Then compare event counts: offer_impression vs offer_click vs offer_convert.
 */

declare global {
  interface Window {
    clarity?: (method: string, ...args: unknown[]) => void;
  }
}

function c(...args: Parameters<NonNullable<Window["clarity"]>>) {
  if (typeof window === "undefined") return;
  // The layout snippet installs this same queue, but only after the page is
  // interactive. Events fired on first render used to be dropped.
  const clarity = window.clarity ?? function clarityQueue(...queued: unknown[]) {
    const fn = clarityQueue as unknown as { q?: unknown[][] };
    fn.q = fn.q ?? [];
    fn.q.push(queued);
  };
  window.clarity = clarity;
  clarity(...args);
}

/**
 * Tag the Clarity session with the variant shown on this facility page.
 * Call once on mount from FacilityOfferProvider.
 */
export function setOfferVariant(variant: string) {
  c("set", "offerVariant", variant);
}

/** Tag the session with the records button label arm ("control" or "email"). */
export function setOfferLabelArm(arm: string) {
  c("set", "offerLabel", arm);
}

/**
 * Fire when the offer CTA first becomes visible in the DOM.
 * Call once on mount from FacilityOfferProvider.
 */
export function emitOfferImpression(variant: string) {
  c("event", "offer_impression", { variant });
}

/**
 * Fire when the user clicks the CTA button (before modal opens / route starts).
 */
export function emitOfferClick(variant: string) {
  c("event", "offer_click", { variant });
}

/**
 * Fire when the user successfully submits their email in the offer modal.
 */
export function emitOfferConvert(variant: string) {
  c("event", "offer_convert", { variant });
}

/** Paid Facility Watch — impression when the inline paid CTA mounts. */
export function emitPaidWatchImpression() {
  c("event", "paid_watch_impression");
}

/** Paid Facility Watch — user selected monthly or annual plan. */
export function emitPaidWatchPlanSelect(interval: "month" | "year") {
  c("event", "paid_watch_plan_select", { interval });
}

/** Paid Facility Watch — redirected to Stripe Checkout. */
export function emitPaidWatchCheckoutStart(interval: "month" | "year") {
  c("event", "paid_watch_checkout_start", { interval });
}

/** Paid Facility Watch — early-page anchor link clicked (scrolls to Premium). */
export function emitPaidWatchAnchorClick() {
  c("event", "paid_watch_anchor_click");
}

/** Paid Facility Watch — success page loaded after checkout. */
export function emitPaidWatchActivated() {
  c("event", "paid_watch_activated");
}

/** Fire when a checklist or guide email form is submitted successfully. `source` names the form. */
export function emitChecklistSubmit(source: string) {
  c("event", "checklist_submit", { source });
}

/** Fire when an inspection-alert (area watch) signup succeeds. `source` names the form. */
export function emitInspectionAlertSignup(source: string) {
  c("event", "inspection_alert_signup", { source });
}

/** Fire when someone submits a contract to the contract-review tool. */
export function emitContractToolStart() {
  c("event", "contract_tool_start");
}

/** Record brief on the inspections page. `target` is "visit" or "state_report". */
export function emitBriefFindingOpen(target: string) {
  c("event", "brief_finding_open", { target });
}

/** The contract and record review offer came into view. Denominator for the click rate. */
export function emitReviewOfferView() {
  c("event", "review_offer_view");
}

/** `target` is "request" or "sample". */
export function emitReviewOfferClick(target: string) {
  c("event", "review_offer_click", { target });
}
