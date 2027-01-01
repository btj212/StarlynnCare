import { TX_FAQS } from "@/lib/content/stateFaqs";
import type { StateHubConfig } from "./types";

export const txStateConfig: StateHubConfig = {
  stateSlug: "texas",
  stateCode: "TX",
  stateName: "Texas",
  edition: "Vol. 01",
  regulatorAbbr: "HHSC",
  inspectionSrc: "HHSC LTCR",
  showZipSearch: false,
  comingCounties: [],
  faqs: TX_FAQS,
  guidesHref: "/texas/guides",
  stateArticles: [
    {
      slug: "type-a-b-c-licensing",
      title: "Type A, B, and C assisted living in Texas",
      desc: "The license type says which residents a home may serve. It is not a severity rating.",
      tags: ["licensing", "inspection"],
      live: true,
    },
    {
      slug: "memory-care-vs-nursing-home",
      title: "Memory care vs. nursing home (SNF) in Texas",
      desc: "ALF memory care vs skilled nursing — HHSC licensing, Medicare framing, STAR+PLUS waiver context, and what to verify on tours.",
      tags: ["decision", "licensing"],
      live: true,
    },
  ],
  methodologySteps: [
    {
      n: "Step 01",
      t: "Pull the public record",
      p: "Visits and citations come from HHSC's visit history file for assisted living homes, January 2020 to October 2026. Homes and licenses come from its directory of active licenses.",
    },
    {
      n: "Step 02",
      t: "Note the license type difference",
      p: "Type A homes serve residents who can evacuate on their own. Type B homes can serve residents who need help. The type is not a severity rating. Citations carry HHSC's own severity, from potential for minimal harm to immediate threat.",
    },
    {
      n: "Step 03",
      t: "Say what the record leaves out",
      p: "HHSC's file gives the rule and the severity of each citation. It does not include what the inspector wrote, so each page says so and names the rule in plain words.",
    },
  ],
  editorialCards: [
    {
      kind: "Texas licensing",
      title: "Type A, B, and C assisted living in Texas",
      desc: "The license type says which residents a home may serve. It is not a severity rating.",
      meta: "Live · Licensing guide",
      href: "/texas/type-a-b-c-licensing",
      live: true,
    },
    {
      kind: "Comparison Hub",
      title: "Memory care vs. nursing home (SNF)",
      desc: "ALF memory care vs skilled nursing — HHSC licensing, Medicare framing, STAR+PLUS waiver context, and what to verify on tours.",
      meta: "Live · Decision guide",
      href: "/texas/memory-care-vs-nursing-home",
      live: true,
    },
    {
      kind: "Decision framework",
      title: "When is it time for memory care?",
      desc: "Safety signals, parallel clinical + regulatory tracks, and tour discipline before you sign.",
      meta: "Live · Family guide",
      href: "/library/when-is-it-time-for-memory-care",
      live: true,
    },
    {
      kind: "Texas editorial library",
      title: "All Texas guides & explainers",
      desc: "Licensing explainers, inspection guides, decision frameworks — every StarlynnCare article for Texas families.",
      meta: "Live · Full library",
      href: "/texas/guides",
      live: true,
    },
  ],
};
