-- DRAFT — Blake applies this. Do not run it from an agent session.
-- After applying, refresh facility_snapshot_store
-- (scrapers/refresh_snapshot_cache.py). This file does not refresh it.
--
-- Built from 0091_facility_snapshot_null_facility_type.sql, which is the
-- live facility_snapshot definition. Two methodology fixes:
--
-- 1. Frequency denominator. 0091 counted every citation in the 36-month
--    window, including citations from complaint investigations, but
--    insp_counts kept `and not is_complaint`, so the denominator was
--    routine visits only. Both insp_counts CTEs now count every visit in
--    that window, including complaint investigations.
--
-- 2. Peer bed bands, Option A. Today's `<= 24` band mixed <= 6-bed homes
--    with 7-24 bed homes, and it also put beds IS NULL in that same
--    group. The four bucket CASE blocks now use:
--      beds IS NULL -> 'unknown'  (never collapsed into <= 6)
--      beds <= 6    -> 'xs'
--      beds <= 24   -> 'small'    (7-24)
--      beds <= 60   -> 'medium'   (25-60)
--      beds <= 100  -> 'large'    (61-100)
--      beds > 100   -> 'xl'       (101+)
--    All published Illinois homes have beds IS NULL and must stay in
--    'unknown', not in the <= 6 band.
--
-- Corrected citations in the 36-month window still count. This migration
-- does not discount them. Nursing predicates, the minimum-10 rule, the
-- uncoded-severity rule, scoring, and the output shape stay as in 0091.
--
-- DRAFT — Blake applies this. facility_snapshot_store must be refreshed
-- after applying.

