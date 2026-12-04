import { GOVERNANCE_24_WORDS } from "@/lib/seo/governance";

/** Verbatim governance + editorial independence label (brief §1, §3). */
export function MobileTrustBar() {
  return (
    <section className="m-trust" aria-label="Inspection records">
      <div className="label">Inspection records</div>
      <p>{GOVERNANCE_24_WORDS}</p>
    </section>
  );
}
