type Point = { clause: string; means: string; ask: string };

/** The home, the agreement and the finding are made up. The parts match a real review. */
const CONTRACT: Point[] = [
  {
    clause: "Section 4.2: the monthly rate may change with 30 days\u2019 written notice.",
    means: "There is no cap and no limit on how often the rate goes up.",
    ask: "Ask for the last three yearly increases, and for a cap in writing for the first year.",
  },
  {
    clause: "Section 5.1: care level is set by the home\u2019s assessment.",
    means: "A new assessment can add $650 a month without your agreement.",
    ask: "Ask to be present for each assessment, and to get the scoring sheet.",
  },
  {
    clause: "Section 9.3: the home may end the agreement if needs exceed its services.",
    means: "The agreement does not say who decides, or on what evidence.",
    ask: "Ask to add that a physician\u2019s written opinion is required.",
  },
];

const RECORD: Point[] = [
  {
    clause: "State finding, March 2026: two residents missed evening medications.",
    means: "The agreement charges a separate medication fee for this service.",
    ask: "Ask what changed after the finding, and what is refunded when a dose is missed.",
  },
];

function Points({ title, points }: { title: string; points: Point[] }) {
  return (
    <div>
      <h3 className="font-[family-name:var(--font-display)] text-[21px] leading-snug text-ink">{title}</h3>
      <ol className="mt-4 space-y-6">
        {points.map((point) => (
          <li key={point.clause} className="border-t border-clearing-rule-2 pt-4">
            <p className="text-[15.5px] font-medium leading-snug text-ink">{point.clause}</p>
            <p className="mt-1.5 text-[15px] leading-relaxed text-ink-2">{point.means}</p>
            <p className="mt-2 border-l-2 border-teal pl-3 text-[15px] leading-relaxed text-ink">{point.ask}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function ReviewSample() {
  return (
    <section
      id="sample"
      aria-labelledby="sample-title"
      className="mt-16 scroll-mt-28 rounded-[22px] border border-clearing-rule-2 bg-clearing-card px-5 py-8 shadow-[var(--shadow-card)] md:px-9"
    >
      <h2 id="sample-title" className="font-[family-name:var(--font-display)] text-[30px] leading-tight text-ink">
        Sample review
      </h2>
      <p className="mt-2 max-w-[60ch] text-[15px] leading-relaxed text-ink-3">
        This home, its agreement and its finding are made up. A real review covers your agreement and the
        home&rsquo;s own state record.
      </p>
      <div className="mt-8 grid gap-10 md:grid-cols-2 md:gap-14">
        <Points title="In the agreement" points={CONTRACT} />
        <Points title="In the state record" points={RECORD} />
      </div>
    </section>
  );
}
