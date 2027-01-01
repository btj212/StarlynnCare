import Link from "next/link";
import type { ReactNode } from "react";
import { ArticleFaq } from "@/components/articles/ArticleFaq";
import { isArticleApproved } from "@/lib/content/articleReview";
import { isHiddenState } from "@/lib/states";
import { SERIOUS_COUNT_SENTENCE } from "@/lib/content/seriousCitationTerms";
import { SERIOUS_EXPLAINER } from "@/lib/content/seriousExplainer";

const prose = "text-[17px] leading-relaxed text-ink-2";
const h2 = "mt-12 font-[family-name:var(--font-display)] text-2xl text-navy";
const linkCls = "text-teal underline-offset-2 hover:underline";
const REPORT_PATH = "/research/memory-care-serious-citations-by-state";

function External({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} className={linkCls} rel="noopener noreferrer">
      {children}
    </a>
  );
}

const STATES: Array<{ name: string; hub: string; tag: string; body: ReactNode }> = [
  {
    name: "California",
    hub: "/california",
    tag: "Type A",
    body: (
      <>
        On a California profile, the red tag is Type A. Type B is not that tag. Immediate Jeopardy is a CMS nursing-home term.{" "}
        <Link href="/library/type-a-vs-type-b-deficiencies-explained" className={linkCls}>
          Type A vs. Type B
        </Link>{" "}
        explains the two classes.
      </>
    ),
  },
  {
    name: "Illinois",
    hub: "/illinois",
    tag: "Type 1",
    body: (
      <>
        On an Illinois profile, the red tag is Type 1. Type 2 and Type 3 are not. Illinois classifies these violations under{" "}
        <External href="https://www.ilga.gov/agencies/JCAR/Sections?PartID=07700295">77 Ill. Adm. Code Part 295</External>.
      </>
    ),
  },
  {
    name: "Pennsylvania",
    hub: "/pennsylvania",
    tag: "Substantiated abuse, revocation, or a provisional license",
    body: (
      <>
        On a Pennsylvania profile, substantiated abuse, revocation, and a provisional license are red tags. Immediate Jeopardy is a CMS term; 55 Pa. Code does not use it. A civil money penalty is not a red tag. Personal care homes follow 55 Pa. Code Chapter 2600. Assisted living residences follow Chapter 2800. The office is the Department of Human Services, not the Department of Health.
      </>
    ),
  },
  {
    name: "Arizona",
    hub: "/arizona",
    tag: "High risk or enforcement",
    body: (
      <>
        On an Arizona profile, the red tag is High Risk or Enforcement. Immediate Jeopardy is a CMS term. The count of homes with a serious citation still includes a finding stored at severity 3 or higher. Inspections are published on{" "}
        <External href="https://azcarecheck.azdhs.gov">AZ Care Check</External>. The licensing rules are A.A.C. Title 9, Chapter 10.
      </>
    ),
  },
  {
    name: "Oregon",
    hub: "/oregon",
    tag: "Level 4",
    body: (
      <>
        On an Oregon profile, the red tag is Level 4. Level 3 is not. Immediate Jeopardy is a CMS term. This count still includes severity 3. Assisted living surveys are under OAR 411-054. The license lookup is the{" "}
        <External href="https://ltclicensing.oregon.gov/">Oregon long-term care licensing site</External>.
      </>
    ),
  },
  {
    name: "Washington",
    hub: "/washington",
    tag: "DSHS finding; Immediate Jeopardy (CMS) on a nursing home",
    body: (
      <>
        On a Washington assisted living profile, the red tag is the DSHS finding as written. On a nursing-home profile, scope-and-severity rows J through L are labeled Immediate Jeopardy (CMS). The count of homes with a serious citation still includes a finding stored at severity 3 or higher.
      </>
    ),
  },
  {
    name: "Minnesota",
    hub: "/minnesota",
    tag: "MDH finding",
    body: (
      <>
        On a Minnesota profile, the red tag is the MDH finding as written. Immediate Jeopardy is a CMS term.
      </>
    ),
  },
  {
    name: "Missouri",
    hub: "/missouri",
    tag: "High risk or complaint",
    body: (
      <>
        On a Missouri profile, the red tag is High Risk or Complaint. Immediate Jeopardy is a CMS term. Citations use 19 CSR tags. The lookup is the{" "}
        <External href="https://healthapps.dhss.mo.gov/showmeltc/">DHSS long-term care search</External>.
      </>
    ),
  },
  {
    name: "Texas",
    hub: "/texas",
    tag: "Immediate threat or Actual harm",
    body: (
      <>
        On a Texas assisted living profile, the red tag is Immediate threat (letters J to L) or Actual harm (G to I). HHSC gives the letter. Immediate Jeopardy is a CMS nursing-home term.
      </>
    ),
  },
  {
    name: "Utah",
    hub: "/utah",
    tag: "Serious, a suspension, or a revocation",
    body: (
      <>
        Utah does not publish a numerical severity scale. On an assisted living profile, the red tag is Serious, Suspension, or Revocation. Immediate Jeopardy (CMS) is reserved for nursing-home J, K, and L. This count still includes severity 3. The license office is the Division of Licensing and Background Checks (DLBC), inside the Department of Health and Human Services.
      </>
    ),
  },
  {
    name: "Colorado",
    hub: "/colorado",
    tag: "Level E on assisted living; CMS J, K, or L on a nursing home",
    body: (
      <>
        On a Colorado assisted living profile, the red tag is Level E. On a Colorado nursing-home profile, letters J, K, and L are Immediate Jeopardy (CMS). Those are not the same scale. This count still includes severity 3 or higher. Assisted living is licensed by CDPHE under 6 CCR 1011-1 Chapter 7.{" "}
        <Link href="/colorado/memory-care-vs-nursing-home" className={linkCls}>
          Assisted living and nursing homes
        </Link>{" "}
        explains why the two records stay separate.
      </>
    ),
  },
];

