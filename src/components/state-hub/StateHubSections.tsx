import { onlineState } from "@/lib/states/online";
import { OnlineStateNotes } from "@/components/facility/profile/OnlineStateNotes";
import Link from "next/link";
import { getSeasonAndYear } from "@/lib/data/stateHub";
import type { StateHubData } from "@/lib/data/stateHub";
import type { StateHubConfig } from "@/lib/stateHubConfigs/types";
import { buildStateStatItems, buildStateStatFootnotes } from "@/lib/stateHubConfigs/types";
import { StateHubHero } from "./StateHubHero";
import { StateHubStats } from "./StateHubStats";
import { StateHubMethodology } from "./StateHubMethodology";
import { StateHubBrowse } from "./StateHubBrowse";
import { StateHubEditorial } from "./StateHubEditorial";
import { StateHubReviews } from "./StateHubReviews";
import { StateHubFaq } from "./StateHubFaq";
import { StateHubCta } from "./StateHubCta";
import { StateHubRegulatorLookup } from "./StateHubRegulatorLookup";

type Props = {
  data: StateHubData;
  config: StateHubConfig;
  /** "Licensed care homes", or "Memory care" only when every published home is labeled. */
  headlineTopic?: string;
  /** The state's memory care list page, when it exists. */
  memoryCareLink?: { count: number; href: string } | null;
};

export function StateHubSections({
  data,
  config,
  headlineTopic = "Licensed care homes",
  memoryCareLink = null,
}: Props) {
  const { year } = getSeasonAndYear();
  const { stateSlug, stateName, stateCode } = config;
  const statItems = buildStateStatItems(data.stats, config);
  const statFootnotes = buildStateStatFootnotes(data.stats, config);
  const { counties, topCities, stats, sampleReviews } = data;

  const countyCode = stateCode;
  const online = onlineState(stateCode);
  const cityFirst = counties.length === 0 && config.comingCounties.length === 0;

  return (
    <>
      <StateHubHero
        title={
          <>
            {headlineTopic} in {stateName},{" "}
            <span
              className="px-1"
              style={{ backgroundImage: "linear-gradient(transparent 70%, var(--color-gold-soft) 70%)" }}
            >
              built from state inspection records.
            </span>
          </>
        }
        subtitle="No sales calls. Every claim sourced and dated to a public state record."
        illustrationSrc="/illustrations/hallway-family-staff-conversation.png"
        illustrationAlt={`Illustrated family member speaking with a facility staff member in a hallway — representing the conversations ${stateName} families have when researching memory care options`}
        liveLabel={
          counties.length > 0 ? `Live across ${counties.length} ${countyCode} counties` : `Live across ${stateName}`
        }
        roadmapNote=""
        stateSlug={stateSlug}
        stateName={stateName}
        facilityCount={stats.facilities}
      />

      {memoryCareLink && (
        <div className="mx-auto max-w-[1280px] px-4 pt-8 sm:px-6 md:px-[60px]">
          <Link
            href={memoryCareLink.href}
            className="font-[family-name:var(--font-sans)] text-[15px] font-semibold text-teal underline underline-offset-4"
          >
            See the {memoryCareLink.count} {stateName} homes with the memory care label
          </Link>
        </div>
      )}

      <StateHubStats
        title={<>The {stateName} facility data you need, <em>curated + analyzed for you.</em></>}
        stats={statItems}
        footnotes={statFootnotes}
      />

      <StateHubRegulatorLookup
        stateCode={stateCode}
        stateName={stateName}
      />

      <StateHubMethodology
        sectionTitle={online ? <>What is on each page, <em>and what isn’t.</em></> : <>Three data signals. <em>Compared to peers.</em></>}
        explainerTitle="Data you can trace to a citation number."
        explainerBody={
          online ? (
            <div className="mb-4">
              <p className="m-0">{online.recordNote}</p>
              <OnlineStateNotes stateCode={online.code} checkedAt={stats.lastRefreshed} />
            </div>
          ) : (
          <>
            <p className="mb-4">
              Each facility shows its inspection record directly from {stateName}&rsquo;s regulator — every citation, severity level,
              and repeat violation. We compare each facility against similar {stateName} facilities so you can see what&rsquo;s normal
              and what stands out.
            </p>
          </>
          )
        }
        methodologyHref="/methodology"
        steps={config.methodologySteps}
      />

      <StateHubBrowse
        sectionTitle={
          cityFirst
            ? <>Find a home by <em>city.</em></>
            : <>Start with your county, <em>or jump to your city.</em></>
        }
        stateSlug={stateSlug}
        browseSectionTitle={cityFirst ? "Cities with a published home" : `By county · ${counties.length} live`}
        counties={counties}
        comingCounties={config.comingCounties}
        popularCitiesTitle="Popular cities · By facility count"
        topCities={topCities}
      />

      <StateHubEditorial
        sectionTitle={<>An editorial desk for memory care, <em>backed by primary-source data.</em></>}
        cards={config.editorialCards}
        year={year}
        stateName={config.stateName}
      />

      <StateHubReviews reviews={sampleReviews} />

      <StateHubFaq faqs={config.faqs} />

      <StateHubCta
        facilityCount={stats.facilities}
        ctaHref="#browse"
        ctaLabel={`Browse ${stateName} by city or county`}
      />
    </>
  );
}
