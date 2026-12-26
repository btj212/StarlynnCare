import { PA_FAQS } from "@/lib/content/stateFaqs";
import type { StateHubConfig } from "./types";

export const paStateConfig: StateHubConfig = {
  stateSlug: "pennsylvania",
  stateCode: "PA",
  stateName: "Pennsylvania",
  edition: "Vol. 01",
  regulatorAbbr: "PA DHS",
  inspectionSrc: "PA DHS OLTL / CMS",
  showZipSearch: false,
  comingCounties: [],
  faqs: PA_FAQS,
  methodologySteps: [
    {
      n: "Step 01",
      t: "Pull the public record",
      p: "Inspection findings are sourced from the Pennsylvania Department of Human Services (DHS) Office of Long-Term Living (OLTL), which regulates Personal Care Homes under 55 Pa Code Chapter 2600 and Assisted Living Residences under Chapter 2800. DHS publishes inspection PDFs on its provider directory portal — StarlynnCare downloads and parses each one. Nursing homes are a separate record: their surveys come from CMS.",
    },
    {
      n: "Step 02",
      t: "Which homes are listed",
      p: "StarlynnCare lists nursing homes, and personal care homes and assisted living residences that hold a DHS 'Special Care' or 'Secure Dementia Care Unit' designation or an Assisted Living Special Care license. Most personal care homes without a designation are not listed yet. The DHS provider directory has every licensed personal care home and assisted living residence.",
    },
    {
      n: "Step 03",
      t: "Publish, with source links",
      p: "Each profile links to its source record at DHS or CMS. Every citation shows its inspection date and the rule cited: a 55 Pa Code section, or a federal tag for a nursing home.",
    },
  ],
  guidesHref: "/pennsylvania/guides",
  stateArticles: [
    {
      slug: "memory-care-licensing",
      title: "Pennsylvania memory care licensing — PCH vs. ALR and the Special Care designation",
      desc: "What DHS OLTL requires for licensed memory care, how Personal Care Homes and Assisted Living Residences differ, and how to read the Special Care / Secure Dementia Care Unit designation on a profile.",
      tags: ["licensing", "inspection"],
      live: true,
    },
    {
      slug: "memory-care-vs-nursing-home",
      title: "Memory care vs. nursing home in Pennsylvania",
      desc: "DHS-licensed memory care vs. PA nursing facilities (DOH + CMS Care Compare) — different regulators, different inspection records, and when to choose each care setting.",
      tags: ["decision", "licensing"],
      live: true,
    },
  ],
  editorialCards: [
    {
      kind: "Pennsylvania licensing guide",
      title: "Pennsylvania memory care licensing (PCH vs. ALR)",
      desc: "What DHS OLTL requires for licensed memory care, how PCH and ALR differ, and the Special Care / Secure Dementia Care Unit designation.",
      meta: "Live · Licensing guide",
      href: "/pennsylvania/memory-care-licensing",
      live: true,
    },
    {
      kind: "Pennsylvania decision guide",
      title: "Memory care vs. nursing home in Pennsylvania",
      desc: "DHS-licensed memory care vs. PA nursing facilities — different regulators, different inspection records, when to choose each.",
      meta: "Live · Decision guide",
      href: "/pennsylvania/memory-care-vs-nursing-home",
      live: true,
    },
    {
      kind: "PA data story · Personal care home",
      title:
        "Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records",
      desc: "This page covers the PA DHS personal care home, license 40624, and a separate nursing home with the same name on that campus is licensed by PA DOH and not covered here.",
      meta: "Live · Inspection data analysis",
      href: "/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy",
      live: true,
    },
    {
      kind: "PA data story · County records",
      title: "Chester and Montgomery county inspection records",
      desc: "An index of PA DHS personal care home inspection records for Chester County and Montgomery County. Each home's record is on its own profile.",
      meta: "Live · Inspection data analysis",
      href: "/pennsylvania/insights/philadelphia-suburbs-worst-records",
      live: true,
    },
    {
      kind: "PA data story · Facility size",
      title: "Facility size and PA DHS inspection records",
      desc: "PA DHS cites a personal care home under 55 Pa Code Chapter 2600 and an assisted living residence under Chapter 2800. Each citation names a regulation section. Bed count is not that record.",
      meta: "Live · Inspection data analysis",
      href: "/pennsylvania/insights/bigger-not-safer",
      live: true,
    },
    {
      kind: "Pennsylvania editorial library",
      title: "All Pennsylvania guides & explainers",
      desc: "Decision guides, licensing explainers, and clinical primers — every StarlynnCare article for Pennsylvania families.",
      meta: "Live · Full library",
      href: "/pennsylvania/guides",
      live: true,
    },
  ],
};
