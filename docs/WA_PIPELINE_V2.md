# WA Pipeline V2 — Source of Truth

> **Replaces:** `docs/WA_DATA_SOURCES.md` (pre-May 2026 single-source approach)  
> **Status:** Active — all four waves implemented as of May 2026

---

## Architecture overview

```
geo["WA Geo Open Data (ArcGIS REST)"]
cms["CMS Provider Data (data.cms.gov)"]
afhAdv["AFHAdvLookup (dementia filter)"]
sdcpList["DSHS SDCP-ALF list"]
bhForms["BHForms.aspx (per-facility ALF PDFs)"]
afhForms["AFHForms.aspx (per-facility AFH PDFs)"]
prr["PRR pipeline (historical PDFs)"]

geo → universe[(facilities)]
cms → universe
afhAdv → signals[(memory-care signals)]
sdcpList → signals
signals → universe

bhForms → pdfs[(wa_pdf_inventory)]
afhForms → pdfs
cms → deficiencies[(deficiencies, inspections)]
prr → pdfs
pdfs → parser["wa_pdf_parse.py (pdfplumber + OCRmyPDF + Claude Haiku)"]
parser → deficiencies
```

---

## Sources & canonical roles

| Source | Script | Role | Facility types |
|--------|--------|------|----------------|
| WA Geo Open Data (ArcGIS REST) | `wa_geo_directory_ingest.py` | Universe (inventory) | AFH, ALF, ESF |
| CMS Provider Information API | `cms_nh_directory_ingest.py` | Universe (inventory) | NH (SNF) |
| DSHS SDCP-ALF list | `wa_signal_sdcp.py` | MC signal only | ALF |
| Memory Care cert list | `wa_signal_memory_care_cert.py` | MC signal only | ALF |
| ArcGIS `Speciality` (SPDE) | `wa_geo_directory_ingest.py` | Raw training flag. Not a memory-care signal | AFH, ALF |
| AFHAdvLookup / BHAdvLookup | `wa_signal_dementia_specialty.py` | Retired. Do not run. Type-blind ASP.NET guess that stamped 0 rows | — |
| BHForms.aspx | `wa_pdf_download.py` (seeds inventory) | Inspection PDFs | ALF, ESF |
| AFHForms.aspx | `wa_afh_inspections_scrape.py` | Inspection PDFs | AFH |
| CMS Health Deficiencies API | `cms_nh_deficiencies_ingest.py` | Structured deficiencies | NH |
| PRR inbox | `prr_inbox_ingest.py` | Historical PDFs | All |

---

## Facility type matrix

| wa_facility_type | Beds | Inspector | Profile config | MC signal source |
|-----------------|------|-----------|----------------|-----------------|
| `ALF` | 7–200+ | DSHS RCS | `waProfileConfig` | Memory Care Certified, Specialized Dementia Care contract, or the operator's page for that address |
| `AFH` | 2–6 | DSHS RCS | `waProfileConfig` | Memory care only from the operator's page for that address. The dementia specialty is a staff-training credential, not memory care, not an eligibility signal, and not a confirmation that the home accepts residents with dementia |
| `ESF` | varies | DSHS RCS | `waProfileConfig` | Manual review only |
| `NH` | 50–500 | CMS/Medicare | `waNhProfileConfig` | CMS star rating |
| `ARC`/`EARC` | varies | DSHS RCS | `waProfileConfig` | EARC-SDC contract |

AFHs set `wa_afh_residential_flag = true` → no street view, no exterior photo.

---

## Wave summary

### Wave 1 — Correctness (shipped May 2026)

**W1a — PDF parsing pipeline for existing ALFs:**
1. `wa_pdf_download.py` — walks `deficiencies.inspector_narrative` URLs, caches PDFs, seeds `wa_pdf_inventory`
2. `wa_pdf_parse.py` — triages digital vs scanned, OCRmyPDF for scans, Claude Haiku to normalize → deficiency JSON
3. `wa_pdf_backfill.py` — replaces placeholder deficiencies, rebuilds `raw_data.narrative`, optionally re-runs `summarize_inspections.py`

**W1b — CMS Nursing Home ingest:**
1. `cms_nh_directory_ingest.py` — ~225 WA NHs from CMS Provider Information API
2. `cms_nh_deficiencies_ingest.py` — F-tag deficiencies with scope/severity matrix

**W1c — Display:**
- `waNhProfileConfig` in `src/lib/states/WA/profileConfig.ts` — F-tag citation prefix, CMS severity labels
- `WaMcSignalBadges` component — Memory Care Certified, SDCP contract, CMS stars, "Confirmed: accepts residents with dementia" when the home told us so, and "Dementia credential" for an adult family home whose only signal is the specialty
- `FacilityHero` wired to show WA MC signal badges

### Wave 2 — Universe expansion (shipped May 2026)

- `wa_geo_directory_ingest.py` — ArcGIS REST → AFH/ALF/ESF universe (replaces BHAdvLookup as universe source)
- `wa_signal_memory_care_cert.py` — writes `wa_memory_care_certified`
- `wa_signal_sdcp.py` — writes `wa_earc_sdc_contracted`
- `wa_signal_dementia_specialty.py` — retired. Do not run. ArcGIS `Speciality` is raw data on `wa_dementia_specialty` and is not a memory-care signal
- `recompute_publishable.py` — Washington `serves_memory_care` is Memory Care Certified, a Specialized Dementia Care contract, or `mc_program_confirmed`. Not the dementia specialty. Those signals are the memory-care label. The publish gate in code still reflects the older memory-care rule; changing it is pending Blake's decision.

### Display tiers (2026-11-27)

