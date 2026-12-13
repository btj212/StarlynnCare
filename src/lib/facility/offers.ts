/**
 * Facility-page offer.
 *
 * The 2026 rotation test is over. Records requests were the only offer
 * families kept using, so every profile shows that offer. A checked box on
 * that form starts free inspection alerts. Tour prep and contract review are
 * offered after someone asks for the record, not instead of it.
 */

export type OfferId = "records" | "contract" | "tour";

export type Offer = {
  id: OfferId;
  eyebrow: string;
  headline: string;
  sub: string;
  /** Label on the trigger button */
  ctaLabel: string;
  /** compact label for the sticky/bottom bar */
  ctaLabelCompact: string;
  /** "email" = modal capture; "route" = navigate */
  kind: "email" | "route";
  /** Set when kind is "route" */
  href?: string;
  /** journeyStage sent to /api/watch for email offers */
  journeyStage: string;
  /** Records button label test arm (see offerLabelArm). */
  labelArm?: OfferLabelArm;
};

/**
 * Records button label test, started 2026-12-13.
 *
 * Clarity (30 days to 2026-12-12): 163 sessions clicked the records offer and
 * 36 finished the email form. Recordings showed visitors closing the form
 * within seconds and then reading the free record on the page, which reads as
 * "I expected the record now, not by email". "email" says what happens before
 * the click; "control" keeps the label as it was.
 *
 * Assignment is by facility, so a page always renders the same label (no
 * flicker, ISR-safe) and a signup's arm can be recomputed from facility_id.
 * Read it with Clarity custom tag offerLabel, plus facility_watchers rows
 * (source offer_records) mapped through offerLabelArm(facility_id).
 */
export type OfferLabelArm = "control" | "email";

export const OFFER_LABEL_TEST_START = "2026-12-13";

const EMAIL_ARM_LABELS = {
  ctaLabel: "Email me the full record →",
  ctaLabelCompact: "Email me the record →",
} as const;

/** FNV-1a over the facility id; even = control, odd = email. */
export function offerLabelArm(facilityId: string): OfferLabelArm {
  let h = 0x811c9dc5;
  for (let i = 0; i < facilityId.length; i++) {
    h ^= facilityId.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h % 2 === 0 ? "control" : "email";
}

export const OFFERS: Offer[] = [
  {
    id: "records",
    eyebrow: "Full Inspection Record",
    headline: "Get this facility's complete inspection record.",
    sub: "Every inspection since 2021 — citations, complaint outcomes, and what the state wrote — emailed to you.",
    ctaLabel: "Get the full record →",
    ctaLabelCompact: "Full record →",
    kind: "email",
    journeyStage: "decision",
  },
  {
    id: "contract",
    eyebrow: "Contract Decoder",
    headline: "Decode an admission agreement before you sign.",
    sub: "Send us the contract — we map every fee escalation, discharge trigger, and arbitration clause in plain language.",
    ctaLabel: "Decode the contract →",
    ctaLabelCompact: "Vet contract →",
    kind: "route",
    href: "/tools/contract-review?ref=offer_contract",
    journeyStage: "decision",
  },
  {
    id: "tour",
    eyebrow: "Tour Prep",
    headline: "Get a tour-prep pack for this facility.",
    sub: "A printable checklist of questions specific to this facility's citation history — so you ask about the right things on tour.",
    ctaLabel: "Get the tour-prep pack →",
    ctaLabelCompact: "Tour checklist →",
    kind: "email",
    journeyStage: "decision",
  },
];

/** Every facility page offers the full inspection record; the label depends on the test arm. */
export function assignOffer(
  facilityId: string,
  _stateCode?: string | null,
): Offer {
  const records = getOfferById("records");
  const labelArm = offerLabelArm(facilityId);
  return labelArm === "email"
    ? { ...records, ...EMAIL_ARM_LABELS, labelArm }
    : { ...records, labelArm };
}

export function getOfferById(id: OfferId): Offer {
  return OFFERS.find((o) => o.id === id) ?? OFFERS[0];
}
