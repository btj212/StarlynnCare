import { cache } from "react";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";

/**
 * Live California research corpus. The May 2026 papers analyzed 484 homes;
 * the directory has grown. Counts that describe "what we publish now" come
 * from here. Findings that were computed on the 484-home snapshot stay dated
 * as that study and are not silently rewritten as if they were rerun.
 */

export const CA_FROZEN_STUDY_DATE = "May 11, 2026";
export const CA_FROZEN_STUDY_HOMES = 484;
export const CA_RESEARCH_SOURCE = "CDSS Community Care Licensing";
export const CA_RESEARCH_WINDOW = "all years on file";

export type CaResearchCorpus = {
  homes: number;
  deficiencies: number;
  dementiaStatute: number;
  sharePct: number;
  asOf: string;
  source: string;
  window: string;
};

export function frozenCaStudyDisclaimer(liveHomes: number | null): string {
  const live =
    liveHomes && liveHomes > 0
      ? ` StarlynnCare now publishes ${liveHomes.toLocaleString("en-US")} California homes.`
      : "";
  return (
    `This analysis is a frozen study of ${CA_FROZEN_STUDY_HOMES.toLocaleString("en-US")} ` +
    `publishable California homes as of ${CA_FROZEN_STUDY_DATE}.${live} ` +
    `Findings below were not rerun on the live corpus.`
  );
}

export function formatSharePct(part: number, whole: number): number {
  if (whole <= 0) return 0;
  return Math.round((part / whole) * 1000) / 10;
}

async function loadCaResearchCorpusUncached(): Promise<CaResearchCorpus | null> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return null;

  // One query (migration 0102). The old per-batch head counts ran past the
  // 60 s static generation limit and failed production builds.
  const { data, error } = await supabase.rpc("ca_research_corpus_counts");
  const row = (data as { homes: number; deficiencies: number; dementia_statute: number }[] | null)?.[0];
  if (error || !row) {
    console.error("[caResearchCorpus] counts:", error ?? "no row");
    return null;
  }

  return {
    homes: row.homes,
    deficiencies: row.deficiencies,
    dementiaStatute: row.dementia_statute,
    sharePct: formatSharePct(row.dementia_statute, row.deficiencies),
    asOf: new Date().toISOString().slice(0, 10),
    source: CA_RESEARCH_SOURCE,
    window: CA_RESEARCH_WINDOW,
  };
}

let corpusPromise: Promise<CaResearchCorpus | null> | null = null;

export const loadCaResearchCorpus = cache(function loadCaResearchCorpus(): Promise<CaResearchCorpus | null> {
  if (!corpusPromise) {
    const pending = loadCaResearchCorpusUncached().then((result) => {
      if (result == null && corpusPromise === pending) corpusPromise = null;
      return result;
    });
    corpusPromise = pending;
  }
  return corpusPromise;
});