Families need homes that will take a relative with dementia, including homes with no secured unit. `dementiaAcceptanceTier` is display only. It does not change `serves_memory_care` or publishable.

1. Memory care: Memory Care Certified, a Specialized Dementia Care contract, or the operator's page for that address. An adult family home qualifies only from that page.
2. Confirmed: accepts residents with dementia. The home told StarlynnCare it accepts residents with dementia and has no secured unit. Hub section: "Confirmed to accept residents with dementia (no secured unit)".
3. Dementia credential: an adult family home with `wa_dementia_specialty` and no higher signal. Hub section: "Homes with a dementia credential (no secured unit)". The page must not say the home accepts residents with dementia, and it must not call this memory care.

The confirmed section is above the credential section. Both are below memory care and above other licensed facilities. The confirmed value can be stored once migration 0087 is applied. Do not apply that migration from an agent session, and do not write the row from the app.

- `mc_designation_type` = `accepts_dementia_no_secured_unit`
- `mc_program_quote` = the home's words, with the call date
- `mc_review_notes` = the source: a phone call with the date and the staff member's first name, or the operator page URL

The value is not memory care. Pennsylvania still reads only `Secure Dementia Care Unit` and `Special Care`. Amber Hills Assisted Living, Prosser, license 0000002616, is the example and is not updated here.

### Wave 3 — AFH + ESF (shipped May 2026)

- `wa_afh_directory_ingest.py` — Geo pull + `wa_afh_residential_flag = true`
- `wa_afh_inspections_scrape.py` — AFHForms.aspx PDF links → `wa_pdf_inventory`
- `wa_esf_ingest.py` — Geo pull + BHForms.aspx PDF links
- `FacilitySnapshot` — AFH residential privacy: no photo, no street view

### Wave 4 — PRR pipeline (background, ongoing)

- `prr_request_builder.py` — generates DSHS PRR letter + `prr_requests` row
- `prr_inbox_ingest.py` — watches `prr-imports/{prr_id}/` and routes through parse pipeline
- `/admin/prr-queue` — admin page showing pending/in-flight/fulfilled + coverage gaps

---

## Database additions (migration 0029_wa_universe.sql)

### facilities — new columns
| Column | Type | Description |
|--------|------|-------------|
| `wa_memory_care_certified` | boolean | Memory Care unit certification |
| `wa_earc_sdc_contracted` | boolean | EARC-SDC / SDCP contract |
| `wa_dementia_specialty` | boolean | Raw DSHS staff-training flag (ArcGIS Speciality / SPDE). Not memory-care evidence |
| `cms_ccn` | text | CMS Certification Number (SNFs) |
| `cms_overall_rating` | smallint | Medicare 1–5 star rating |
| `geo_archived_at` | date | WA Geo GDLArchiveDate (null = active) |
| `wa_afh_residential_flag` | boolean | 2–6 bed residential home → privacy treatment |

### New tables
- `wa_pdf_inventory` — one row per PDF link; tracks download, parse, backfill state
- `prr_requests` — manual PRR tracking queue

---

## Run order (fresh WA ingest)

```bash
# 1. Universe
python3 scrapers/wa_geo_directory_ingest.py
python3 scrapers/cms_nh_directory_ingest.py --state WA

# 2. MC signals
python3 scrapers/wa_signal_sdcp.py
# Do not run wa_signal_dementia_specialty.py. The column is raw ArcGIS data.
# wa_signal_memory_care_cert.py requires a CSV from DSHS or PRR

# 3. Publishable recompute
python3 scrapers/recompute_publishable.py --state WA

# 4. Inspection data
python3 scrapers/cms_nh_deficiencies_ingest.py --state WA  # NHs: structured, done
python3 scrapers/wa_pdf_download.py                         # ALFs/AFHs: download PDFs
python3 scrapers/wa_pdf_parse.py                            # Parse with Claude Haiku
python3 scrapers/wa_pdf_backfill.py --rescore               # Backfill + re-summarize

# 5. AFH + ESF
python3 scrapers/wa_afh_directory_ingest.py
python3 scrapers/wa_afh_inspections_scrape.py
python3 scrapers/wa_esf_ingest.py
# Then run wa_pdf_download/parse/backfill again to pick up AFH/ESF PDFs

# 6. has_inspection_text recompute
python3 scrapers/recompute_publishable.py --state WA  # step5 sets has_inspection_text
```

---

## Hard constraints

- **Rate limit** `fortress.wa.gov`: 1 req/sec + jitter. ASP.NET app — easy to overwhelm.
- **HCLA reorg through summer 2026.** Anchor scrapers on `fortress.wa.gov` (stable); `dshs.wa.gov` URLs are migrating. Make redirect-tolerant.
- **License-number formats vary** by facility type. Always use `pad_wa_license()` for ALF/AFH/ESF; use bare `cms_ccn` (no padding) for NHs.
- **3-year cutoff is silent.** Public lookups omit older records. PRR pipeline fills historical depth.
- **Join on (state_code, license_number) only.** Never on name.
- **CMS data updated monthly** — refresh NHs weekly is cheap.

---

## Out of scope

- DOH-regulated hospitals/hospices/home-health
- CCRC-level inspections (ingest their ALF/NH sub-units instead)
- Local fire marshal records
- Adult Family Home Council industry data

---

## Related files

- `docs/NEW_STATE_PLAYBOOK.md` — updated to reflect multi-source pattern (CMS works for all states)
- `supabase/migrations/0029_wa_universe.sql` — schema additions
- `.cursor/plans/wa_data_capture_reset_3daffdd2.plan.md` — original plan (do not edit)