CREATE OR REPLACE FUNCTION public.facility_snapshot(p_facility_id uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
declare
  v_fac       record;
  v_bucket    text;
  v_since36   date := (current_date - interval '36 months')::date;
  v_since12   date := (current_date - interval '12 months')::date;

  v_peers     uuid[];

  v_mc_peers   uuid[];
  v_mc_n       int := 0;
  v_overall_n  int := 0;
  v_saved_peers uuid[];
  v_overall_metrics jsonb;
  v_mc_metrics jsonb;
  v_overall_grade jsonb;
  v_mc_grade jsonb;
  v_overall_measured boolean := true;
  v_mc_measured boolean := true;
  v_peer_n    int  := 0;
  v_nursing   boolean := false;
  v_fallback  int  := 0;
  v_peer_def  text;

  v_sev_val   numeric := 0;
  v_rep_val   numeric := 0;
  v_freq_val  numeric;        -- NULL when no visits in the 36-month window
  v_traj_val  numeric := 0;
  v_sev_med   numeric := 0;
  v_rep_med   numeric := 0;
  v_freq_med  numeric;        -- NULL when no peers have visits in the window
  v_traj_med  numeric := 0;
  v_sev_pct   int;
  v_rep_pct   int;
  v_freq_pct  int;            -- NULL when no visits in the 36-month window
  v_traj_pct  int;

  v_composite      int;
  v_letter         text;
  v_has_insp       boolean := false;
  v_severity_measured boolean := true;
  v_window_n   int := 0;
  v_uncoded_n  int := 0;

  v_traj_json  jsonb;
  v_heat_json  jsonb;
  v_quote_json jsonb;
begin
  -- ── Load facility ──────────────────────────────────────
  select * into v_fac from facilities where id = p_facility_id;
  if not found then return null; end if;

  v_bucket := case
    when v_fac.beds is null then 'unknown'
    when v_fac.beds <= 6 then 'xs'
    when v_fac.beds <= 24 then 'small'
    when v_fac.beds <= 60  then 'medium'
    when v_fac.beds <= 100 then 'large'
    else 'xl'
  end;

  -- ── 1. Elder-care and nursing layers, same state and size group ──
  v_nursing :=
    NOT ((coalesce(v_fac.name,'') ~* '(\mchild|children|\myouth\M|adolescen|juvenile|behavio|psychiatr|mental health|\mICF\M|\mIID\M|intellectual|developmental|group home|hospital|treatment center|crisis|substance|detox)' AND coalesce(v_fac.name,'') !~* 'fountain of youth'))
    AND NOT (v_fac.state_code <> 'CA' AND coalesce(v_fac.name,'') ~* '(home health|home care|homecare)' AND NOT ((v_fac.state_code = 'AZ' AND btrim(v_fac.license_type) = 'Assisted Living Home') OR (v_fac.state_code = 'WA' AND upper(btrim(coalesce(v_fac.wa_facility_type,''))) = 'AFH')))
    AND (coalesce(v_fac.facility_type,'') = 'Nursing Home' OR btrim(coalesce(v_fac.license_type,'')) IN ('NF','Nursing Care Facility'))
    AND v_fac.id NOT IN ('017bc898-6424-4961-96e6-505384bd672c', '03d6baca-be71-4b24-a6f9-5fe7e45830d5', '042db8b3-c596-4840-9015-8ed2fb663f51', '09bb1887-833f-40a4-8e4e-2f01995ddb47', '0b4eae0c-65fa-4fba-b65f-5013441941d5', '0c732180-6b47-464e-b856-857d1f9b5627', '0f8729d2-539b-44c9-b5b9-88e801b7a8ba', '11db0c29-1035-42b1-850a-ce97c281f5e2', '1656cb3e-afde-47bc-af88-897a136b7745', '16dfccfa-a4ca-4eef-bb4e-2ebaf1206c5e', '173609c8-fa73-4b2b-a64a-f583953ea5f0', '1a621fe2-e030-486d-a08e-9fe8ea76b296', '1aa6322b-96c7-4814-9b8f-41d2afc67ab8', '1c9d9494-a1c4-454c-93aa-125997e994eb', '1df25cf7-bbd5-4bb8-8ff3-ccfcbad16f7a', '1e27c02c-7c39-4d95-9b3f-44f18d3abc6c', '221ce2ee-bdaf-46c2-8c34-a0c1bd653603', '2308b349-971c-4ddc-b35f-96d0ddd43fe4', '232f33b6-eb8a-4062-8eda-1f5021796e72', '25a55aca-a0fa-420e-86fb-bf5bda43f620', '25dfc440-9aa3-4476-8b94-c3f28299ed0a', '2ca49ffc-9aca-4c76-902a-e85a1ec87c59', '2ce11725-cae9-48bb-8915-d4501b2a96df', '2d497881-2a4b-4ec6-b084-1d37b49551e9', '2e301461-45a4-4190-a38b-54886ba4f8e5', '31d3092a-6819-47ab-9702-d9707153e722', '3457437a-31a3-42ff-aa06-8000feb48214', '355377e4-5203-4dc1-b959-8261f24908ef', '356073d0-0f52-4eae-9a50-f93ffd8cb0d1', '3675a895-7be9-49b9-b4f3-6175f8a375df', '36f93393-98c6-41be-92b3-2030b46c6559', '381f474b-cfad-474f-9259-49802dc9caf2', '3bac8bee-404b-459d-ae59-61838fe36413', '40451fab-3660-457f-a480-965e3abb5d7b', '41a41119-a373-4a5f-942c-d2309e91f23b', '42be16fc-d529-47a7-bdb8-6c60333ae94e', '435de07b-2dcb-4b3f-ac37-e465a34614ec', '435eb3ae-a49f-40a2-a713-d84b3d15ca3d', '46701966-08b0-4f84-9278-c36edc0e3c31', '46dbf8fb-714b-457b-ba00-e6e4640126c3', '482232cd-326c-48e0-961e-9b5a260b55eb', '48c5abb9-4691-4e29-a984-d40500f239cf', '4a1fd5bc-57f0-48aa-a36a-665a0d8f8293', '4acfa3ef-b4ce-480d-b833-63fa5fcd8191', '4cd910e6-bd54-4fb7-9836-bddb5b167751', '4eda7a81-66e1-4180-8c84-6cbaf89b2f43', '4f1198c5-794c-408f-a77f-b75327bc48d1', '51b467b1-507b-4388-a8be-82c02ea3ddff', '53172d35-c64e-46b6-80e0-252bf1f7ed37', '53993b70-dafb-4ec2-bed4-f25db96766ad', '53c4fd49-7394-48c7-b250-b6d198ebb460', '5468dae7-c27a-4e37-a256-814971b0d5a6', '55fd956c-948e-43d9-abe3-d5112547abf8', '5aeafdf3-ae24-4504-bcc0-99df9d02aa04', '5f26968e-4043-4fda-a5a7-a021b5c6b1dc', '602c3a6e-3905-49d1-bc78-ae1c2288d505', '607023ab-851a-4124-a01f-19dce132b5a6', '637ca1ec-ea83-4819-ba0d-da9f2abdf42c', '66c9c65e-3fc6-418d-b602-720ce4fc2353', '68df34ab-6cc2-4362-a6cf-a5f397e76da9', '6d6aa968-e9c7-4b4d-bfa1-353a6a680b89', '6fc8b178-8ac0-4859-bc8b-b66febebbbc6', '70029651-1edd-49a4-a663-bdd67767d64a', '70a273fd-50b4-407e-9e9c-6b9d3bcdae8d', '727b6728-1f6f-476b-a6df-210a690ab866', '767ab40c-2b31-4223-a8da-2217191159ef', '76b7fa61-f5b6-4150-b3d5-a2b95091c6ae', '77892d62-41e4-4b07-b991-3892123ffadd', '7910d0d1-0da0-4043-acf3-3027f0da5e14', '798309c4-2675-4007-b519-9d7d944320c1', '7b82f233-540c-488a-b5c6-5129788e68a5', '7dcb3613-0777-4168-881b-c2b2f9ab992b', '7eadd4f7-b574-4a95-b334-37d9d4775a8e', '8004a166-d334-428a-be00-d675f695dad6', '80f4dbce-feeb-4290-beba-785f6353ca77', '81e1740d-9f31-4fd5-9b6b-f118eb045c00', '8243982f-0f63-4207-b50e-e6871cff9783', '83c76d2d-3a12-4979-aa90-94cb820d88b2', '85341e79-bd86-404c-a679-da35bb6e50c5', '860e1c84-1b6c-4aea-9e2d-daf4296fd7b0', '86893ae9-4e9f-4d59-a13d-c88cb19d16b3', '8c1df6c5-17c8-4e3a-a5a4-447172bf9f99', '958307ad-576e-4e77-83f2-7cbed7b00ac5', '961ac6a6-fa05-4dcf-b324-4b6462194b30', '97623d12-fd39-4d50-b21f-39641d47dffe', '9c2568a4-8598-4519-a91c-82d17c8a7692', '9c91ca00-7b48-41a2-bbfc-3e3817a9bf9f', '9cf9ad11-9bc2-475c-b576-d910f5316d0f', '9d53bdea-1c59-4d14-8312-605ef66a2272', '9eb9495c-f3bd-4711-a848-f9460eeea46c', 'a57105e8-878a-42b7-a83f-31c01155d093', 'a65bdc01-2b18-44fb-988f-767aa8d264fb', 'a951abd3-c23f-42dd-a288-cc75d4e24106', 'ad84858f-d4e0-4131-a9eb-34b87aee8bf4', 'ada7cb12-089e-40a1-88bb-df2cc5325036', 'b00ca9cd-e1d7-4996-9242-60ef4284cca8', 'b1d55cce-8b6a-48a5-afa1-5714dc2be1d7', 'b245a438-df74-48f9-af0e-456beb00c50b', 'b3669b47-9fbd-42ac-a11e-c0023ae2c189', 'b5f5806b-4b33-4ee2-8021-3b3cb7e22cba', 'bbb7f2f1-5fc9-4fca-9668-e5552f95ba64', 'bbd91f89-3fd5-441d-b909-52b05312e45e', 'bc0cd981-e331-44ac-9667-d0e12edcd59a', 'bf6db5eb-f940-40a9-acac-f0bf6de713bc', 'c0290372-543d-4702-8557-0e6c9b87d276', 'c1e78b53-599f-4176-995e-a3204ca62a00', 'c24e17a8-883e-474b-8a4c-63339625e83e', 'c28707ef-fba7-47d1-98aa-ac6156f8e760', 'c5781a7a-8d0f-40fa-abbd-7d29862e39e8', 'c75509d1-5a29-469e-9cc7-cb19527f151b', 'c944ecfc-47fb-442c-bab4-3279a2ada097', 'c9fc13ee-3c88-4155-b18e-f5d94ed1b6b4', 'ca36be67-8bf2-4874-95bb-2dcf6b203fa1', 'cb6fa5d1-a843-4750-b1b3-97a64f2547fe', 'cce2e1d3-0666-4723-ae3b-574f72cde02a', 'cdc3a323-9c87-4d60-81b7-49680c8aeb1c', 'ceb8b3e8-ba06-4740-8879-6b7fe181e244', 'd012877a-134c-4fa5-a013-58707de24589', 'd1d7749b-4248-4349-9fb4-2ea1ce4bd91f', 'd26e8b4d-e5e7-48ac-a51f-3dfd85d126b5', 'd31d4957-f95b-422c-8967-26f58c8e70f0', 'd56dae5b-f431-49aa-ae22-7896f9a64e5c', 'd63c6ebd-3641-4ca7-aea2-5e829b5df46a', 'dbcbe25b-30ed-4c78-acd0-04db4028121a', 'dd452df2-0e71-4a60-99dd-45db4c2bc6da', 'de38bdf7-d83a-4f7f-8880-64c2e1a536f8', 'deb68c2d-c376-46f9-84ad-96ddc37bf69d', 'dee3f958-2e79-4747-bad6-019cc3e0680f', 'df19fd54-3619-4858-898e-f623061cd20b', 'e0e635fa-68fd-492f-a157-1a84034778ce', 'e50cc1b0-91cf-413a-8c24-60b4dfc41bd3', 'e660b8e2-0ffb-4431-af21-13c232a2a482', 'e7294deb-c977-421a-8c8e-e773f245845a', 'e8abc9e1-4313-4e5e-9107-13503f68849e', 'eb5d63bc-23cd-468e-8fcc-bf98b2defde5', 'ec3e70a0-3467-4043-a153-9ddeb172f159', 'ecd355d8-d187-49c5-b6ac-0b4899856adc', 'ef812d8c-7438-4529-8361-23a273e027ad', 'efb0a0d5-c3b6-43e3-888a-3c822546814b', 'f015b7c7-69bc-40d3-b1cc-cea81d5872e3', 'f21e8f05-f792-4fa0-a239-de6dcd6942f2', 'f5b66852-b9e0-42e7-b6e6-cc5d34d37091', 'f5c0269e-32a4-4fc0-bcab-0b01567029ac', 'f6fc96ad-4f0f-46c3-b971-1d2c7d1f329f', 'fb15639e-b5f6-416b-856e-1de68c8af052');

  if v_nursing then
    select array_agg(id)
    into   v_peers
    from   facilities
    where  state_code = v_fac.state_code
      and  publishable = true
      and  NOT ((coalesce(name,'') ~* '(\mchild|children|\myouth\M|adolescen|juvenile|behavio|psychiatr|mental health|\mICF\M|\mIID\M|intellectual|developmental|group home|hospital|treatment center|crisis|substance|detox)' AND coalesce(name,'') !~* 'fountain of youth'))
      and  NOT (state_code <> 'CA' AND coalesce(name,'') ~* '(home health|home care|homecare)' AND NOT ((state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home') OR (state_code = 'WA' AND upper(btrim(coalesce(wa_facility_type,''))) = 'AFH')))
      and  (coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))
      and  id NOT IN ('017bc898-6424-4961-96e6-505384bd672c', '03d6baca-be71-4b24-a6f9-5fe7e45830d5', '042db8b3-c596-4840-9015-8ed2fb663f51', '09bb1887-833f-40a4-8e4e-2f01995ddb47', '0b4eae0c-65fa-4fba-b65f-5013441941d5', '0c732180-6b47-464e-b856-857d1f9b5627', '0f8729d2-539b-44c9-b5b9-88e801b7a8ba', '11db0c29-1035-42b1-850a-ce97c281f5e2', '1656cb3e-afde-47bc-af88-897a136b7745', '16dfccfa-a4ca-4eef-bb4e-2ebaf1206c5e', '173609c8-fa73-4b2b-a64a-f583953ea5f0', '1a621fe2-e030-486d-a08e-9fe8ea76b296', '1aa6322b-96c7-4814-9b8f-41d2afc67ab8', '1c9d9494-a1c4-454c-93aa-125997e994eb', '1df25cf7-bbd5-4bb8-8ff3-ccfcbad16f7a', '1e27c02c-7c39-4d95-9b3f-44f18d3abc6c', '221ce2ee-bdaf-46c2-8c34-a0c1bd653603', '2308b349-971c-4ddc-b35f-96d0ddd43fe4', '232f33b6-eb8a-4062-8eda-1f5021796e72', '25a55aca-a0fa-420e-86fb-bf5bda43f620', '25dfc440-9aa3-4476-8b94-c3f28299ed0a', '2ca49ffc-9aca-4c76-902a-e85a1ec87c59', '2ce11725-cae9-48bb-8915-d4501b2a96df', '2d497881-2a4b-4ec6-b084-1d37b49551e9', '2e301461-45a4-4190-a38b-54886ba4f8e5', '31d3092a-6819-47ab-9702-d9707153e722', '3457437a-31a3-42ff-aa06-8000feb48214', '355377e4-5203-4dc1-b959-8261f24908ef', '356073d0-0f52-4eae-9a50-f93ffd8cb0d1', '3675a895-7be9-49b9-b4f3-6175f8a375df', '36f93393-98c6-41be-92b3-2030b46c6559', '381f474b-cfad-474f-9259-49802dc9caf2', '3bac8bee-404b-459d-ae59-61838fe36413', '40451fab-3660-457f-a480-965e3abb5d7b', '41a41119-a373-4a5f-942c-d2309e91f23b', '42be16fc-d529-47a7-bdb8-6c60333ae94e', '435de07b-2dcb-4b3f-ac37-e465a34614ec', '435eb3ae-a49f-40a2-a713-d84b3d15ca3d', '46701966-08b0-4f84-9278-c36edc0e3c31', '46dbf8fb-714b-457b-ba00-e6e4640126c3', '482232cd-326c-48e0-961e-9b5a260b55eb', '48c5abb9-4691-4e29-a984-d40500f239cf', '4a1fd5bc-57f0-48aa-a36a-665a0d8f8293', '4acfa3ef-b4ce-480d-b833-63fa5fcd8191', '4cd910e6-bd54-4fb7-9836-bddb5b167751', '4eda7a81-66e1-4180-8c84-6cbaf89b2f43', '4f1198c5-794c-408f-a77f-b75327bc48d1', '51b467b1-507b-4388-a8be-82c02ea3ddff', '53172d35-c64e-46b6-80e0-252bf1f7ed37', '53993b70-dafb-4ec2-bed4-f25db96766ad', '53c4fd49-7394-48c7-b250-b6d198ebb460', '5468dae7-c27a-4e37-a256-814971b0d5a6', '55fd956c-948e-43d9-abe3-d5112547abf8', '5aeafdf3-ae24-4504-bcc0-99df9d02aa04', '5f26968e-4043-4fda-a5a7-a021b5c6b1dc', '602c3a6e-3905-49d1-bc78-ae1c2288d505', '607023ab-851a-4124-a01f-19dce132b5a6', '637ca1ec-ea83-4819-ba0d-da9f2abdf42c', '66c9c65e-3fc6-418d-b602-720ce4fc2353', '68df34ab-6cc2-4362-a6cf-a5f397e76da9', '6d6aa968-e9c7-4b4d-bfa1-353a6a680b89', '6fc8b178-8ac0-4859-bc8b-b66febebbbc6', '70029651-1edd-49a4-a663-bdd67767d64a', '70a273fd-50b4-407e-9e9c-6b9d3bcdae8d', '727b6728-1f6f-476b-a6df-210a690ab866', '767ab40c-2b31-4223-a8da-2217191159ef', '76b7fa61-f5b6-4150-b3d5-a2b95091c6ae', '77892d62-41e4-4b07-b991-3892123ffadd', '7910d0d1-0da0-4043-acf3-3027f0da5e14', '798309c4-2675-4007-b519-9d7d944320c1', '7b82f233-540c-488a-b5c6-5129788e68a5', '7dcb3613-0777-4168-881b-c2b2f9ab992b', '7eadd4f7-b574-4a95-b334-37d9d4775a8e', '8004a166-d334-428a-be00-d675f695dad6', '80f4dbce-feeb-4290-beba-785f6353ca77', '81e1740d-9f31-4fd5-9b6b-f118eb045c00', '8243982f-0f63-4207-b50e-e6871cff9783', '83c76d2d-3a12-4979-aa90-94cb820d88b2', '85341e79-bd86-404c-a679-da35bb6e50c5', '860e1c84-1b6c-4aea-9e2d-daf4296fd7b0', '86893ae9-4e9f-4d59-a13d-c88cb19d16b3', '8c1df6c5-17c8-4e3a-a5a4-447172bf9f99', '958307ad-576e-4e77-83f2-7cbed7b00ac5', '961ac6a6-fa05-4dcf-b324-4b6462194b30', '97623d12-fd39-4d50-b21f-39641d47dffe', '9c2568a4-8598-4519-a91c-82d17c8a7692', '9c91ca00-7b48-41a2-bbfc-3e3817a9bf9f', '9cf9ad11-9bc2-475c-b576-d910f5316d0f', '9d53bdea-1c59-4d14-8312-605ef66a2272', '9eb9495c-f3bd-4711-a848-f9460eeea46c', 'a57105e8-878a-42b7-a83f-31c01155d093', 'a65bdc01-2b18-44fb-988f-767aa8d264fb', 'a951abd3-c23f-42dd-a288-cc75d4e24106', 'ad84858f-d4e0-4131-a9eb-34b87aee8bf4', 'ada7cb12-089e-40a1-88bb-df2cc5325036', 'b00ca9cd-e1d7-4996-9242-60ef4284cca8', 'b1d55cce-8b6a-48a5-afa1-5714dc2be1d7', 'b245a438-df74-48f9-af0e-456beb00c50b', 'b3669b47-9fbd-42ac-a11e-c0023ae2c189', 'b5f5806b-4b33-4ee2-8021-3b3cb7e22cba', 'bbb7f2f1-5fc9-4fca-9668-e5552f95ba64', 'bbd91f89-3fd5-441d-b909-52b05312e45e', 'bc0cd981-e331-44ac-9667-d0e12edcd59a', 'bf6db5eb-f940-40a9-acac-f0bf6de713bc', 'c0290372-543d-4702-8557-0e6c9b87d276', 'c1e78b53-599f-4176-995e-a3204ca62a00', 'c24e17a8-883e-474b-8a4c-63339625e83e', 'c28707ef-fba7-47d1-98aa-ac6156f8e760', 'c5781a7a-8d0f-40fa-abbd-7d29862e39e8', 'c75509d1-5a29-469e-9cc7-cb19527f151b', 'c944ecfc-47fb-442c-bab4-3279a2ada097', 'c9fc13ee-3c88-4155-b18e-f5d94ed1b6b4', 'ca36be67-8bf2-4874-95bb-2dcf6b203fa1', 'cb6fa5d1-a843-4750-b1b3-97a64f2547fe', 'cce2e1d3-0666-4723-ae3b-574f72cde02a', 'cdc3a323-9c87-4d60-81b7-49680c8aeb1c', 'ceb8b3e8-ba06-4740-8879-6b7fe181e244', 'd012877a-134c-4fa5-a013-58707de24589', 'd1d7749b-4248-4349-9fb4-2ea1ce4bd91f', 'd26e8b4d-e5e7-48ac-a51f-3dfd85d126b5', 'd31d4957-f95b-422c-8967-26f58c8e70f0', 'd56dae5b-f431-49aa-ae22-7896f9a64e5c', 'd63c6ebd-3641-4ca7-aea2-5e829b5df46a', 'dbcbe25b-30ed-4c78-acd0-04db4028121a', 'dd452df2-0e71-4a60-99dd-45db4c2bc6da', 'de38bdf7-d83a-4f7f-8880-64c2e1a536f8', 'deb68c2d-c376-46f9-84ad-96ddc37bf69d', 'dee3f958-2e79-4747-bad6-019cc3e0680f', 'df19fd54-3619-4858-898e-f623061cd20b', 'e0e635fa-68fd-492f-a157-1a84034778ce', 'e50cc1b0-91cf-413a-8c24-60b4dfc41bd3', 'e660b8e2-0ffb-4431-af21-13c232a2a482', 'e7294deb-c977-421a-8c8e-e773f245845a', 'e8abc9e1-4313-4e5e-9107-13503f68849e', 'eb5d63bc-23cd-468e-8fcc-bf98b2defde5', 'ec3e70a0-3467-4043-a153-9ddeb172f159', 'ecd355d8-d187-49c5-b6ac-0b4899856adc', 'ef812d8c-7438-4529-8361-23a273e027ad', 'efb0a0d5-c3b6-43e3-888a-3c822546814b', 'f015b7c7-69bc-40d3-b1cc-cea81d5872e3', 'f21e8f05-f792-4fa0-a239-de6dcd6942f2', 'f5b66852-b9e0-42e7-b6e6-cc5d34d37091', 'f5c0269e-32a4-4fc0-bcab-0b01567029ac', 'f6fc96ad-4f0f-46c3-b971-1d2c7d1f329f', 'fb15639e-b5f6-416b-856e-1de68c8af052')
      and  EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)
      and  (case when beds is null then 'unknown'
               when beds <= 6 then 'xs'
               when beds <= 24 then 'small'
               when beds <= 60  then 'medium'
               when beds <= 100 then 'large'
               else 'xl' end) = v_bucket;
    v_mc_n := 0;
  else
    select array_agg(id)
    into   v_peers
    from   facilities
    where  state_code = v_fac.state_code
      and  publishable = true
      and  (
        id IN ('017bc898-6424-4961-96e6-505384bd672c', '03d6baca-be71-4b24-a6f9-5fe7e45830d5', '042db8b3-c596-4840-9015-8ed2fb663f51', '09bb1887-833f-40a4-8e4e-2f01995ddb47', '0b4eae0c-65fa-4fba-b65f-5013441941d5', '0c732180-6b47-464e-b856-857d1f9b5627', '0f8729d2-539b-44c9-b5b9-88e801b7a8ba', '11db0c29-1035-42b1-850a-ce97c281f5e2', '1656cb3e-afde-47bc-af88-897a136b7745', '16dfccfa-a4ca-4eef-bb4e-2ebaf1206c5e', '173609c8-fa73-4b2b-a64a-f583953ea5f0', '1a621fe2-e030-486d-a08e-9fe8ea76b296', '1aa6322b-96c7-4814-9b8f-41d2afc67ab8', '1c9d9494-a1c4-454c-93aa-125997e994eb', '1df25cf7-bbd5-4bb8-8ff3-ccfcbad16f7a', '1e27c02c-7c39-4d95-9b3f-44f18d3abc6c', '221ce2ee-bdaf-46c2-8c34-a0c1bd653603', '2308b349-971c-4ddc-b35f-96d0ddd43fe4', '232f33b6-eb8a-4062-8eda-1f5021796e72', '25a55aca-a0fa-420e-86fb-bf5bda43f620', '25dfc440-9aa3-4476-8b94-c3f28299ed0a', '2ca49ffc-9aca-4c76-902a-e85a1ec87c59', '2ce11725-cae9-48bb-8915-d4501b2a96df', '2d497881-2a4b-4ec6-b084-1d37b49551e9', '2e301461-45a4-4190-a38b-54886ba4f8e5', '31d3092a-6819-47ab-9702-d9707153e722', '3457437a-31a3-42ff-aa06-8000feb48214', '355377e4-5203-4dc1-b959-8261f24908ef', '356073d0-0f52-4eae-9a50-f93ffd8cb0d1', '3675a895-7be9-49b9-b4f3-6175f8a375df', '36f93393-98c6-41be-92b3-2030b46c6559', '381f474b-cfad-474f-9259-49802dc9caf2', '3bac8bee-404b-459d-ae59-61838fe36413', '40451fab-3660-457f-a480-965e3abb5d7b', '41a41119-a373-4a5f-942c-d2309e91f23b', '42be16fc-d529-47a7-bdb8-6c60333ae94e', '435de07b-2dcb-4b3f-ac37-e465a34614ec', '435eb3ae-a49f-40a2-a713-d84b3d15ca3d', '46701966-08b0-4f84-9278-c36edc0e3c31', '46dbf8fb-714b-457b-ba00-e6e4640126c3', '482232cd-326c-48e0-961e-9b5a260b55eb', '48c5abb9-4691-4e29-a984-d40500f239cf', '4a1fd5bc-57f0-48aa-a36a-665a0d8f8293', '4acfa3ef-b4ce-480d-b833-63fa5fcd8191', '4cd910e6-bd54-4fb7-9836-bddb5b167751', '4eda7a81-66e1-4180-8c84-6cbaf89b2f43', '4f1198c5-794c-408f-a77f-b75327bc48d1', '51b467b1-507b-4388-a8be-82c02ea3ddff', '53172d35-c64e-46b6-80e0-252bf1f7ed37', '53993b70-dafb-4ec2-bed4-f25db96766ad', '53c4fd49-7394-48c7-b250-b6d198ebb460', '5468dae7-c27a-4e37-a256-814971b0d5a6', '55fd956c-948e-43d9-abe3-d5112547abf8', '5aeafdf3-ae24-4504-bcc0-99df9d02aa04', '5f26968e-4043-4fda-a5a7-a021b5c6b1dc', '602c3a6e-3905-49d1-bc78-ae1c2288d505', '607023ab-851a-4124-a01f-19dce132b5a6', '637ca1ec-ea83-4819-ba0d-da9f2abdf42c', '66c9c65e-3fc6-418d-b602-720ce4fc2353', '68df34ab-6cc2-4362-a6cf-a5f397e76da9', '6d6aa968-e9c7-4b4d-bfa1-353a6a680b89', '6fc8b178-8ac0-4859-bc8b-b66febebbbc6', '70029651-1edd-49a4-a663-bdd67767d64a', '70a273fd-50b4-407e-9e9c-6b9d3bcdae8d', '727b6728-1f6f-476b-a6df-210a690ab866', '767ab40c-2b31-4223-a8da-2217191159ef', '76b7fa61-f5b6-4150-b3d5-a2b95091c6ae', '77892d62-41e4-4b07-b991-3892123ffadd', '7910d0d1-0da0-4043-acf3-3027f0da5e14', '798309c4-2675-4007-b519-9d7d944320c1', '7b82f233-540c-488a-b5c6-5129788e68a5', '7dcb3613-0777-4168-881b-c2b2f9ab992b', '7eadd4f7-b574-4a95-b334-37d9d4775a8e', '8004a166-d334-428a-be00-d675f695dad6', '80f4dbce-feeb-4290-beba-785f6353ca77', '81e1740d-9f31-4fd5-9b6b-f118eb045c00', '8243982f-0f63-4207-b50e-e6871cff9783', '83c76d2d-3a12-4979-aa90-94cb820d88b2', '85341e79-bd86-404c-a679-da35bb6e50c5', '860e1c84-1b6c-4aea-9e2d-daf4296fd7b0', '86893ae9-4e9f-4d59-a13d-c88cb19d16b3', '8c1df6c5-17c8-4e3a-a5a4-447172bf9f99', '958307ad-576e-4e77-83f2-7cbed7b00ac5', '961ac6a6-fa05-4dcf-b324-4b6462194b30', '97623d12-fd39-4d50-b21f-39641d47dffe', '9c2568a4-8598-4519-a91c-82d17c8a7692', '9c91ca00-7b48-41a2-bbfc-3e3817a9bf9f', '9cf9ad11-9bc2-475c-b576-d910f5316d0f', '9d53bdea-1c59-4d14-8312-605ef66a2272', '9eb9495c-f3bd-4711-a848-f9460eeea46c', 'a57105e8-878a-42b7-a83f-31c01155d093', 'a65bdc01-2b18-44fb-988f-767aa8d264fb', 'a951abd3-c23f-42dd-a288-cc75d4e24106', 'ad84858f-d4e0-4131-a9eb-34b87aee8bf4', 'ada7cb12-089e-40a1-88bb-df2cc5325036', 'b00ca9cd-e1d7-4996-9242-60ef4284cca8', 'b1d55cce-8b6a-48a5-afa1-5714dc2be1d7', 'b245a438-df74-48f9-af0e-456beb00c50b', 'b3669b47-9fbd-42ac-a11e-c0023ae2c189', 'b5f5806b-4b33-4ee2-8021-3b3cb7e22cba', 'bbb7f2f1-5fc9-4fca-9668-e5552f95ba64', 'bbd91f89-3fd5-441d-b909-52b05312e45e', 'bc0cd981-e331-44ac-9667-d0e12edcd59a', 'bf6db5eb-f940-40a9-acac-f0bf6de713bc', 'c0290372-543d-4702-8557-0e6c9b87d276', 'c1e78b53-599f-4176-995e-a3204ca62a00', 'c24e17a8-883e-474b-8a4c-63339625e83e', 'c28707ef-fba7-47d1-98aa-ac6156f8e760', 'c5781a7a-8d0f-40fa-abbd-7d29862e39e8', 'c75509d1-5a29-469e-9cc7-cb19527f151b', 'c944ecfc-47fb-442c-bab4-3279a2ada097', 'c9fc13ee-3c88-4155-b18e-f5d94ed1b6b4', 'ca36be67-8bf2-4874-95bb-2dcf6b203fa1', 'cb6fa5d1-a843-4750-b1b3-97a64f2547fe', 'cce2e1d3-0666-4723-ae3b-574f72cde02a', 'cdc3a323-9c87-4d60-81b7-49680c8aeb1c', 'ceb8b3e8-ba06-4740-8879-6b7fe181e244', 'd012877a-134c-4fa5-a013-58707de24589', 'd1d7749b-4248-4349-9fb4-2ea1ce4bd91f', 'd26e8b4d-e5e7-48ac-a51f-3dfd85d126b5', 'd31d4957-f95b-422c-8967-26f58c8e70f0', 'd56dae5b-f431-49aa-ae22-7896f9a64e5c', 'd63c6ebd-3641-4ca7-aea2-5e829b5df46a', 'dbcbe25b-30ed-4c78-acd0-04db4028121a', 'dd452df2-0e71-4a60-99dd-45db4c2bc6da', 'de38bdf7-d83a-4f7f-8880-64c2e1a536f8', 'deb68c2d-c376-46f9-84ad-96ddc37bf69d', 'dee3f958-2e79-4747-bad6-019cc3e0680f', 'df19fd54-3619-4858-898e-f623061cd20b', 'e0e635fa-68fd-492f-a157-1a84034778ce', 'e50cc1b0-91cf-413a-8c24-60b4dfc41bd3', 'e660b8e2-0ffb-4431-af21-13c232a2a482', 'e7294deb-c977-421a-8c8e-e773f245845a', 'e8abc9e1-4313-4e5e-9107-13503f68849e', 'eb5d63bc-23cd-468e-8fcc-bf98b2defde5', 'ec3e70a0-3467-4043-a153-9ddeb172f159', 'ecd355d8-d187-49c5-b6ac-0b4899856adc', 'ef812d8c-7438-4529-8361-23a273e027ad', 'efb0a0d5-c3b6-43e3-888a-3c822546814b', 'f015b7c7-69bc-40d3-b1cc-cea81d5872e3', 'f21e8f05-f792-4fa0-a239-de6dcd6942f2', 'f5b66852-b9e0-42e7-b6e6-cc5d34d37091', 'f5c0269e-32a4-4fc0-bcab-0b01567029ac', 'f6fc96ad-4f0f-46c3-b971-1d2c7d1f329f', 'fb15639e-b5f6-416b-856e-1de68c8af052')
        OR (
          NOT ((coalesce(name,'') ~* '(\mchild|children|\myouth\M|adolescen|juvenile|behavio|psychiatr|mental health|\mICF\M|\mIID\M|intellectual|developmental|group home|hospital|treatment center|crisis|substance|detox)' AND coalesce(name,'') !~* 'fountain of youth'))
          AND NOT (state_code <> 'CA' AND coalesce(name,'') ~* '(home health|home care|homecare)' AND NOT ((state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home') OR (state_code = 'WA' AND upper(btrim(coalesce(wa_facility_type,''))) = 'AFH')))
          AND NOT (coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))
          AND NOT (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) NOT IN ('AFH','RCF'))
          AND NOT (state_code = 'CO' AND btrim(license_type) = 'ALR/BISL')
          AND (
        (state_code = 'CA' AND (btrim(license_type) ILIKE 'RCFE%' OR btrim(license_type) ILIKE 'RESIDENTIAL CARE ELDERLY'))
        OR (state_code = 'CO' AND btrim(license_type) IN ('ALR ONLY','ALR/ACF'))
        OR (state_code = 'MN' AND btrim(license_type) IN ('AL','ALDC'))
        OR (state_code = 'IL' AND btrim(license_type) = 'ALE')
        OR (state_code = 'MO' AND btrim(coalesce(mo_level_of_care, license_type, '')) IN ('RCF','RCF*','ALF','ALF**'))
        OR (state_code = 'OR' AND btrim(license_type) = 'ALF')
        OR (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) IN ('AFH','RCF'))
        OR (state_code = 'PA' AND btrim(license_type) ILIKE 'ASSISTED LIVING%')
        OR (state_code = 'PA' AND btrim(license_type) = 'PERSONAL CARE HOMES')
        OR (state_code = 'UT' AND btrim(license_type) IN ('Assisted Living Facility - Type I','Assisted Living Facility - Type II'))
        OR (state_code = 'WA' AND (btrim(license_type) IN ('BH','ALF','BH/ALF') OR upper(btrim(coalesce(wa_facility_type,''))) IN ('ALF','BH','AFH')))
        OR (state_code = 'AZ' AND (upper(btrim(license_type)) IN ('ALC','ALH') OR btrim(license_type) IN ('Assisted Living Center','Assisted Living Home')))
      )
        )
      )
      and  EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)
      and  (case when beds is null then 'unknown'
               when beds <= 6 then 'xs'
               when beds <= 24 then 'small'
               when beds <= 60  then 'medium'
               when beds <= 100 then 'large'
               else 'xl' end) = v_bucket;
    if coalesce(v_fac.serves_memory_care, false) then
      select array_agg(id)
      into   v_mc_peers
      from   facilities
      where  state_code = v_fac.state_code
        and  publishable = true
        and  coalesce(serves_memory_care, false)
        and  (
          id IN ('017bc898-6424-4961-96e6-505384bd672c', '03d6baca-be71-4b24-a6f9-5fe7e45830d5', '042db8b3-c596-4840-9015-8ed2fb663f51', '09bb1887-833f-40a4-8e4e-2f01995ddb47', '0b4eae0c-65fa-4fba-b65f-5013441941d5', '0c732180-6b47-464e-b856-857d1f9b5627', '0f8729d2-539b-44c9-b5b9-88e801b7a8ba', '11db0c29-1035-42b1-850a-ce97c281f5e2', '1656cb3e-afde-47bc-af88-897a136b7745', '16dfccfa-a4ca-4eef-bb4e-2ebaf1206c5e', '173609c8-fa73-4b2b-a64a-f583953ea5f0', '1a621fe2-e030-486d-a08e-9fe8ea76b296', '1aa6322b-96c7-4814-9b8f-41d2afc67ab8', '1c9d9494-a1c4-454c-93aa-125997e994eb', '1df25cf7-bbd5-4bb8-8ff3-ccfcbad16f7a', '1e27c02c-7c39-4d95-9b3f-44f18d3abc6c', '221ce2ee-bdaf-46c2-8c34-a0c1bd653603', '2308b349-971c-4ddc-b35f-96d0ddd43fe4', '232f33b6-eb8a-4062-8eda-1f5021796e72', '25a55aca-a0fa-420e-86fb-bf5bda43f620', '25dfc440-9aa3-4476-8b94-c3f28299ed0a', '2ca49ffc-9aca-4c76-902a-e85a1ec87c59', '2ce11725-cae9-48bb-8915-d4501b2a96df', '2d497881-2a4b-4ec6-b084-1d37b49551e9', '2e301461-45a4-4190-a38b-54886ba4f8e5', '31d3092a-6819-47ab-9702-d9707153e722', '3457437a-31a3-42ff-aa06-8000feb48214', '355377e4-5203-4dc1-b959-8261f24908ef', '356073d0-0f52-4eae-9a50-f93ffd8cb0d1', '3675a895-7be9-49b9-b4f3-6175f8a375df', '36f93393-98c6-41be-92b3-2030b46c6559', '381f474b-cfad-474f-9259-49802dc9caf2', '3bac8bee-404b-459d-ae59-61838fe36413', '40451fab-3660-457f-a480-965e3abb5d7b', '41a41119-a373-4a5f-942c-d2309e91f23b', '42be16fc-d529-47a7-bdb8-6c60333ae94e', '435de07b-2dcb-4b3f-ac37-e465a34614ec', '435eb3ae-a49f-40a2-a713-d84b3d15ca3d', '46701966-08b0-4f84-9278-c36edc0e3c31', '46dbf8fb-714b-457b-ba00-e6e4640126c3', '482232cd-326c-48e0-961e-9b5a260b55eb', '48c5abb9-4691-4e29-a984-d40500f239cf', '4a1fd5bc-57f0-48aa-a36a-665a0d8f8293', '4acfa3ef-b4ce-480d-b833-63fa5fcd8191', '4cd910e6-bd54-4fb7-9836-bddb5b167751', '4eda7a81-66e1-4180-8c84-6cbaf89b2f43', '4f1198c5-794c-408f-a77f-b75327bc48d1', '51b467b1-507b-4388-a8be-82c02ea3ddff', '53172d35-c64e-46b6-80e0-252bf1f7ed37', '53993b70-dafb-4ec2-bed4-f25db96766ad', '53c4fd49-7394-48c7-b250-b6d198ebb460', '5468dae7-c27a-4e37-a256-814971b0d5a6', '55fd956c-948e-43d9-abe3-d5112547abf8', '5aeafdf3-ae24-4504-bcc0-99df9d02aa04', '5f26968e-4043-4fda-a5a7-a021b5c6b1dc', '602c3a6e-3905-49d1-bc78-ae1c2288d505', '607023ab-851a-4124-a01f-19dce132b5a6', '637ca1ec-ea83-4819-ba0d-da9f2abdf42c', '66c9c65e-3fc6-418d-b602-720ce4fc2353', '68df34ab-6cc2-4362-a6cf-a5f397e76da9', '6d6aa968-e9c7-4b4d-bfa1-353a6a680b89', '6fc8b178-8ac0-4859-bc8b-b66febebbbc6', '70029651-1edd-49a4-a663-bdd67767d64a', '70a273fd-50b4-407e-9e9c-6b9d3bcdae8d', '727b6728-1f6f-476b-a6df-210a690ab866', '767ab40c-2b31-4223-a8da-2217191159ef', '76b7fa61-f5b6-4150-b3d5-a2b95091c6ae', '77892d62-41e4-4b07-b991-3892123ffadd', '7910d0d1-0da0-4043-acf3-3027f0da5e14', '798309c4-2675-4007-b519-9d7d944320c1', '7b82f233-540c-488a-b5c6-5129788e68a5', '7dcb3613-0777-4168-881b-c2b2f9ab992b', '7eadd4f7-b574-4a95-b334-37d9d4775a8e', '8004a166-d334-428a-be00-d675f695dad6', '80f4dbce-feeb-4290-beba-785f6353ca77', '81e1740d-9f31-4fd5-9b6b-f118eb045c00', '8243982f-0f63-4207-b50e-e6871cff9783', '83c76d2d-3a12-4979-aa90-94cb820d88b2', '85341e79-bd86-404c-a679-da35bb6e50c5', '860e1c84-1b6c-4aea-9e2d-daf4296fd7b0', '86893ae9-4e9f-4d59-a13d-c88cb19d16b3', '8c1df6c5-17c8-4e3a-a5a4-447172bf9f99', '958307ad-576e-4e77-83f2-7cbed7b00ac5', '961ac6a6-fa05-4dcf-b324-4b6462194b30', '97623d12-fd39-4d50-b21f-39641d47dffe', '9c2568a4-8598-4519-a91c-82d17c8a7692', '9c91ca00-7b48-41a2-bbfc-3e3817a9bf9f', '9cf9ad11-9bc2-475c-b576-d910f5316d0f', '9d53bdea-1c59-4d14-8312-605ef66a2272', '9eb9495c-f3bd-4711-a848-f9460eeea46c', 'a57105e8-878a-42b7-a83f-31c01155d093', 'a65bdc01-2b18-44fb-988f-767aa8d264fb', 'a951abd3-c23f-42dd-a288-cc75d4e24106', 'ad84858f-d4e0-4131-a9eb-34b87aee8bf4', 'ada7cb12-089e-40a1-88bb-df2cc5325036', 'b00ca9cd-e1d7-4996-9242-60ef4284cca8', 'b1d55cce-8b6a-48a5-afa1-5714dc2be1d7', 'b245a438-df74-48f9-af0e-456beb00c50b', 'b3669b47-9fbd-42ac-a11e-c0023ae2c189', 'b5f5806b-4b33-4ee2-8021-3b3cb7e22cba', 'bbb7f2f1-5fc9-4fca-9668-e5552f95ba64', 'bbd91f89-3fd5-441d-b909-52b05312e45e', 'bc0cd981-e331-44ac-9667-d0e12edcd59a', 'bf6db5eb-f940-40a9-acac-f0bf6de713bc', 'c0290372-543d-4702-8557-0e6c9b87d276', 'c1e78b53-599f-4176-995e-a3204ca62a00', 'c24e17a8-883e-474b-8a4c-63339625e83e', 'c28707ef-fba7-47d1-98aa-ac6156f8e760', 'c5781a7a-8d0f-40fa-abbd-7d29862e39e8', 'c75509d1-5a29-469e-9cc7-cb19527f151b', 'c944ecfc-47fb-442c-bab4-3279a2ada097', 'c9fc13ee-3c88-4155-b18e-f5d94ed1b6b4', 'ca36be67-8bf2-4874-95bb-2dcf6b203fa1', 'cb6fa5d1-a843-4750-b1b3-97a64f2547fe', 'cce2e1d3-0666-4723-ae3b-574f72cde02a', 'cdc3a323-9c87-4d60-81b7-49680c8aeb1c', 'ceb8b3e8-ba06-4740-8879-6b7fe181e244', 'd012877a-134c-4fa5-a013-58707de24589', 'd1d7749b-4248-4349-9fb4-2ea1ce4bd91f', 'd26e8b4d-e5e7-48ac-a51f-3dfd85d126b5', 'd31d4957-f95b-422c-8967-26f58c8e70f0', 'd56dae5b-f431-49aa-ae22-7896f9a64e5c', 'd63c6ebd-3641-4ca7-aea2-5e829b5df46a', 'dbcbe25b-30ed-4c78-acd0-04db4028121a', 'dd452df2-0e71-4a60-99dd-45db4c2bc6da', 'de38bdf7-d83a-4f7f-8880-64c2e1a536f8', 'deb68c2d-c376-46f9-84ad-96ddc37bf69d', 'dee3f958-2e79-4747-bad6-019cc3e0680f', 'df19fd54-3619-4858-898e-f623061cd20b', 'e0e635fa-68fd-492f-a157-1a84034778ce', 'e50cc1b0-91cf-413a-8c24-60b4dfc41bd3', 'e660b8e2-0ffb-4431-af21-13c232a2a482', 'e7294deb-c977-421a-8c8e-e773f245845a', 'e8abc9e1-4313-4e5e-9107-13503f68849e', 'eb5d63bc-23cd-468e-8fcc-bf98b2defde5', 'ec3e70a0-3467-4043-a153-9ddeb172f159', 'ecd355d8-d187-49c5-b6ac-0b4899856adc', 'ef812d8c-7438-4529-8361-23a273e027ad', 'efb0a0d5-c3b6-43e3-888a-3c822546814b', 'f015b7c7-69bc-40d3-b1cc-cea81d5872e3', 'f21e8f05-f792-4fa0-a239-de6dcd6942f2', 'f5b66852-b9e0-42e7-b6e6-cc5d34d37091', 'f5c0269e-32a4-4fc0-bcab-0b01567029ac', 'f6fc96ad-4f0f-46c3-b971-1d2c7d1f329f', 'fb15639e-b5f6-416b-856e-1de68c8af052')
          OR (
            NOT ((coalesce(name,'') ~* '(\mchild|children|\myouth\M|adolescen|juvenile|behavio|psychiatr|mental health|\mICF\M|\mIID\M|intellectual|developmental|group home|hospital|treatment center|crisis|substance|detox)' AND coalesce(name,'') !~* 'fountain of youth'))
            AND NOT (state_code <> 'CA' AND coalesce(name,'') ~* '(home health|home care|homecare)' AND NOT ((state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home') OR (state_code = 'WA' AND upper(btrim(coalesce(wa_facility_type,''))) = 'AFH')))
            AND NOT (coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))
            AND NOT (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) NOT IN ('AFH','RCF'))
            AND NOT (state_code = 'CO' AND btrim(license_type) = 'ALR/BISL')
            AND (
        (state_code = 'CA' AND (btrim(license_type) ILIKE 'RCFE%' OR btrim(license_type) ILIKE 'RESIDENTIAL CARE ELDERLY'))
        OR (state_code = 'CO' AND btrim(license_type) IN ('ALR ONLY','ALR/ACF'))
        OR (state_code = 'MN' AND btrim(license_type) IN ('AL','ALDC'))
        OR (state_code = 'IL' AND btrim(license_type) = 'ALE')
        OR (state_code = 'MO' AND btrim(coalesce(mo_level_of_care, license_type, '')) IN ('RCF','RCF*','ALF','ALF**'))
        OR (state_code = 'OR' AND btrim(license_type) = 'ALF')
        OR (state_code = 'OR' AND btrim(license_type) IN ('AFH','RCF') AND upper(btrim(coalesce(or_facility_type,''))) IN ('AFH','RCF'))
        OR (state_code = 'PA' AND btrim(license_type) ILIKE 'ASSISTED LIVING%')
        OR (state_code = 'PA' AND btrim(license_type) = 'PERSONAL CARE HOMES')
        OR (state_code = 'UT' AND btrim(license_type) IN ('Assisted Living Facility - Type I','Assisted Living Facility - Type II'))
        OR (state_code = 'WA' AND (btrim(license_type) IN ('BH','ALF','BH/ALF') OR upper(btrim(coalesce(wa_facility_type,''))) IN ('ALF','BH','AFH')))
        OR (state_code = 'AZ' AND (upper(btrim(license_type)) IN ('ALC','ALH') OR btrim(license_type) IN ('Assisted Living Center','Assisted Living Home')))
      )
          )
        )
        and  EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)
      and  (case when beds is null then 'unknown'
               when beds <= 6 then 'xs'
               when beds <= 24 then 'small'
               when beds <= 60  then 'medium'
               when beds <= 100 then 'large'
               else 'xl' end) = v_bucket;
      v_mc_n := coalesce(array_length(v_mc_peers, 1), 0);
    end if;
  end if;

  v_peer_n := coalesce(array_length(v_peers, 1), 0);
  v_overall_n := v_peer_n;
  v_fallback := 0;

  v_peer_def := coalesce(v_fac.state_code, '?')
    || ' / ' || v_bucket || ' beds / ' || case when v_nursing then 'nursing' else 'licensed' end;

  -- N, medians, and percentiles use v_peers. An empty inspection file is
  -- already out of that array, in this block and in the memory-care copy.
  -- ── 2. Metrics + percentiles ───────────────────────────
  select exists(
    select 1 from inspections
    where  facility_id      = p_facility_id
      and  inspection_date >= v_since36
  ) into v_has_insp;

  with
  eff_beds as (
    select id,
           greatest(coalesce(beds, 1), 1)::numeric as b
    from   facilities
    where  id = any(v_peers)
  ),
  window_defs as (
    select i.facility_id,
           i.id           as inspection_id,
           i.inspection_date,
           d.code,
           coalesce(
             d.severity,
             case
               when d.immediate_jeopardy  then 4
               when d.class = 'Type A'    then 3
               when d.class = 'Type B'    then 2
               else 1
             end
           )              as eff_sev
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id     = any(v_peers)
      and  i.inspection_date >= v_since36
      and  (
        d.code is null
        or btrim(d.code) = ''
        or not (
          upper(btrim(d.code)) ~ '^[A-Z]0000$'
          or upper(btrim(d.code)) in ('C0010', 'M9999')
        )
      )
  ),
  repeat_reg_counts as (
    select facility_id, code
    from   window_defs
    where  code is not null
    group  by facility_id, code
    having count(distinct inspection_id) >= 3
  ),
  insp_counts as (
    -- All visits in the 36-month window, including complaint
    -- investigations, so the frequency denominator matches the citation
    -- numerator. A facility with ic.n = NULL/0 gets freq_raw = NULL
    -- (not 0) so a missing denominator is not treated as a zero rate.
    select facility_id,
           count(*)::numeric as n
    from   inspections
    where  facility_id     = any(v_peers)
      and  inspection_date >= v_since36
    group  by facility_id
  ),
  sev_aggs as (
    select wd.facility_id,
           sum(case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end)::numeric  as total_wt,
           count(*)::numeric                                                                       as def_n,
           sum(case when exists(
                 select 1 from repeat_reg_counts rrc
                 where  rrc.facility_id = wd.facility_id
                   and  rrc.code        = wd.code
               ) then 1 else 0 end)::numeric                                                      as repeat_n,
           sum(case when wd.inspection_date >= v_since12
                    then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                    else 0 end)::numeric                                                           as wt_12,
           sum(case when wd.inspection_date <  v_since12
                    then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                    else 0 end)::numeric                                                           as wt_prior
    from   window_defs wd
    group  by wd.facility_id
  ),
  raw_metrics as (
    select eb.id,
           coalesce(sa.total_wt, 0) / eb.b                                    as sev_raw,
           case when coalesce(sa.def_n, 0) > 0
                then sa.repeat_n / sa.def_n else 0 end                         as rep_raw,
           -- NULL instead of 0 when no visits exist in the 36-month window.
           -- A zero would hide a missing denominator.
           case when coalesce(ic.n, 0) > 0
                then coalesce(sa.def_n, 0) / ic.n else null end                as freq_raw,
           (coalesce(sa.wt_12, 0) - coalesce(sa.wt_prior, 0)) / eb.b          as traj_raw
    from   eff_beds eb
    left join sev_aggs    sa on sa.facility_id = eb.id
    left join insp_counts ic on ic.facility_id = eb.id
  ),
  peer_medians as (
    select percentile_cont(0.5) within group (order by sev_raw)                              as sev_med,
           percentile_cont(0.5) within group (order by rep_raw)                              as rep_med,
           -- Exclude NULL freq_raw so the peer median is computed only over
           -- facilities that have at least one visit in the 36-month window.
           percentile_cont(0.5) within group (order by freq_raw) filter (where freq_raw is not null) as freq_med,
           percentile_cont(0.5) within group (order by traj_raw)                             as traj_med
    from   raw_metrics
  ),
  ranked as (
    -- Null when fewer than 2 peers have a value, or every peer with a
    -- value has the same value. Otherwise (1 - percent_rank()) * 100,
    -- lower raw value = better. Frequency orders only peers with a value.
    select id, sev_raw, rep_raw, freq_raw, traj_raw,
           case when count(sev_raw) over () < 2
                  or min(sev_raw) over () = max(sev_raw) over ()
                  or sev_raw is null
                then null
                else round((1 - percent_rank() over (order by sev_raw)) * 100)::int
           end as sev_pct,
           case when count(rep_raw) over () < 2
                  or min(rep_raw) over () = max(rep_raw) over ()
                  or rep_raw is null
                then null
                else round((1 - percent_rank() over (order by rep_raw)) * 100)::int
           end as rep_pct,
           case when count(freq_raw) over () < 2
                  or min(freq_raw) over () = max(freq_raw) over ()
                  or freq_raw is null
                then null
                else round((1 - percent_rank() over (partition by (freq_raw is null) order by freq_raw)) * 100)::int
           end as freq_pct,
           case when count(traj_raw) over () < 2
                  or min(traj_raw) over () = max(traj_raw) over ()
                  or traj_raw is null
                then null
                else round((1 - percent_rank() over (order by traj_raw)) * 100)::int
           end as traj_pct
    from   raw_metrics
  )
  select r.sev_raw, r.rep_raw, r.freq_raw, r.traj_raw,
         r.sev_pct, r.rep_pct, r.freq_pct, r.traj_pct,
         pm.sev_med, pm.rep_med, pm.freq_med, pm.traj_med
  into   v_sev_val, v_rep_val, v_freq_val, v_traj_val,
         v_sev_pct, v_rep_pct, v_freq_pct, v_traj_pct,
         v_sev_med, v_rep_med, v_freq_med, v_traj_med
  from   ranked       r
  cross join peer_medians pm
  where  r.id = p_facility_id;

  -- Findings with no class and no severity are not a severity of 1.
  -- Half or more uncoded in this peer group means the rank is not real.
  select count(*)::int,
         count(*) filter (
           where d.severity is null
             and d.class is null
             and not coalesce(d.immediate_jeopardy, false)
         )::int
  into v_window_n, v_uncoded_n
  from deficiencies d
  join inspections i on i.id = d.inspection_id
  where i.facility_id = any(v_peers)
    and i.inspection_date >= v_since36
    and (
      d.code is null
      or btrim(d.code) = ''
      or not (
        upper(btrim(d.code)) ~ '^[A-Z]0000$'
        or upper(btrim(d.code)) in ('C0010', 'M9999')
      )
    );

  if v_window_n > 0 and v_uncoded_n * 2 >= v_window_n then
    v_severity_measured := false;
    v_sev_pct := null;
  end if;

  -- ── 3. Grade ──────────────────────────────────────────
  -- Severity is still required. The composite is the plain average of
  -- whichever of severity, repeat, and frequency are non-null.
  if v_sev_pct is not null and v_has_insp then
    v_composite := (
      select round(avg(x))::int
      from unnest(array[v_sev_pct, v_rep_pct, v_freq_pct]) as t(x)
      where x is not null
    );
    v_letter := case
      when v_composite >= 90 then 'A'
      when v_composite >= 80 then 'A−'
      when v_composite >= 70 then 'B'
      when v_composite >= 60 then 'B−'
      when v_composite >= 50 then 'C'
      when v_composite >= 40 then 'C−'
      when v_composite >= 30 then 'D'
      else 'F'
    end;
  end if;

  v_overall_metrics := jsonb_build_object(
    'severity',   jsonb_build_object(
                    'value',       round(v_sev_val::numeric, 4),
                    'percentile',  v_sev_pct,
                    'peer_median', round(v_sev_med::numeric, 4)),
    'repeats',    jsonb_build_object(
                    'value',       round(v_rep_val::numeric, 4),
                    'percentile',  v_rep_pct,
                    'peer_median', round(v_rep_med::numeric, 4)),
    'frequency',  jsonb_build_object(
                    'value',       v_freq_val,
                    'percentile',  v_freq_pct,
                    'peer_median', v_freq_med),
    'trajectory', jsonb_build_object(
                    'value',       round(v_traj_val::numeric, 4),
                    'percentile',  v_traj_pct,
                    'peer_median', round(v_traj_med::numeric, 4))
  );
  v_overall_grade := case
    when v_letter is not null then jsonb_build_object(
      'letter', v_letter,
      'composite_percentile', v_composite)
    else null
  end;
  v_overall_measured := v_severity_measured;
  v_saved_peers := v_peers;

  if v_mc_n > 0 then
    v_peers := v_mc_peers;
    v_peer_n := v_mc_n;
    v_severity_measured := true;
    v_letter := null;
    v_composite := null;

    -- ── 2. Metrics + percentiles ───────────────────────────
    select exists(
      select 1 from inspections
      where  facility_id      = p_facility_id
        and  inspection_date >= v_since36
    ) into v_has_insp;

    with
    eff_beds as (
      select id,
             greatest(coalesce(beds, 1), 1)::numeric as b
      from   facilities
      where  id = any(v_peers)
    ),
    window_defs as (
      select i.facility_id,
             i.id           as inspection_id,
             i.inspection_date,
             d.code,
             coalesce(
               d.severity,
               case
                 when d.immediate_jeopardy  then 4
                 when d.class = 'Type A'    then 3
                 when d.class = 'Type B'    then 2
                 else 1
               end
             )              as eff_sev
      from   deficiencies d
      join   inspections  i on i.id = d.inspection_id
      where  i.facility_id     = any(v_peers)
        and  i.inspection_date >= v_since36
        and  (
          d.code is null
          or btrim(d.code) = ''
          or not (
            upper(btrim(d.code)) ~ '^[A-Z]0000$'
            or upper(btrim(d.code)) in ('C0010', 'M9999')
          )
        )
    ),
    repeat_reg_counts as (
      select facility_id, code
      from   window_defs
      where  code is not null
      group  by facility_id, code
      having count(distinct inspection_id) >= 3
    ),
    insp_counts as (
      -- All visits in the 36-month window, including complaint
      -- investigations, so the frequency denominator matches the citation
      -- numerator. A facility with ic.n = NULL/0 gets freq_raw = NULL
      -- (not 0) so a missing denominator is not treated as a zero rate.
      select facility_id,
             count(*)::numeric as n
      from   inspections
      where  facility_id     = any(v_peers)
        and  inspection_date >= v_since36
      group  by facility_id
    ),
    sev_aggs as (
      select wd.facility_id,
             sum(case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end)::numeric  as total_wt,
             count(*)::numeric                                                                       as def_n,
             sum(case when exists(
                   select 1 from repeat_reg_counts rrc
                   where  rrc.facility_id = wd.facility_id
                     and  rrc.code        = wd.code
                 ) then 1 else 0 end)::numeric                                                      as repeat_n,
             sum(case when wd.inspection_date >= v_since12
                      then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                      else 0 end)::numeric                                                           as wt_12,
             sum(case when wd.inspection_date <  v_since12
                      then case wd.eff_sev when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
                      else 0 end)::numeric                                                           as wt_prior
      from   window_defs wd
      group  by wd.facility_id
    ),
    raw_metrics as (
      select eb.id,
             coalesce(sa.total_wt, 0) / eb.b                                    as sev_raw,
             case when coalesce(sa.def_n, 0) > 0
                  then sa.repeat_n / sa.def_n else 0 end                         as rep_raw,
             -- NULL instead of 0 when no visits exist in the 36-month window.
             -- A zero would hide a missing denominator.
             case when coalesce(ic.n, 0) > 0
                  then coalesce(sa.def_n, 0) / ic.n else null end                as freq_raw,
             (coalesce(sa.wt_12, 0) - coalesce(sa.wt_prior, 0)) / eb.b          as traj_raw
      from   eff_beds eb
      left join sev_aggs    sa on sa.facility_id = eb.id
      left join insp_counts ic on ic.facility_id = eb.id
    ),
    peer_medians as (
      select percentile_cont(0.5) within group (order by sev_raw)                              as sev_med,
             percentile_cont(0.5) within group (order by rep_raw)                              as rep_med,
             -- Exclude NULL freq_raw so the peer median is computed only over
             -- facilities that have at least one visit in the 36-month window.
             percentile_cont(0.5) within group (order by freq_raw) filter (where freq_raw is not null) as freq_med,
             percentile_cont(0.5) within group (order by traj_raw)                             as traj_med
      from   raw_metrics
    ),
    ranked as (
      -- Null when fewer than 2 peers have a value, or every peer with a
      -- value has the same value. Otherwise (1 - percent_rank()) * 100,
      -- lower raw value = better. Frequency orders only peers with a value.
      select id, sev_raw, rep_raw, freq_raw, traj_raw,
             case when count(sev_raw) over () < 2
                    or min(sev_raw) over () = max(sev_raw) over ()
                    or sev_raw is null
                  then null
                  else round((1 - percent_rank() over (order by sev_raw)) * 100)::int
             end as sev_pct,
             case when count(rep_raw) over () < 2
                    or min(rep_raw) over () = max(rep_raw) over ()
                    or rep_raw is null
                  then null
                  else round((1 - percent_rank() over (order by rep_raw)) * 100)::int
             end as rep_pct,
             case when count(freq_raw) over () < 2
                    or min(freq_raw) over () = max(freq_raw) over ()
                    or freq_raw is null
                  then null
                  else round((1 - percent_rank() over (partition by (freq_raw is null) order by freq_raw)) * 100)::int
             end as freq_pct,
             case when count(traj_raw) over () < 2
                    or min(traj_raw) over () = max(traj_raw) over ()
                    or traj_raw is null
                  then null
                  else round((1 - percent_rank() over (order by traj_raw)) * 100)::int
             end as traj_pct
      from   raw_metrics
    )
    select r.sev_raw, r.rep_raw, r.freq_raw, r.traj_raw,
           r.sev_pct, r.rep_pct, r.freq_pct, r.traj_pct,
           pm.sev_med, pm.rep_med, pm.freq_med, pm.traj_med
    into   v_sev_val, v_rep_val, v_freq_val, v_traj_val,
           v_sev_pct, v_rep_pct, v_freq_pct, v_traj_pct,
           v_sev_med, v_rep_med, v_freq_med, v_traj_med
    from   ranked       r
    cross join peer_medians pm
    where  r.id = p_facility_id;

    -- Findings with no class and no severity are not a severity of 1.
    -- Half or more uncoded in this peer group means the rank is not real.
    select count(*)::int,
           count(*) filter (
             where d.severity is null
               and d.class is null
               and not coalesce(d.immediate_jeopardy, false)
           )::int
    into v_window_n, v_uncoded_n
    from deficiencies d
    join inspections i on i.id = d.inspection_id
    where i.facility_id = any(v_peers)
      and i.inspection_date >= v_since36
      and (
        d.code is null
        or btrim(d.code) = ''
        or not (
          upper(btrim(d.code)) ~ '^[A-Z]0000$'
          or upper(btrim(d.code)) in ('C0010', 'M9999')
        )
      );

    if v_window_n > 0 and v_uncoded_n * 2 >= v_window_n then
      v_severity_measured := false;
      v_sev_pct := null;
    end if;

    -- ── 3. Grade ──────────────────────────────────────────
    -- Severity is still required. The composite is the plain average of
    -- whichever of severity, repeat, and frequency are non-null.
    if v_sev_pct is not null and v_has_insp then
      v_composite := (
        select round(avg(x))::int
        from unnest(array[v_sev_pct, v_rep_pct, v_freq_pct]) as t(x)
        where x is not null
      );
      v_letter := case
        when v_composite >= 90 then 'A'
        when v_composite >= 80 then 'A−'
        when v_composite >= 70 then 'B'
        when v_composite >= 60 then 'B−'
        when v_composite >= 50 then 'C'
        when v_composite >= 40 then 'C−'
        when v_composite >= 30 then 'D'
        else 'F'
      end;
    end if;

    v_mc_metrics := jsonb_build_object(
      'severity',   jsonb_build_object(
                      'value',       round(v_sev_val::numeric, 4),
                      'percentile',  v_sev_pct,
                      'peer_median', round(v_sev_med::numeric, 4)),
      'repeats',    jsonb_build_object(
                      'value',       round(v_rep_val::numeric, 4),
                      'percentile',  v_rep_pct,
                      'peer_median', round(v_rep_med::numeric, 4)),
      'frequency',  jsonb_build_object(
                      'value',       v_freq_val,
                      'percentile',  v_freq_pct,
                      'peer_median', v_freq_med),
      'trajectory', jsonb_build_object(
                      'value',       round(v_traj_val::numeric, 4),
                      'percentile',  v_traj_pct,
                      'peer_median', round(v_traj_med::numeric, 4))
    );
    v_mc_grade := case
      when v_letter is not null then jsonb_build_object(
        'letter', v_letter,
        'composite_percentile', v_composite)
      else null
    end;
    v_mc_measured := v_severity_measured;
  end if;

  v_peers := v_saved_peers;
  v_peer_n := v_overall_n;

  -- ── 4. Trajectory series (24 months) ─────────────────
  select jsonb_agg(
    jsonb_build_object(
      'month',             to_char(m.ms, 'YYYY-MM'),
      'facility_score',    coalesce(fac_m.score, 0),
      'peer_median_score', coalesce(peer_m.med,  0)
    ) order by m.ms
  )
  into   v_traj_json
  from (
    select generate_series(
      date_trunc('month', current_date - interval '23 months'),
      date_trunc('month', current_date),
      interval '1 month'
    )::date as ms
  ) m
  left join lateral (
    select coalesce(sum(
      case coalesce(d.severity,
                    case when d.immediate_jeopardy then 4
                         when d.class = 'Type A'   then 3
                         when d.class = 'Type B'   then 2
                         else 1 end)
        when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
    ), 0) as score
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id = p_facility_id
      and  date_trunc('month', i.inspection_date)::date = m.ms
  ) fac_m on true
  left join lateral (
    select percentile_cont(0.5) within group (order by ps.s) as med
    from (
      select i2.facility_id,
             coalesce(sum(
               case coalesce(d2.severity,
                             case when d2.immediate_jeopardy then 4
                                  when d2.class = 'Type A'   then 3
                                  when d2.class = 'Type B'   then 2
                                  else 1 end)
                 when 1 then 1 when 2 then 3 when 3 then 10 else 25 end
             ), 0) as s
      from   inspections  i2
      left join deficiencies d2 on d2.inspection_id = i2.id
      where  i2.facility_id     = any(v_peers)
        and  date_trunc('month', i2.inspection_date)::date = m.ms
      group  by i2.facility_id
    ) ps
  ) peer_m on true;

  -- ── 5. Heatmap (4×3 grid) ─────────────────────────────
  select jsonb_agg(
    jsonb_build_object(
      'severity', h.eff_sev,
      'scope',    h.eff_scope,
      'count',    h.cnt,
      'tags',     h.tags
    )
  )
  into   v_heat_json
  from (
    select
      coalesce(d.severity,
               case when d.immediate_jeopardy then 4
                    when d.class = 'Type A'   then 3
                    when d.class = 'Type B'   then 2
                    else 1 end)                         as eff_sev,
      coalesce(d.scope, 'isolated')                     as eff_scope,
      count(*)                                          as cnt,
      jsonb_agg(
        distinct coalesce(nullif(d.ftag, ''), nullif(d.code, ''))
        order by coalesce(nullif(d.ftag, ''), nullif(d.code, ''))
      ) filter (
        where coalesce(nullif(d.ftag, ''), nullif(d.code, '')) is not null
      )                                                 as tags
    from   deficiencies d
    join   inspections  i on i.id = d.inspection_id
    where  i.facility_id     = p_facility_id
      and  i.inspection_date >= v_since36
    group  by eff_sev, eff_scope
  ) h
  where h.eff_sev   between 1 and 4
    and h.eff_scope in ('isolated', 'pattern', 'widespread');

  -- ── 6. Pull quote (most severe, most recent) ──────────
  select jsonb_build_object(
    'date', i.inspection_date::text,
    'tag',  coalesce(nullif(d.ftag, ''), nullif(d.code, '')),
    'text', d.inspector_narrative
  )
  into   v_quote_json
  from   deficiencies d
  join   inspections  i on i.id = d.inspection_id
  where  i.facility_id     = p_facility_id
    and  i.inspection_date >= v_since36
    and  d.inspector_narrative is not null
    and  d.inspector_narrative <> ''
  order  by
    coalesce(d.severity,
             case when d.immediate_jeopardy then 4
                  when d.class = 'Type A'   then 3
                  when d.class = 'Type B'   then 2
                  else 1 end) desc,
    i.inspection_date desc
  limit  1;

  -- ── 7. Assemble + return ───────────────────────────────
  return jsonb_build_object(
    'facility', jsonb_build_object(
      'id',           v_fac.id,
      'name',         v_fac.name,
      'beds',         v_fac.beds,
      'state_code',   v_fac.state_code,
      'license_type', v_fac.license_type
    ),
    'peer_set', jsonb_build_object(
      'definition',    v_peer_def,
      'n',             v_overall_n,
      'fallback_level', 0,
      'layer',         case when v_nursing then 'nursing' else 'overall' end
    ),
    'metrics', v_overall_metrics,
    'grade', v_overall_grade,
    'has_inspections',  v_has_insp,
    'severity_measured', v_overall_measured,
    'memory_care_peer_set', case
      when v_mc_n > 0 then jsonb_build_object(
        'definition', coalesce(v_fac.state_code, '?') || ' / ' || v_bucket || ' beds / memory-care',
        'n', v_mc_n,
        'fallback_level', 0,
        'layer', 'memory-care'
      )
      else null
    end,
    'memory_care_metrics', v_mc_metrics,
    'memory_care_severity_measured', case when v_mc_n > 0 then to_jsonb(v_mc_measured) else null end,
    'trajectory_series', coalesce(v_traj_json, '[]'::jsonb),
    'heatmap',           coalesce(v_heat_json, '[]'::jsonb),
    'pull_quote',        v_quote_json
  );
end;
$function$;

comment on function public.facility_snapshot(uuid) is
  'Quality snapshot for a facility page. Severity percentile is null when half or more of the peer group''s findings in 36 months have no severity, no class, and no immediate-jeopardy flag. The letter grade stays null in that case. severity_measured is false then. Frequency divides citations in the 36-month window by every visit in that window, including complaint investigations, and stays null when there is no visit. Trajectory still counts findings. Header rows (one letter and 0000), C0010, and M9999 are left out of the 36-month metrics and the uncoded share. A null or blank code still counts. Corrected citations in the 36-month window still count.';

comment on function public.facility_snapshot(uuid) is
  'Quality snapshot with elder-care and nursing layers in the same state and bed-size group. Bed bands are unknown (beds not reported), xs (<= 6), small (7-24), medium (25-60), large (61-100), and xl (101+). beds IS NULL is never grouped with <= 6. Frequency uses every visit in the 36-month window, including complaint investigations. A nursing home is compared only with nursing homes. Elder-care overall excludes nursing homes. memory_care_peer_set is present only for an elder-care home with serves_memory_care true. DRAFT: not applied until Blake runs this migration, then facility_snapshot_store must be refreshed.';
