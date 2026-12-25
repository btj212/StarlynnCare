import { IL_FAQS } from "@/lib/content/stateFaqs";
import type { StateHubConfig } from "./types";

export const ilStateConfig: StateHubConfig = {
  stateSlug: "illinois",
  stateCode: "IL",
  stateName: "Illinois",
  edition: "Vol. 01",
  regulatorAbbr: "IDPH",
  inspectionSrc: "IDPH Division of Assisted Living",
  showZipSearch: false,
  comingCounties: [],
  faqs: IL_FAQS,
  methodologySteps: [
    {
      n: "Step 01",
      t: "FOIA-sourced inspection record",
      p: "Inspection and complaint records for Illinois Assisted Living Establishments (ALEs) and Shared Housing Establishments (SHEs) are sourced from the Illinois Department of Public Health (IDPH) Division of Assisted Living via a Freedom of Information Act request, covering visits from January 2024 on. The newest visit on file is dated in the data section of this page. A visit row names the rule that was cited. It is not the inspector's narrative. A statement of deficiency is added only when the LLCS portal publishes the PDF.",
    },
    {
      n: "Step 02",
      t: "Which homes are listed",
      p: "StarlynnCare lists Illinois assisted living establishments with a dementia program in the IDPH record, and a few found by a memory care name. A home is labeled memory care only when the state record supports it. Other assisted living establishments are not listed.",
    },
    {
      n: "Step 03",
      t: "Publish, with source links",
      p: "Each profile links directly to the IDPH LLCS portal record. Every violation shows its citation code, violation type (Type 1/2/3), and the exit date of the inspection visit. No data is fabricated or estimated.",
    },
  ],
  guidesHref: "/illinois/guides",
  stateArticles: [
    {
      slug: "memory-care-licensing",
      title: "Illinois ALE and SHE licensing explained",
      desc: "What IDPH requires to operate an Assisted Living Establishment in Illinois, how Part 295 violations work, and how to read an Illinois facility profile.",
      tags: ["licensing"],
      live: true,
    },
    {
      slug: "memory-care-vs-nursing-home",
      title: "Memory care vs. nursing home in Illinois",
      desc: "IDPH-licensed assisted living and shared housing are a different record from a CMS-surveyed nursing home.",
      tags: ["decision", "licensing"],
      live: true,
    },
  ],
  editorialCards: [
    {
      kind: "Illinois licensing guide",
      title: "Illinois ALE and SHE licensing explained",
      desc: "What IDPH requires to operate an Assisted Living Establishment in Illinois, how Part 295 violations work, and how to read an Illinois facility profile.",
      meta: "Live · Licensing guide",
      href: "/illinois/memory-care-licensing",
      live: true,
    },
    {
      kind: "Illinois decision guide",
      title: "Memory care vs. nursing home in Illinois",
      desc: "IDPH-licensed assisted living and shared housing are a different record from a CMS-surveyed nursing home. A memory-care name is not the Special Alzheimer's designation.",
      meta: "Live · Decision guide",
      href: "/illinois/memory-care-vs-nursing-home",
      live: true,
    },
    {
      kind: "Illinois editorial library",
      title: "All Illinois guides & explainers",
      desc: "Decision guides, licensing explainers, and clinical primers — every StarlynnCare article for Illinois families.",
      meta: "Live · Full library",
      href: "/illinois/guides",
      live: true,
    },
  ],
};