export async function SeriousCitationExplainer() {
  const showReport = await isArticleApproved(REPORT_PATH);
  const states = STATES.filter((state) => !isHiddenState(state.hub.replace(/^\//, "")));
  return (
    <>
      <p className={prose}>
        A serious citation is a finding in the top severity class a state uses, and each state names that class differently: Type A in California, Type 1 in Illinois, High Risk in Arizona, Level E in Colorado. Immediate Jeopardy is reserved for CMS nursing-home findings.
      </p>
      <p className={`mt-4 ${prose}`}>
        &ldquo;Serious&rdquo; is not one legal term. Each state writes its own top label on an inspection, and the red tag on a profile uses that label.
      </p>
      <p className={`mt-4 ${prose}`}>{SERIOUS_COUNT_SENTENCE}</p>
      <p className={`mt-4 ${prose}`}>
        On a facility profile, the red tag can be narrower than this count. The note under each state says what that profile calls its top tag.
      </p>
      <h2 className={h2}>What is the red tag in each state?</h2>
      <table className="mt-6 w-full border-collapse text-left text-[15px] text-ink-2">
        <thead>
          <tr className="border-b border-ink-4/30">
            <th scope="col" className="py-2 pr-4 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.14em] text-ink-4">
              State
            </th>
            <th scope="col" className="py-2 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.14em] text-ink-4">
              Red tag on a profile
            </th>
          </tr>
        </thead>
        <tbody>
          {states.map((state) => (
            <tr key={state.name} className="border-b border-ink-4/15 align-top">
              <th scope="row" className="py-2 pr-4 font-normal text-navy">
                {state.name}
              </th>
              <td className="py-2">{state.tag}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {states.map((state) => (
        <section key={state.name}>
          <h2 className="mt-12 font-[family-name:var(--font-display)] text-2xl text-navy">
            <Link href={state.hub} className="text-navy underline-offset-2 hover:underline">
              {state.name}
            </Link>
          </h2>
          <p className={`mt-4 ${prose}`}>{state.body}</p>
        </section>
      ))}
      {showReport ? (
        <p className={`mt-10 ${prose}`}>
          The count of homes, by state, is on{" "}
          <Link href={REPORT_PATH} className={linkCls}>
            serious citations at memory care homes, by state
          </Link>
          .
        </p>
      ) : null}
      <h2 className={h2}>How often are homes inspected?</h2>
      <p className={`mt-4 ${prose}`}>
        A home inspected more often has more chances to be cited. Three schedules we have confirmed:
      </p>
      <ul className={`mt-4 list-disc space-y-2 pl-6 ${prose}`}>
        <li>
          California inspects every residential care facility for the elderly at least once a year, unannounced (
          <External href="https://california.public.law/codes/health_and_safety_code_section_1569.33">Health and Safety Code § 1569.33</External>).
        </li>
        <li>Oregon surveys assisted living and residential care facilities every 24 months (OAR 411-054-0105).</li>
        <li>Washington DSHS says it inspects each assisted living facility at least every 18 months.</li>
      </ul>
      <h2 className={h2}>How should I compare homes in two states?</h2>
      <p className={`mt-4 ${prose}`}>
        Compare a home with others in its own state first. States label findings differently, inspect on different schedules, and write to different rules.
      </p>
      <p className={`mt-4 ${prose}`}>
        Across states, use one measure: whether the home had a serious citation in the last 24 months, as counted on{" "}
        <Link href="/data" className={linkCls}>/data</Link>. Then read the finding itself. The date, the rule cited, and the inspector&apos;s description say more than the label.
      </p>
      <ArticleFaq items={SERIOUS_EXPLAINER.faq} />
    </>
  );
}
