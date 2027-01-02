# WA stored-row banner dry run, 2027-01-02

This is a read-only comparison. Nothing was written to Supabase.

## Method

- `scrapers/compliance_flags_run.py --dry-run` cannot run here. It opens Postgres in `get_conn()` before the dry-run branch, and both `DATABASE_URL` and `POSTGRES_URL` are unset. This comparison used read-only SQL on project `fwvrupjgwvvzqiutwwdg` and the same classifier the runner calls.
- Stored rows: `public.facility_compliance_flags` joined to Washington facilities. 1330 rows, 862 adult family homes and 468 assisted living facilities.
- Letters: current DSHS forms pages and PDFs, read on 2027-01-02. Adult family homes used the existing letter cache. Assisted living homes were fetched from `BHForms.aspx`. Fire inspections and other files were not downloaded, because the classifier does not read them.
- As-of date: the `As of` date already stored on that banner, so a new run date alone does not count as a banner change. A row with no banner used its `checked_at` date.
- Before: the stored banner and tier. After: this branch, on the current letter text.
- Main was also run on the same letter text, so a stored difference that main already produces is marked as letter drift, not as a change from this branch.
- The 84 pre-existing tier gaps against `flags_latest` are out of scope and were not changed.

## Counts

- Homes compared: 1330
- Banner text changes, stored to branch: 304
- Of those, branch banner differs from main on the same letters: 259
- Tier changes, stored to branch: 32
- Of those, branch tier differs from main on the same letters: 1
- Approved rows that the write path would reset to pending: 1
- Approved rows whose banner text would change while review stays approved: 3
- Stored flags whose current DSHS forms page listed no documents: 13

## Write path

`review_status_for` in `scrapers/compliance_flags_run.py` returns pending when the new tier is 1 and the stored docs changed. `save_flag` then writes that status. For an adult family home, the same function sets `publishable` false when a Tier 1 flag is not approved. A docs change on an approved Tier 1 home therefore returns the banner to pending and can unpublish the home on the next write. Re-approval is Blake's call. This run did not write.

## Approved rows

- RESET TO PENDING: `b4104605-cfc4-4d7c-a606-86032a79702f` license 756400 Beacons of Hope Adult Family Home LLC. Stored approved Tier 1, publishable True. Docs change: True. Next review status: pending.
  - Before: Washington DSHS revoked the license on 2026-09-15, issued a Stop Placement order on 2026-05-29, and mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Cont%20SP%20CD%2074545%205%2018%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
  - After: Washington DSHS revoked the license on 2026-09-15. Washington DSHS issued a Stop Placement order on 2026-09-15. Washington DSHS mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- BANNER TEXT ONLY, review stays approved: `657f7b85-9579-4600-8702-21bb4a0f7aca` license 757168 Bakhita Adult Family Home LLC. Docs unchanged. Next review status: approved.
  - Before: Washington DSHS revoked the license on 2025-08-01, and issued a Stop Placement order on 2025-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757168/enforcement%20letters/2025/Kinyanjui%20Bakhita%20Adult%20Family%20Home%20LLC%20%20757168%20Rev%20and%20Cont%20SP%20CD%2061901%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
  - After: Washington DSHS revoked the license on 2025-08-01. Washington DSHS issued a Stop Placement order on 2025-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757168/enforcement%20letters/2025/Kinyanjui%20Bakhita%20Adult%20Family%20Home%20LLC%20%20757168%20Rev%20and%20Cont%20SP%20CD%2061901%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- BANNER TEXT ONLY, review stays approved: `9c6f892e-345c-4b5c-931d-9fcf46869bd4` license 755407 Avian Adult Family Home E. Docs unchanged. Next review status: approved.
  - Before: Washington DSHS revoked the license on 2025-01-07, and issued a Stop Placement order on 2025-01-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755407/enforcement%20letters/2025/Ndiritu%20-%20Avian%20Adult%20Family%20Home%20E%20755407%20Rev%20and%20SP%20CD%2049404%20-%2012%2031%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
  - After: Washington DSHS revoked the license on 2025-01-07. Washington DSHS issued a Stop Placement order on 2025-01-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755407/enforcement%20letters/2025/Ndiritu%20-%20Avian%20Adult%20Family%20Home%20E%20755407%20Rev%20and%20SP%20CD%2049404%20-%2012%2031%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- BANNER TEXT ONLY, review stays approved: `b6f9c257-d56f-48da-b69b-d2dfccf41b59` license 756604 Angelic Adult Care LLC. Docs unchanged. Next review status: approved.
  - Before: Washington DSHS revoked the license on 2026-02-24, issued a Stop Placement order on 2026-02-24, and placed conditions on the license on 2026-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756604/enforcement%20letters/2026/Starbuck%20Angelic%20Adult%20Care%20LLC%20756604%20Rev%20Cont%20SP%20Cont%20and%20Amended%20Cond%20CD%2071934%202%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
  - After: Washington DSHS revoked the license on 2026-02-24. Washington DSHS issued a Stop Placement order on 2026-02-24. Washington DSHS placed conditions on the license on 2026-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756604/enforcement%20letters/2026/Starbuck%20Angelic%20Adult%20Care%20LLC%20756604%20Rev%20Cont%20SP%20Cont%20and%20Amended%20Cond%20CD%2071934%202%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

Beacons of Hope 756400 is the approved Tier 1 reset. The stored Stop Placement date is 2026-05-29. This branch dates that order 2026-09-15 from the September 15 revocation letter. The docs change would set review status to pending. The home is publishable now. The next write would unpublish it until the banner is approved again.

## Tier changes

- `052f93ab-9c17-4342-80c8-1060fd3a8ffe` license 2511 Callaway Gardens Alzheimers Special Care Center: stored 2 -> branch 3 (main 3; current letters; main already produces this tier; live docs 3)
- `0869afa1-919b-4228-916a-39aecc957e82` license 183 PARK SHORE: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `09b6bb18-3315-4262-8566-9b711545c782` license 2328 Mountain Glen Retirement Community: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `1a210e6c-e195-48ef-889f-dd58856eee54` license 1702 Brookdale Puyallup South: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `223d2570-ff90-485e-9e14-66ccfb5afcf2` license 755429 Ashford at Firdale Village: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 3)
- `23c4f23a-7e25-4588-aa99-c5af15461082` license 2552 6th Avenue Senior Living LLC: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `240732fa-fd28-4b4a-b4f9-a36c790cbd1c` license 1948 Ashley Gardens of Mt Vernon: stored 2 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `2a2d0b78-6290-40d1-8eec-d0dec1fc8576` license 2365 The Meridian at Stone Creek: stored 2 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `2a341677-db80-4fde-af07-95ae1ceec60e` license 753659 Angel Haven III: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `4b58428d-1d60-4c69-8a35-0d77c98700a7` license 758036 Asante AFH LLC: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `5019f7d7-5f1a-4d55-a904-d081e641b90e` license 2141 Alpine Way Retirement Apartments: stored 2 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `555dd605-5376-4bf8-875d-a99f59f3d34d` license 755227 Bluebird AFH: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `64b0b571-2693-4196-b8cb-1bd7f3182bcc` license 2507 Merrill Gardens at Ballard: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `6b31e941-af88-48cc-8cbc-3a20482f5bc4` license 758094 Anita's Comfort Care Home II LLC: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `6d758ebb-4cf1-4254-aaaa-3f29d4d1e776` license 2246 The Cottage: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `81ef68c3-01d0-48e2-aaf8-6facb4981faa` license 754275 Aysha's Loving Care AFH: stored 1 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `8705b913-865c-4744-bdf2-6854bbb8c3ad` license 753023 Best Comfort Adult Family Home LLC: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `89d2dd98-8c43-453d-bd75-8fc318bc103c` license 754168 Blessed Trinity Home Inc: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `8a4bd244-1b9c-4dea-a47b-2df0f0cd1f28` license 756680 Bella Serene Care Adult Family Home: stored 1 -> branch 2 (main 1; this branch; live docs 10)
- `8c69caea-e65a-4de0-bea6-be30d71ff119` license 1992 Evergreen Fountains Senior Living Community: stored 3 -> branch 2 (main 2; current letters; main already produces this tier; live docs 4)
- `8c898719-f257-4798-b2bc-6bd182ccaf00` license 2276 Brookdale Stanwood: stored 2 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `8d2a1c60-7a62-4710-b88d-d944300d2b6c` license 2306 Brookdale Admiral Heights: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `8fc31652-0c4d-4544-b0f7-cd6465bb2afc` license 2275 Brookdale Olympia East: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `a07bfe2b-3a95-4a89-a199-a86a489500cb` license 2274 Brookdale Montclair Poulsbo: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `a212769f-5863-4913-8192-ee57ba456757` license 1172 FAIRWINDS BRITTANY PARK: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 4)
- `af0db906-b657-4462-a63b-3bf4c7a2b323` license 753367 Bridges AFH 2: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `c3b2b1b4-737b-48ff-b0e7-0cf2acaeace6` license 1993 ARBOR VILLAGE RETIREMENT & ASSISTED LIVING COMMUNITY: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `cd0ffc29-a3aa-4a79-96e9-643d7c13c261` license 756266 Beloved Homecare: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 1)
- `df44a6d1-679e-43c7-a100-a29c325a10f9` license 756153 Anchor of Love Adult Family Home LLC: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `e3347d25-8132-47be-a52b-8cab3d79242a` license 2140 ELDORADO WEST RETIREMENT COMMUNITY: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)
- `e8a7f316-71d5-43fb-9e19-b7e73f9927ba` license 2316 Creekside Continuing Care Community: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 0)
- `fc2ce0ab-87e6-4e8d-8d0d-09960fea2d80` license 751523 ANAS ADULT FAMILY HOME: stored 3 -> branch 0 (main 0; current letters; main already produces this tier; live docs 2)

## Banner text changes

Before is the stored banner. After is this branch. The sentence before the source links is shown first, then the full stored and branch banners.

### 2596 Aegis Living Kirkland

- facility_id: `018d2e8f-0623-4e5c-8713-3caf3c8b51f2`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-05-06.
- after sentence: Washington DSHS imposed civil fines on 2025-05-06.
- before: Washington DSHS imposed 3 civil fines on 2025-05-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2596/enforcement%20letters/2025/Aegis%20Living%20Kirkland%202596%20CF%20CD%2058362%204%2024%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-05-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2596/enforcement%20letters/2025/Aegis%20Living%20Kirkland%202596%20CF%20CD%2058362%204%2024%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1577 WEATHERLY INN

- facility_id: `03bd1248-53ff-44ef-a1f8-9f1fb2f3352b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-08-07.
- after sentence: Washington DSHS imposed civil fines on 2025-08-07.
- before: Washington DSHS imposed a civil fine on 2025-08-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1577/enforcement%20letters/2025/WEATHERLY%20INN%201577%20CF%20CD%2063144%207%2025%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-08-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1577/enforcement%20letters/2025/WEATHERLY%20INN%201577%20CF%20CD%2063144%207%2025%2025.pdf). As of 2026-12-06.

### 2730 Trustwell Living at Ridgeview Place

- facility_id: `041afafa-3bc3-4032-aa3c-4bc52edf1872`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-02.
- after sentence: Washington DSHS imposed civil fines on 2026-06-02.
- before: Washington DSHS imposed a civil fine on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2730/enforcement%20letters/2026/Trustwell%20Living%20at%20Ridgeview%20Place%202730%20CF%20CD%2077395%205%2019%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2730/enforcement%20letters/2026/Trustwell%20Living%20at%20Ridgeview%20Place%202730%20CF%20CD%2077395%205%2019%2026.pdf). As of 2026-11-29.

### 2511 Callaway Gardens Alzheimers Special Care Center

- facility_id: `052f93ab-9c17-4342-80c8-1060fd3a8ffe`
- tier stored 2, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed 2 civil fines on 2023-12-12.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-01-01.
- before: Washington DSHS imposed 2 civil fines on 2023-12-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2511/enforcement%20letters/2023/Callaway%20Gardens%20Alzheimers%20Special%20Care%20Center%202511%20%28CF%29%2012%2004%202023.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-01-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2511/investigations/2024/R%20Callaway%20Gardens%20Alzheimers%20Special%20Care%20Center%2012-04-2023%20-%20EL.pdf). As of 2026-11-22.

### 756307 Bothell Adult Family Home 2

- facility_id: `066fbe17-cbd9-406b-a9b5-01d52688605b`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2026-06-10.
- after sentence: Washington DSHS imposed civil fines on 2026-06-10.
- before: Washington DSHS imposed 4 civil fines on 2026-06-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756307/enforcement%20letters/2026/Munoz%20Bothell%20Adult%20Family%20Home%202%20756307%20CF%20CD%2078004%205%2029%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-06-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756307/enforcement%20letters/2026/Munoz%20Bothell%20Adult%20Family%20Home%202%20756307%20CF%20CD%2078004%205%2029%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2654 Cogir at The Narrows

- facility_id: `079c4752-547d-4f56-ab66-8667eac7f332`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-07-25.
- after sentence: Washington DSHS imposed civil fines on 2024-07-25.
- before: Washington DSHS imposed a civil fine on 2024-07-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2654/enforcement%20letters/2024/Cogir%20at%20The%20Narrows%202654%20CF%20CD%2043866%20-%2007%2016%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-07-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2654/enforcement%20letters/2024/Cogir%20at%20The%20Narrows%202654%20CF%20CD%2043866%20-%2007%2016%202024.pdf). As of 2026-11-22.

### 2728 Trustwell Living at Sinclair Place

- facility_id: `07b8ba96-0953-4b88-80cc-aca255cace11`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-21.
- after sentence: Washington DSHS imposed civil fines on 2025-03-21.
- before: Washington DSHS imposed a civil fine on 2025-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2728/enforcement%20letters/2025/Trustwell%20Living%20at%20Sinclair%20Place%202728%20CF%20CD%2055901%203%2011%2025.pdf). As of 2026-12-13.
- after: Washington DSHS imposed civil fines on 2025-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2728/enforcement%20letters/2025/Trustwell%20Living%20at%20Sinclair%20Place%202728%20CF%20CD%2055901%203%2011%2025.pdf). As of 2026-12-13.

### 2624 Cogir of Edmonds

- facility_id: `080179e4-4343-4a1b-81b2-0ebd1812923b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-10-03.
- after sentence: Washington DSHS imposed civil fines on 2025-10-03.
- before: Washington DSHS imposed a civil fine on 2025-10-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2624/enforcement%20letters/2025/Cogir%20of%20Edmonds%202624%20CF%20CD%2064637%209%2024%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-10-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2624/enforcement%20letters/2025/Cogir%20of%20Edmonds%202624%20CF%20CD%2064637%209%2024%2025.pdf). As of 2026-11-22.

### 183 PARK SHORE

- facility_id: `0869afa1-919b-4228-916a-39aecc957e82`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/183/investigations/2023/R%20PARK%20SHORE%20Complaint%2010-19-2023%20-%20LL.pdf). As of 2026-11-29.
- after: (no banner)

### 755689 Arc Health Services

- facility_id: `089e5e6d-ea55-4ab5-af3a-145eea10266d`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-02-25.
- after sentence: Washington DSHS imposed civil fines on 2025-02-25.
- before: Washington DSHS imposed a civil fine on 2025-02-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755689/enforcement%20letters/2025/Kingoina%20Arc%20Health%20Services%20755689%20CF%20CD%2054716%202%2011%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-02-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755689/enforcement%20letters/2025/Kingoina%20Arc%20Health%20Services%20755689%20CF%20CD%2054716%202%2011%2025.pdf). As of 2026-11-22.

### 2328 Mountain Glen Retirement Community

- facility_id: `09b6bb18-3315-4262-8566-9b711545c782`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed a civil fine on 2026-06-02.
- after sentence: (no banner)
- before: Washington DSHS imposed a civil fine on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2328/enforcement%20letters/2026/Mountain%20Glen%20Retirement%20Community%202328%20CF%20CD%2077509%205%2019%2026.pdf). As of 2026-12-06.
- after: (no banner)

### 2615 Ocean Shores Assisted Living

- facility_id: `09d67329-0dfe-4c5b-b6d3-68cb20f22bb1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 12 civil fines on 2024-03-18, 2024-06-21, 2024-09-16, 2025-01-13, 2025-04-02, 2026-03-20.
- after sentence: Washington DSHS imposed civil fines on 2024-03-18, 2024-06-21, 2024-09-16, 2025-01-13, 2025-04-02 and 2026-03-20.
- before: Washington DSHS imposed 12 civil fines on 2024-03-18, 2024-06-21, 2024-09-16, 2025-01-13, 2025-04-02, 2026-03-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20%28CF%29%20CD%2036837%20-%2003%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20%28CF%29%20CD%2042558%20-%2006%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2046440%20-%2009%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2025/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2050157%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2025/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2056744%203%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2026/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2073209%203%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-18, 2024-06-21, 2024-09-16, 2025-01-13, 2025-04-02 and 2026-03-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20%28CF%29%20CD%2036837%20-%2003%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20%28CF%29%20CD%2042558%20-%2006%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2024/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2046440%20-%2009%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2025/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2050157%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2025/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2056744%203%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2615/enforcement%20letters/2026/Ocean%20Shores%20Assisted%20Living%202615%20CF%20CD%2073209%203%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2376 Ellensburg Senior Living

- facility_id: `0aad8cbf-3fe2-495a-a76c-340772d0cd34`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2024-08-14, 2025-07-09, 2025-07-10.
- after sentence: Washington DSHS imposed civil fines on 2024-08-14, 2025-07-09 and 2025-07-10.
- before: Washington DSHS imposed 7 civil fines on 2024-08-14, 2025-07-09, 2025-07-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2024/Pacifica%20Senior%20Living%20Ellensburg%202376%20CF%20CD%2044236%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2025/Ellensburg%20Senior%20Living%202376%20CF%20CD%2060671%206%2026%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2025/Ellensburg%20Senior%20Living%202376%20CF%20CD%2061608%206%2027%2025.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-14, 2025-07-09 and 2025-07-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2024/Pacifica%20Senior%20Living%20Ellensburg%202376%20CF%20CD%2044236%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2025/Ellensburg%20Senior%20Living%202376%20CF%20CD%2060671%206%2026%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2376/enforcement%20letters/2025/Ellensburg%20Senior%20Living%202376%20CF%20CD%2061608%206%2027%2025.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2401 Provail

- facility_id: `0afbf468-2b20-4c0e-a7a9-d771d1682e12`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-10-04, 2026-06-15, 2026-08-04.
- after sentence: Washington DSHS imposed civil fines on 2024-10-04, 2026-06-15 and 2026-08-04.
- before: Washington DSHS imposed 3 civil fines on 2024-10-04, 2026-06-15, 2026-08-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2024/Provail%202401%20CF%20CD%2047583%20-%2009%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2026/Provail%202401%20CF%20CD%2077333%206%203%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2026/Provail%202401%20CF%20CD%2080739%207%2028%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-10-04, 2026-06-15 and 2026-08-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2024/Provail%202401%20CF%20CD%2047583%20-%2009%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2026/Provail%202401%20CF%20CD%2077333%206%203%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2401/enforcement%20letters/2026/Provail%202401%20CF%20CD%2080739%207%2028%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755875 Asante Group LLC

- facility_id: `0b1b724d-9edf-4653-a4f0-d524cabef8bd`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2025-12-18 and lifted them on 2026-02-23, and imposed 6 civil fines on 2025-01-10, 2025-12-18, 2026-08-28.
- after sentence: Washington DSHS placed conditions on the license on 2025-12-18 and lifted effective 2026-02-17 (letter dated 2026-02-23). Washington DSHS imposed civil fines on 2025-01-10, 2025-12-18 and 2026-08-28.
- before: Washington DSHS placed conditions on the license on 2025-12-18 and lifted them on 2026-02-23, and imposed 6 civil fines on 2025-01-10, 2025-12-18, 2026-08-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2025/Enyart%20Asante%20Group%20LLC%20755875%20CF%20and%20Cond%20CD%2068809%2012%204%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2026/Enyart%20Asante%20Group%20LLC%20755875%20Lift%20Cond%20CD%2071636%202%2017%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2025/Enyart%20-%20Asante%20Group%20LLC%20755875%20CF%20CD%2051677%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2026/Enyart%20Asante%20Group%20LLC%20755875%20CF%20CD%2082164%208%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2025-12-18 and lifted effective 2026-02-17 (letter dated 2026-02-23). Washington DSHS imposed civil fines on 2025-01-10, 2025-12-18 and 2026-08-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2025/Enyart%20Asante%20Group%20LLC%20755875%20CF%20and%20Cond%20CD%2068809%2012%204%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2026/Enyart%20Asante%20Group%20LLC%20755875%20Lift%20Cond%20CD%2071636%202%2017%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2025/Enyart%20-%20Asante%20Group%20LLC%20755875%20CF%20CD%2051677%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755875/enforcement%20letters/2026/Enyart%20Asante%20Group%20LLC%20755875%20CF%20CD%2082164%208%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2454 Aegis Living of West Seattle

- facility_id: `0e16037e-385c-4c31-9b63-2a4a5d0df6fe`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-04-23.
- after sentence: Washington DSHS imposed civil fines on 2025-04-23.
- before: Washington DSHS imposed 2 civil fines on 2025-04-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2454/enforcement%20letters/2025/Aegis%20Living%20of%20West%20Seattle%202454%20CF%20CD%2057679%204%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2454/enforcement%20letters/2025/Aegis%20Living%20of%20West%20Seattle%202454%20CF%20CD%2057679%204%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2643 Ashley Pointe Senior Living

- facility_id: `0e6242bd-a00d-4bee-9384-3cd213cb91b1`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-07-18.
- after sentence: Washington DSHS imposed civil fines on 2025-07-18.
- before: Washington DSHS imposed a civil fine on 2025-07-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2643/enforcement%20letters/2025/Ashley%20Pointe%20Senior%20Living%202643%20CF%20CD%2060627%207%208%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-07-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2643/enforcement%20letters/2025/Ashley%20Pointe%20Senior%20Living%202643%20CF%20CD%2060627%207%208%2025.pdf). As of 2026-12-06.

### 1966 Maple Ridge Assisted Living Community

- facility_id: `0ea81c11-a5ab-43be-844e-cb24b8ef8c7a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-09-01.
- after sentence: Washington DSHS imposed civil fines on 2026-12-28.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-09-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1966/inspections/2025/R%20Maple%20Ridge%20Assisted%20Living%20Community%2062875%2066188%20-%20SW.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2026-12-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1966/enforcement%20letters/2026/Maple%20Ridge%20Assisted%20Living%20Community%201966%20CF%20CD%2088220%2012%2017%2026.pdf). As of 2026-12-06.

### 752286 AMG HOME HEALTH CARE AFH LLC

- facility_id: `0f009c10-ae69-4ebb-b504-f31bb834523a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752286/investigations/2023/R%20AMG%20HOME%20HEALTH%20CARE%20AFH%20LLC%20Complaint%2001-10-2023%20-%20EL.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752286/inspections/2025/R%20AMG%20HOME%20HEALTH%20CARE%20AFH%20LLC%2053461%2056069-ew.pdf). As of 2026-11-22.

### 2034 MIRABELLA

- facility_id: `0fbf3359-258c-4de7-9fb5-0935ecc5f347`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2026-01-26, 2026-02-26.
- after sentence: Washington DSHS imposed civil fines on 2026-01-26 and 2026-02-26.
- before: Washington DSHS imposed 4 civil fines on 2026-01-26, 2026-02-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2034/enforcement%20letters/2026/MIRABELLA%202034%20CF%20CD%2070854%201%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2034/enforcement%20letters/2026/MIRABELLA%202034%20CF%20CD%2072948%202%2023%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-01-26 and 2026-02-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2034/enforcement%20letters/2026/MIRABELLA%202034%20CF%20CD%2070854%201%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2034/enforcement%20letters/2026/MIRABELLA%202034%20CF%20CD%2072948%202%2023%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2010 HERITAGE HOUSE MORTON

- facility_id: `16a03751-dd78-460e-87c3-9475f0cf23dd`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-12-03.
- after sentence: Washington DSHS imposed civil fines on 2026-12-03.
- before: Washington DSHS imposed a civil fine on 2026-12-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2010/enforcement%20letters/2026/HERITAGE%20HOUSE%20MORTON%202010%20CF%20CD%2086698%2011%2023%2026.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2026-12-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2010/enforcement%20letters/2026/HERITAGE%20HOUSE%20MORTON%202010%20CF%20CD%2086698%2011%2023%2026.pdf). As of 2026-12-27.

### 2483 The Rivers at Puyallup, Independent Living & Assisted Living

- facility_id: `18287afa-90a6-4a31-8c72-794c1d8dd7f8`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2023-12-11, 2024-08-30, 2024-09-18, 2025-01-30, 2025-05-01.
- after sentence: Washington DSHS imposed civil fines on 2024-08-30, 2024-09-18, 2025-01-30 and 2025-05-01.
- before: Washington DSHS imposed 7 civil fines on 2023-12-11, 2024-08-30, 2024-09-18, 2025-01-30, 2025-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2023/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%26%20Assisted%20Living%202483%20%28CF%29%2012%2001%202023.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2024/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2042127%20-%2008%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2024/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2046599%20-%2009%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2025/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2053320%20-%201%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2025/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2058309%204%2021%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-30, 2024-09-18, 2025-01-30 and 2025-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2024/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2042127%20-%2008%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2024/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2046599%20-%2009%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2025/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2053320%20-%201%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2483/enforcement%20letters/2025/The%20Rivers%20at%20Puyallup%20Independent%20Living%20%20Assisted%20Living%202483%20CF%20CD%2058309%204%2021%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2563 Woodway Senior Living

- facility_id: `19808e9a-62f6-44ec-aa83-74ef7266c134`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2023-12-22, 2024-04-04, 2024-08-05.
- after sentence: Washington DSHS imposed civil fines on 2024-04-04 and 2024-08-05.
- before: Washington DSHS imposed 5 civil fines on 2023-12-22, 2024-04-04, 2024-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2563/enforcement%20letters/2023/Woodway%20Senior%20Living%202563%20%28CF%29%2012%2015%202023.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2563/enforcement%20letters/2024/Woodway%20Senior%20Living%202563%20%28CF%29%20CD%2038945%20-%2003%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2563/enforcement%20letters/2024/Woodway%20Senior%20Living%202563%20CF%20CD%2044574%20-%2007%2023%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-04 and 2024-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2563/enforcement%20letters/2024/Woodway%20Senior%20Living%202563%20%28CF%29%20CD%2038945%20-%2003%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2563/enforcement%20letters/2024/Woodway%20Senior%20Living%202563%20CF%20CD%2044574%20-%2007%2023%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1702 Brookdale Puyallup South

- facility_id: `1a210e6c-e195-48ef-889f-dd58856eee54`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1702/inspections/2025/R%20Brookdale%20Puyallup%20South%2060521%2063298%20-%20AC.pdf). As of 2026-11-22.
- after: (no banner)

### 2598 Merrill Gardens at Renton Centre

- facility_id: `1b2a3411-9246-4bad-96e6-e71c31c01783`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-03-27.
- after sentence: Washington DSHS imposed civil fines on 2026-03-27.
- before: Washington DSHS imposed a civil fine on 2026-03-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2598/enforcement%20letters/2026/Merrill%20Gardens%20at%20Renton%20Centre%202598%20CF%20CD%2074507%203%2019%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-03-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2598/enforcement%20letters/2026/Merrill%20Gardens%20at%20Renton%20Centre%202598%20CF%20CD%2074507%203%2019%2026.pdf). As of 2026-11-29.

### 2245 PETERS CREEK RETIREMENT COMMUNITY

- facility_id: `1e148ed0-2d93-49b2-996a-3dbb376d1b80`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-08-27.
- after sentence: Washington DSHS imposed civil fines on 2025-08-27.
- before: Washington DSHS imposed a civil fine on 2025-08-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2245/enforcement%20letters/2025/PETERS%20CREEK%20RETIREMENT%20COMMUNITY%202245%20CF%20CD%2064161%208%2015%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-08-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2245/enforcement%20letters/2025/PETERS%20CREEK%20RETIREMENT%20COMMUNITY%202245%20CF%20CD%2064161%208%2015%2025.pdf). As of 2026-11-22.

### 783 CHEHALIS WEST RETIREMENT CENTER INC

- facility_id: `1e230a55-866a-4921-84dd-b24dab764274`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-11-03 and lifted it on 2026-11-19, and imposed 5 civil fines on 2026-09-14, 2026-11-03.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-11-03 and lifted effective 2026-11-17 (letter dated 2026-11-19). Washington DSHS imposed civil fines on 2026-09-14 and 2026-11-03.
- before: Washington DSHS issued a Stop Placement order on 2026-11-03 and lifted it on 2026-11-19, and imposed 5 civil fines on 2026-09-14, 2026-11-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20SP%20w%20CF%20CD%2085399%2010%2021%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20Lift%20SP%20CD%2085399%2011%2017%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20CF%20CD%2082870%208%2031%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-11-03 and lifted effective 2026-11-17 (letter dated 2026-11-19). Washington DSHS imposed civil fines on 2026-09-14 and 2026-11-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20SP%20w%20CF%20CD%2085399%2010%2021%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20Lift%20SP%20CD%2085399%2011%2017%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/783/enforcement%20letters/2026/CHEHALIS%20WEST%20RETIREMENT%20CENTER%20INC%20783%20CF%20CD%2082870%208%2031%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 753112 Brooks Blessings West Olympia

- facility_id: `1ea43eef-f4cc-4ff9-8253-224b3706c0b6`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed a civil fine on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-01-01.
- before: Washington DSHS imposed a civil fine on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753112/enforcement%20letters/2023/Brooks%20-%20Brooks%20Blessings%20West%20Olympia%20753112%20%28CF%29%2011%2022%202023.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-01-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753112/investigations/2024/R%20Brooks%20Blessings%20West%20Olympia%20Complaint%2011-22-2023%20-%20EL.pdf). As of 2026-11-22.

### 2641 Lynden Manor

- facility_id: `1eeef8c0-72c5-4295-a7a6-837a203cef10`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-10-14, 2025-12-30, 2025-12-31, 2026-11-17.
- after sentence: Washington DSHS imposed civil fines on 2025-10-14, 2025-12-30, 2025-12-31 and 2026-11-17.
- before: Washington DSHS imposed 5 civil fines on 2025-10-14, 2025-12-30, 2025-12-31, 2026-11-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2066299%2010%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2069681%2012%2016%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2069718%2012%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2026/Lynden%20Manor%202641%20CF%20CD%2084749%2011%203%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-10-14, 2025-12-30, 2025-12-31 and 2026-11-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2066299%2010%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2069681%2012%2016%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2025/Lynden%20Manor%202641%20CF%20CD%2069718%2012%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2641/enforcement%20letters/2026/Lynden%20Manor%202641%20CF%20CD%2084749%2011%203%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2599 Keystone

- facility_id: `2147a441-e362-42c3-bee2-ed2929ac078a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-06-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-06-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-06-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2599/inspections/2024/R%20Keystone%2042141%2042913%20-%20SW.pdf). As of 2026-12-06.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-06-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2599/investigations/2025/R%20Keystone%2059781%2060612%20-%20SW.pdf). As of 2026-12-06.

### 755429 Ashford at Firdale Village

- facility_id: `223d2570-ff90-485e-9e14-66ccfb5afcf2`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-09-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-09-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755429/investigations/2026/R%20Ashford%20at%20Firdale%20Village%2080622%2084338-ew.pdf). As of 2026-11-22.
- after: (no banner)

### 1513 GUARDIAN ANGEL HOMES (THE COTTAGE)

- facility_id: `23298db7-1a56-4ec9-9dbe-5ee5c4f27c04`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-01-02.
- after sentence: Washington DSHS imposed civil fines on 2026-01-02.
- before: Washington DSHS imposed a civil fine on 2026-01-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1513/enforcement%20letters/2026/GUARDIAN%20ANGEL%20HOMES%20THE%20COTTAGE%201513%20CF%20CD%2070155%2012%2018%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-01-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1513/enforcement%20letters/2026/GUARDIAN%20ANGEL%20HOMES%20THE%20COTTAGE%201513%20CF%20CD%2070155%2012%2018%2025.pdf). As of 2026-11-22.

### 758002 BETTER ALTERNATIVE ADULT FAMILY HOME

- facility_id: `2363416a-7b56-44ab-85eb-408eb9026ccc`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-03-11.
- after sentence: Washington DSHS imposed civil fines on 2026-03-11.
- before: Washington DSHS imposed 2 civil fines on 2026-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758002/enforcement%20letters/2026/Mureithi%20BETTER%20ALTERNATIVE%20ADULT%20FAMILY%20HOME%20758002%20CF%20CD%2073325%203%204%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758002/enforcement%20letters/2026/Mureithi%20BETTER%20ALTERNATIVE%20ADULT%20FAMILY%20HOME%20758002%20CF%20CD%2073325%203%204%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2680 Avista Senior Living Sumner

- facility_id: `23676734-20f6-4ab6-ac97-69db7cbdf4f4`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-02-04.
- after sentence: Washington DSHS imposed civil fines on 2026-02-04.
- before: Washington DSHS imposed a civil fine on 2026-02-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2680/enforcement%20letters/2026/Avista%20Senior%20Living%20Sumner%202680%20CF%20CD%2071584%201%2029%2026.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2026-02-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2680/enforcement%20letters/2026/Avista%20Senior%20Living%20Sumner%202680%20CF%20CD%2071584%201%2029%2026.pdf). As of 2026-12-27.

### 2552 6th Avenue Senior Living LLC

- facility_id: `23c4f23a-7e25-4588-aa99-c5af15461082`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2552/inspections/2025/R%206th%20Avenue%20Senior%20Living%20LLC%2062167%20-%20AC.pdf). As of 2026-12-27.
- after: (no banner)

### 1948 Ashley Gardens of Mt Vernon

- facility_id: `240732fa-fd28-4b4a-b4f9-a36c790cbd1c`
- tier stored 2, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed 3 civil fines on 2024-07-08, 2024-08-28, 2024-11-20.
- after sentence: (no banner)
- before: Washington DSHS imposed 3 civil fines on 2024-07-08, 2024-08-28, 2024-11-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1948/enforcement%20letters/2024/Ashley%20Gardens%20of%20Mt%20Vernon%201948%20%28CF%29%20CD%2042950%20-%2006%2021%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1948/enforcement%20letters/2024/Ashley%20Gardens%20of%20Mt%20Vernon%201948%20CF%20CD%20%20-%2008%2014%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1948/enforcement%20letters/2024/Ashley%20Gardens%20of%20Mt%20Vernon%201948%20CF%20CD%2049139%20-%2011%2007%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: (no banner)

### 2581 Royal Columbian Senior Living

- facility_id: `268f8954-de46-4985-b210-667e8fa47e53`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-06-04 and lifted it on 2026-07-31, and imposed 26 civil fines on 2024-04-23, 2024-10-23, 2024-12-26, 2025-04-28, 2025-08-11, 2025-10-30, 2026-02-09, 2026-03-26, 2026-04-23, 2026-06-03, 2026-06-12, 2026-06-22, 2026-06-26.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-06-04 and lifted effective 2026-07-28 (letter dated 2026-07-31). Washington DSHS imposed civil fines on 2024-04-23, 2024-10-23, 2024-12-26, 2025-04-28, 2025-08-11, 2025-10-30, 2026-02-09, 2026-03-26, 2026-04-23, 2026-06-03, 2026-06-12, 2026-06-22 and 2026-06-26.
- before: Washington DSHS issued a Stop Placement order on 2026-06-04 and lifted it on 2026-07-31, and imposed 26 civil fines on 2024-04-23, 2024-10-23, 2024-12-26, 2025-04-28, 2025-08-11, 2025-10-30, 2026-02-09, 2026-03-26, 2026-04-23, 2026-06-03, 2026-06-12, 2026-06-22, 2026-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Cont%20SP%20CD%2072958%203%2026%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Lift%20SP%20CD%2081132%207%2028%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20%28CF%29%20CD%2036887%20-%2004%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2047766%20-%2010%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2051123%20-%2012%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2054291%204%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2060906%207%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2066218%2010%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2069952%201%2027%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2070539%203%2019%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2075259%204%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2076340%206%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2075580%206%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Cont%20SP%20and%20CF%20CD%2077326%206%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2078224%206%2017%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-06-04 and lifted effective 2026-07-28 (letter dated 2026-07-31). Washington DSHS imposed civil fines on 2024-04-23, 2024-10-23, 2024-12-26, 2025-04-28, 2025-08-11, 2025-10-30, 2026-02-09, 2026-03-26, 2026-04-23, 2026-06-03, 2026-06-12, 2026-06-22 and 2026-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Cont%20SP%20CD%2072958%203%2026%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Lift%20SP%20CD%2081132%207%2028%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20%28CF%29%20CD%2036887%20-%2004%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2047766%20-%2010%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2024/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2051123%20-%2012%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2054291%204%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2060906%207%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2025/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2066218%2010%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2069952%201%2027%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2070539%203%2019%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2075259%204%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2076340%206%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2075580%206%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20Cont%20SP%20and%20CF%20CD%2077326%206%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2581/enforcement%20letters/2026/Royal%20Columbian%20Senior%20Living%202581%20CF%20CD%2078224%206%2017%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755287 Blessed Shades Adult Family Home LLC

- facility_id: `2730519d-91d3-499a-8fdc-424d3b745226`
- tier stored 1, main 1, branch 1
- review_status: pending
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2026-10-07, issued a Stop Placement order on 2026-10-07, and mailed that notice again on 2026-11-19.
- after sentence: Washington DSHS revoked the license on 2026-10-07. Washington DSHS issued a Stop Placement order on 2026-10-07. Washington DSHS mailed that notice again on 2026-11-19.
- before: Washington DSHS revoked the license on 2026-10-07, issued a Stop Placement order on 2026-10-07, and mailed that notice again on 2026-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2026-10-07. Washington DSHS issued a Stop Placement order on 2026-10-07. Washington DSHS mailed that notice again on 2026-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2365 The Meridian at Stone Creek

- facility_id: `2a2d0b78-6290-40d1-8eec-d0dec1fc8576`
- tier stored 2, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed 6 civil fines on 2024-09-17, 2025-03-19, 2025-06-23, 2026-04-01.
- after sentence: (no banner)
- before: Washington DSHS imposed 6 civil fines on 2024-09-17, 2025-03-19, 2025-06-23, 2026-04-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2365/enforcement%20letters/2024/The%20Meridian%20at%20Stone%20Creek%202365%20CF%20CD%2045907%20-%2009%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2365/enforcement%20letters/2025/The%20Meridian%20at%20Stone%20Creek%202365%20CF%20CD%2054379%20-%203%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2365/enforcement%20letters/2025/The%20Meridian%20at%20Stone%20Creek%202365%20CF%20CD%2060522%20%206%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2365/enforcement%20letters/2026/The%20Meridian%20at%20Stone%20Creek%202365%20CF%20CD%2074706%203%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: (no banner)

### 753659 Angel Haven III

- facility_id: `2a341677-db80-4fde-af07-95ae1ceec60e`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-11-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-11-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753659/inspections/2024/R%20Angel%20Haven%20III%2047656%2050431%20-%20AC.pdf). As of 2026-11-22.
- after: (no banner)

### 2617 Aegis Living Greenwood

- facility_id: `2ba5299a-db86-49b9-ab23-f5578fee3269`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-09-25.
- after sentence: Washington DSHS imposed civil fines on 2025-09-25.
- before: Washington DSHS imposed a civil fine on 2025-09-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2617/enforcement%20letters/2025/Aegis%20Living%20Greenwood%202617%20CF%20CD%2065445%209%2015%2025.pdf). As of 2026-12-20.
- after: Washington DSHS imposed civil fines on 2025-09-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2617/enforcement%20letters/2025/Aegis%20Living%20Greenwood%202617%20CF%20CD%2065445%209%2015%2025.pdf). As of 2026-12-20.

### 2443 The Cottages at Lacey

- facility_id: `2d76b64b-59a6-4ca3-8843-b203a60e84f7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2025-11-05 and lifted them on 2026-02-02, placed conditions on the license on 2026-09-03 and lifted them on 2026-10-23, and imposed 18 civil fines on 2024-01-30, 2024-04-12, 2024-10-28, 2024-12-27, 2025-03-13, 2025-09-05, 2026-09-03.
- after sentence: Washington DSHS placed conditions on the license on 2025-11-05 and lifted effective 2026-01-26 (letter dated 2026-02-02). Washington DSHS placed conditions on the license on 2026-09-03 and lifted effective 2026-10-16 (letter dated 2026-10-23). Washington DSHS imposed civil fines on 2024-01-30, 2024-04-12, 2024-10-28, 2024-12-27, 2025-03-13, 2025-09-05 and 2026-09-03.
- before: Washington DSHS placed conditions on the license on 2025-11-05 and lifted them on 2026-02-02, placed conditions on the license on 2026-09-03 and lifted them on 2026-10-23, and imposed 18 civil fines on 2024-01-30, 2024-04-12, 2024-10-28, 2024-12-27, 2025-03-13, 2025-09-05, 2026-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20Cond%20CD%2063541%2010%2027%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Lift%20Cond%20CD%2072029%201%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Cond%20and%20CF%20CD%2081591%208%2020%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Lift%20Cond%20CD%2081591%2010%2016%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20%28CF%29%20CD%2033402%20-%201%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20%28CF%29%20CD%2038592%20-%2004%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2047738%20-%2010%2014%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2051532%20-%2012%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2055599%202%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2063859%208%2022%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2025-11-05 and lifted effective 2026-01-26 (letter dated 2026-02-02). Washington DSHS placed conditions on the license on 2026-09-03 and lifted effective 2026-10-16 (letter dated 2026-10-23). Washington DSHS imposed civil fines on 2024-01-30, 2024-04-12, 2024-10-28, 2024-12-27, 2025-03-13, 2025-09-05 and 2026-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20Cond%20CD%2063541%2010%2027%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Lift%20Cond%20CD%2072029%201%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Cond%20and%20CF%20CD%2081591%208%2020%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2026/The%20Cottages%20at%20Lacey%202443%20Lift%20Cond%20CD%2081591%2010%2016%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20%28CF%29%20CD%2033402%20-%201%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20%28CF%29%20CD%2038592%20-%2004%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2047738%20-%2010%2014%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2024/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2051532%20-%2012%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2055599%202%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2443/enforcement%20letters/2025/The%20Cottages%20at%20Lacey%202443%20CF%20CD%2063859%208%2022%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2018 REGENCY NEWCASTLE

- facility_id: `2dd49936-271d-4390-ad55-1b8625ce18e1`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-06-27.
- after sentence: Washington DSHS imposed civil fines on 2024-06-27.
- before: Washington DSHS imposed a civil fine on 2024-06-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2018/enforcement%20letters/2024/Regency%20Newcastle%202018%20%28CF%29%20CD%2042934%20-%2006%2020%202024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-06-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2018/enforcement%20letters/2024/Regency%20Newcastle%202018%20%28CF%29%20CD%2042934%20-%2006%2020%202024.pdf). As of 2026-12-06.

### 2652 Sherwood Assisted Living

- facility_id: `2e05ff99-e339-4fce-b721-c8dfa6dc57bf`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 13 civil fines on 2025-02-20, 2025-03-13, 2025-03-28, 2025-03-28, 2025-05-20, 2025-05-21, 2025-07-23, 2026-04-09.
- after sentence: Washington DSHS imposed civil fines on 2025-02-20, 2025-03-13, 2025-03-28, 2025-03-28, 2025-05-20, 2025-05-21, 2025-07-23 and 2026-04-09.
- before: Washington DSHS imposed 13 civil fines on 2025-02-20, 2025-03-13, 2025-03-28, 2025-03-28, 2025-05-20, 2025-05-21, 2025-07-23, 2026-04-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2053964%20-%202%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2055375%202%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2056585%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2056586%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2058907%205%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2059573%205%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2062026%207%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2026/Sherwood%20Assisted%20Living%202652%20CF%20CD%2074821%203%2030%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-02-20, 2025-03-13, 2025-03-28, 2025-03-28, 2025-05-20, 2025-05-21, 2025-07-23 and 2026-04-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2053964%20-%202%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2055375%202%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2056585%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2056586%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2058907%205%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2059573%205%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2025/Sherwood%20Assisted%20Living%202652%20CF%20CD%2062026%207%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2652/enforcement%20letters/2026/Sherwood%20Assisted%20Living%202652%20CF%20CD%2074821%203%2030%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 784 CASCADE RETIREMENT INN

- facility_id: `2ed9ff16-3c71-46b4-9ed2-0da392c59576`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-04-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/784/inspections/2025/R%20Cascade%20Retirement%20Inn%2056109%20-NF.pdf). As of 2026-12-06.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-04-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/784/investigations/2026/R%20CASCADE%20RETIREMENT%20INN%2069109%2075336-ew.pdf). As of 2026-12-06.

### 758114 BEST COMFORT ADULT FAMILY HOME 2 LLC

- facility_id: `30760cdf-0740-43d9-ae2d-c11ab420db95`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-02-17 and lifted it on 2026-04-03, and placed conditions on the license on 2026-02-17 and lifted them on 2026-04-03.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-02-17 and lifted effective 2026-03-23 (letter dated 2026-04-03). Washington DSHS placed conditions on the license on 2026-02-17 and lifted effective 2026-03-23 (letter dated 2026-04-03).
- before: Washington DSHS issued a Stop Placement order on 2026-02-17 and lifted it on 2026-04-03, and placed conditions on the license on 2026-02-17 and lifted them on 2026-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-02-17 and lifted effective 2026-03-23 (letter dated 2026-04-03). Washington DSHS placed conditions on the license on 2026-02-17 and lifted effective 2026-03-23 (letter dated 2026-04-03). Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2064 The Lodge at Mallard's Landing

- facility_id: `308f07e8-01fe-4c28-be49-53d2d368c47a`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-01-06, 2026-08-24.
- after sentence: Washington DSHS imposed civil fines on 2025-01-06 and 2026-08-24.
- before: Washington DSHS imposed 2 civil fines on 2025-01-06, 2026-08-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2064/enforcement%20letters/2025/The%20Lodge%20at%20Mallards%20Landing%202064%20CF%20CD%2052272%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2064/enforcement%20letters/2026/The%20Lodge%20at%20Mallards%20Landing%202064%20CF%20CD%2082392%208%2011%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-01-06 and 2026-08-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2064/enforcement%20letters/2025/The%20Lodge%20at%20Mallards%20Landing%202064%20CF%20CD%2052272%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2064/enforcement%20letters/2026/The%20Lodge%20at%20Mallards%20Landing%202064%20CF%20CD%2082392%208%2011%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2655 Maple Glen Assisted Living

- facility_id: `30bcac2e-efd1-4b3f-8b07-4291f7844613`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-02-04, 2025-12-31, 2026-07-17.
- after sentence: Washington DSHS imposed civil fines on 2025-02-04, 2025-12-31 and 2026-07-17.
- before: Washington DSHS imposed 4 civil fines on 2025-02-04, 2025-12-31, 2026-07-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2025/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2053494%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2025/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2069883%2012%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2026/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2080183%207%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-02-04, 2025-12-31 and 2026-07-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2025/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2053494%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2025/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2069883%2012%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2655/enforcement%20letters/2026/Maple%20Glen%20Assisted%20Living%202655%20CF%20CD%2080183%207%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1189 Touchmark at Fairway Village

- facility_id: `32d65d27-5bf1-4a9e-a821-4ea62ef61cd5`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-09-03.
- after sentence: Washington DSHS imposed civil fines on 2026-09-03.
- before: Washington DSHS imposed a civil fine on 2026-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1189/enforcement%20letters/2026/Touchmark%20at%20Fairway%20Village%201189%20CF%20CD%2077544%208%2026%2026.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2026-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1189/enforcement%20letters/2026/Touchmark%20at%20Fairway%20Village%201189%20CF%20CD%2077544%208%2026%2026.pdf). As of 2026-12-27.

### 2325 Brookdale Torbett

- facility_id: `3495b5c3-53a0-4284-aad6-9dde911044f7`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-03.
- after sentence: Washington DSHS imposed civil fines on 2025-03-03.
- before: Washington DSHS imposed a civil fine on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2325/enforcement%20letters/2025/Brookdale%20Torbett%202325%20CF%20CD%2054310%20-%202%2019%2025.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2325/enforcement%20letters/2025/Brookdale%20Torbett%202325%20CF%20CD%2054310%20-%202%2019%2025.pdf). As of 2026-12-27.

### 2543 Sunrise of Issaquah

- facility_id: `35a45c6a-a57e-4bff-8156-4890949a4ddc`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-02.
- after sentence: Washington DSHS imposed civil fines on 2026-06-02.
- before: Washington DSHS imposed a civil fine on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2543/enforcement%20letters/2026/Sunrise%20of%20Issaquah%202543%20CF%20CD%2077329%205%2019%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2543/enforcement%20letters/2026/Sunrise%20of%20Issaquah%202543%20CF%20CD%2077329%205%2019%2026.pdf). As of 2026-11-22.

### 2554 Village Concepts of Fairwood

- facility_id: `3694bede-e740-4616-a279-68dbdc3fb42b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-03-07.
- after sentence: Washington DSHS imposed civil fines on 2024-03-07.
- before: Washington DSHS imposed a civil fine on 2024-03-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2554/enforcement%20letters/2024/Village%20Concepts%20of%20Fairwood%202554%20%28CF%29%20CD%2037189%20-%202%2026%202024.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2024-03-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2554/enforcement%20letters/2024/Village%20Concepts%20of%20Fairwood%202554%20%28CF%29%20CD%2037189%20-%202%2026%202024.pdf). As of 2026-11-29.

### 2389 Laurel Cove Community

- facility_id: `37a95b59-dd82-4fc9-98b1-66b122745c9c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-11-04, 2024-11-04, 2025-01-28, 2025-03-25.
- after sentence: Washington DSHS imposed civil fines on 2024-11-04, 2024-11-04, 2025-01-28 and 2025-03-25.
- before: Washington DSHS imposed 4 civil fines on 2024-11-04, 2024-11-04, 2025-01-28, 2025-03-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2024/Laurel%20Cove%20Community%202389%20CF%20CD%2047471%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2024/Laurel%20Cove%20Community%202389%20CF%20CD%2048212%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2025/Laurel%20Cove%20Community%202389%20CF%20CD%2051563%20-%201%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2025/Laurel%20Cove%20Community%202389%20CF%20CD%2056140%203%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-04, 2024-11-04, 2025-01-28 and 2025-03-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2024/Laurel%20Cove%20Community%202389%20CF%20CD%2047471%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2024/Laurel%20Cove%20Community%202389%20CF%20CD%2048212%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2025/Laurel%20Cove%20Community%202389%20CF%20CD%2051563%20-%201%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2389/enforcement%20letters/2025/Laurel%20Cove%20Community%202389%20CF%20CD%2056140%203%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1696 Brookdale Richland

- facility_id: `37cd5a6e-480c-46d4-b593-8c40b9bf728b`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-02-13, 2024-11-13, 2025-01-27, 2025-04-15, 2026-05-21.
- after sentence: Washington DSHS imposed civil fines on 2024-02-13, 2024-11-13, 2025-01-27, 2025-04-15 and 2026-05-21.
- before: Washington DSHS imposed 5 civil fines on 2024-02-13, 2024-11-13, 2025-01-27, 2025-04-15, 2026-05-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2024/Brookdale%20Richland%201696%20%28CF%29%20CD%2036169%20-%202%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2024/Brookdale%20Richland%201696%20CF%20CD%2049305%20-%2010%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2025/Brookdale%20Richland%201696%20CF%20CD%2052009%20-%201%2016%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2025/Brookdale%20Richland%201696%20CF%20CD%2054546%204%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2026/Brookdale%20Richland%201696%20CF%20CD%2071957%205%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-13, 2024-11-13, 2025-01-27, 2025-04-15 and 2026-05-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2024/Brookdale%20Richland%201696%20%28CF%29%20CD%2036169%20-%202%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2024/Brookdale%20Richland%201696%20CF%20CD%2049305%20-%2010%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2025/Brookdale%20Richland%201696%20CF%20CD%2052009%20-%201%2016%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2025/Brookdale%20Richland%201696%20CF%20CD%2054546%204%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1696/enforcement%20letters/2026/Brookdale%20Richland%201696%20CF%20CD%2071957%205%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756145 Arjannah Adult Family Home

- facility_id: `37dd2096-0ab4-4891-be9a-d1d709c1b61a`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-06-04.
- after sentence: Washington DSHS imposed civil fines on 2024-06-04.
- before: Washington DSHS imposed 3 civil fines on 2024-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756145/enforcement%20letters/2024/Mbye%20-%20Arjannah%20Adult%20Family%20Home%20756145%20%28CF%29%20CD%2040797%20-%2005%2022%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756145/enforcement%20letters/2024/Mbye%20-%20Arjannah%20Adult%20Family%20Home%20756145%20%28CF%29%20CD%2040797%20-%2005%2022%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 757337 BEST CHOICE HOME CARE III

- facility_id: `3913cdac-752b-4803-9556-6c7ed7419718`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-05.
- after sentence: Washington DSHS imposed civil fines on 2025-03-05.
- before: Washington DSHS imposed a civil fine on 2025-03-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757337/enforcement%20letters/2025/KAMUNYU%20BEST%20CHOICE%20HOME%20CARE%20III%20757337%20CF%20CD%2054690%202%2024%2025.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2025-03-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757337/enforcement%20letters/2025/KAMUNYU%20BEST%20CHOICE%20HOME%20CARE%20III%20757337%20CF%20CD%2054690%202%2024%2025.pdf). As of 2026-11-29.

### 753734 Berachah C AFH LLC

- facility_id: `396c8864-6589-4017-852a-5b7de8fd0cc7`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-05-17.
- after sentence: Washington DSHS imposed civil fines on 2024-05-17.
- before: Washington DSHS imposed a civil fine on 2024-05-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753734/enforcement%20letters/2024/Mbugua%20-%20Berachah%20C%20AFH%20LLC%20753734%20%28CF%29%20CD%2041125%20-%2005%2014%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-05-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753734/enforcement%20letters/2024/Mbugua%20-%20Berachah%20C%20AFH%20LLC%20753734%20%28CF%29%20CD%2041125%20-%2005%2014%202024.pdf). As of 2026-11-22.

### 2551 Overlake Terrace

- facility_id: `39a1e566-db1a-4b80-a5a5-88ec1ce81ac9`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-09-17.
- after sentence: Washington DSHS imposed civil fines on 2026-09-17.
- before: Washington DSHS imposed 3 civil fines on 2026-09-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2551/enforcement%20letters/2026/Overlake%20Terrace%202551%20CF%20CD%2083215%209%203%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-09-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2551/enforcement%20letters/2026/Overlake%20Terrace%202551%20CF%20CD%2083215%209%203%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 567800 BETHEL HOME 1

- facility_id: `3ab5706b-a095-409b-94a3-89bf72cde9fb`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-10-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/567800/inspections/2023/R%20BETHEL%20HOME%201%20Inspection%2009-01-2023%20-%20EL.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/567800/investigations/2024/R%20BETHEL%20HOME%201%2045967%2049322%20-%20SW.pdf). As of 2026-11-22.

### 198 Providence Mount St. Vincent

- facility_id: `3c21aa30-5761-451f-a628-34375e61962f`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-10-01.
- after sentence: Washington DSHS imposed civil fines on 2025-10-01.
- before: Washington DSHS imposed a civil fine on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/198/enforcement%20letters/2025/Providence%20Mount%20St.%20Vincent%20198%20CF%20CD%2065314%209%2023%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/198/enforcement%20letters/2025/Providence%20Mount%20St.%20Vincent%20198%20CF%20CD%2065314%209%2023%2025.pdf). As of 2026-12-06.

### 2137 SPIRITWOOD AT PINE LAKE

- facility_id: `3cdabb8c-4615-4fa6-8ea4-3e198ca6b7a1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-06-24.
- after sentence: Washington DSHS imposed civil fines on 2025-06-24.
- before: Washington DSHS imposed 3 civil fines on 2025-06-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2137/enforcement%20letters/2025/SPIRITWOOD%20AT%20PINE%20LAKE%202137%20CF%20CD%2060801%206%2010%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-06-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2137/enforcement%20letters/2025/SPIRITWOOD%20AT%20PINE%20LAKE%202137%20CF%20CD%2060801%206%2010%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2408 Port Townsend Senior Living

- facility_id: `3e5b2d1b-80be-48be-bc6e-33373d0c2fb1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 10 civil fines on 2024-01-18, 2024-01-22, 2024-03-07, 2024-04-17, 2025-01-22.
- after sentence: Washington DSHS imposed civil fines on 2024-01-18, 2024-01-22, 2024-03-07, 2024-04-17 and 2025-01-22.
- before: Washington DSHS imposed 10 civil fines on 2024-01-18, 2024-01-22, 2024-03-07, 2024-04-17, 2025-01-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2034752%20-%201%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2034736%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2037314%20-%202%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2039584%20-%2004%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2025/Avamere%20at%20Port%20Townsend%202408%20CF%20CD%2052582%20-%2001%2008%202025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-18, 2024-01-22, 2024-03-07, 2024-04-17 and 2025-01-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2034752%20-%201%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2034736%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2037314%20-%202%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2024/Avamere%20at%20Port%20Townsend%202408%20%28CF%29%20CD%2039584%20-%2004%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2408/enforcement%20letters/2025/Avamere%20at%20Port%20Townsend%202408%20CF%20CD%2052582%20-%2001%2008%202025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 404803 AVONDALE COUNTRY ESTATE

- facility_id: `3e71630c-3119-48e2-9b83-202b42de3a35`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-11-13.
- after sentence: Washington DSHS imposed civil fines on 2025-11-13.
- before: Washington DSHS imposed 2 civil fines on 2025-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/404803/enforcement%20letters/2025/Teslo%20AVONDALE%20COUNTRY%20ESTATE%20404803%20CF%20CD%2068303%2011%205%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/404803/enforcement%20letters/2025/Teslo%20AVONDALE%20COUNTRY%20ESTATE%20404803%20CF%20CD%2068303%2011%205%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2238 Prestige Senior Living Monticello Park

- facility_id: `3f66e1a3-02ef-46d3-8ffb-c2832a258eb9`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-11-07, 2026-01-28.
- after sentence: Washington DSHS imposed civil fines on 2025-11-07 and 2026-01-28.
- before: Washington DSHS imposed 2 civil fines on 2025-11-07, 2026-01-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2238/enforcement%20letters/2025/Prestige%20Senior%20Living%20Monticello%20Park%202238%20CF%20CD%2067318%2010%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2238/enforcement%20letters/2026/Prestige%20Senior%20Living%20Monticello%20Park%202238%20CF%20CD%2070299%201%2021%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-07 and 2026-01-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2238/enforcement%20letters/2025/Prestige%20Senior%20Living%20Monticello%20Park%202238%20CF%20CD%2067318%2010%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2238/enforcement%20letters/2026/Prestige%20Senior%20Living%20Monticello%20Park%202238%20CF%20CD%2070299%201%2021%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2462 Avamere at Englewood Heights Memory Care

- facility_id: `4124e37d-fe7e-4dd3-985e-cea3eaf84ecc`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-05-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2462/investigations/2023/R%20Avamere%20at%20Englewood%20Heights%20Memory%20Care%20Complaint%2010-19-2023%20-%20EL.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2462/investigations/2026/R%20Avamere%20at%20Englewood%20Heights%20Memory%20Care%2072591%2076929-ew.pdf). As of 2026-11-22.

### 1700 Brookdale Alderwood

- facility_id: `4152c3df-a234-4523-9800-448837bb81f5`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-11-18.
- after sentence: Washington DSHS imposed civil fines on 2024-11-18.
- before: Washington DSHS imposed a civil fine on 2024-11-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1700/enforcement%20letters/2024/Brookdale%20Alderwood%201700%20CF%20CD%2048911%20-%2011%2012%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-11-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1700/enforcement%20letters/2024/Brookdale%20Alderwood%201700%20CF%20CD%2048911%20-%2011%2012%202024.pdf). As of 2026-11-22.

### 2494 Olympics West Senior Living

- facility_id: `41695b46-c63b-4a9a-9612-73822782a76d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-05-02, 2025-11-20, 2025-12-11.
- after sentence: Washington DSHS imposed civil fines on 2024-05-02, 2025-11-20 and 2025-12-11.
- before: Washington DSHS imposed 5 civil fines on 2024-05-02, 2025-11-20, 2025-12-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2024/Olympics%20West%20Senior%20Living%202494%20%28CF%29%20CD%2039899%20-%2004%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2025/Olympics%20West%20Senior%20Living%202494%20CF%20CD%2068356%2011%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2025/Olympics%20West%20Senior%20Living%202494%20CF%20CD%2069428%2012%204%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-02, 2025-11-20 and 2025-12-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2024/Olympics%20West%20Senior%20Living%202494%20%28CF%29%20CD%2039899%20-%2004%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2025/Olympics%20West%20Senior%20Living%202494%20CF%20CD%2068356%2011%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2494/enforcement%20letters/2025/Olympics%20West%20Senior%20Living%202494%20CF%20CD%2069428%2012%204%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1921 EVERETT PLAZA

- facility_id: `41ffdccc-5067-4eca-b4be-cad30fb12699`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-04-03.
- after sentence: Washington DSHS imposed civil fines on 2025-04-03.
- before: Washington DSHS imposed a civil fine on 2025-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1921/enforcement%20letters/2025/EVERETT%20PLAZA%201921%20CF%20CD%2056143%203%2024%2025.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2025-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1921/enforcement%20letters/2025/EVERETT%20PLAZA%201921%20CF%20CD%2056143%203%2024%2025.pdf). As of 2026-12-27.

### 2464 Sunrise of Redmond

- facility_id: `435a53d5-80d2-442a-9c1b-34df41346efa`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-04-01, 2025-05-30, 2025-09-03.
- after sentence: Washington DSHS imposed civil fines on 2025-04-01, 2025-05-30 and 2025-09-03.
- before: Washington DSHS imposed 4 civil fines on 2025-04-01, 2025-05-30, 2025-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2056494%203%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2059676%205%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2063673%208%2020%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-01, 2025-05-30 and 2025-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2056494%203%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2059676%205%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2464/enforcement%20letters/2025/Sunrise%20of%20Redmond%202464%20CF%20CD%2063673%208%2020%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2175 Allegiance Supported Living

- facility_id: `43b20564-0d80-4c7c-a081-8bbc30f3b73d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-11-04, 2026-05-26.
- after sentence: Washington DSHS imposed civil fines on 2024-11-04 and 2026-05-26.
- before: Washington DSHS imposed 3 civil fines on 2024-11-04, 2026-05-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2175/enforcement%20letters/2024/Allegiance%20Supported%20Living%202175%20CF%20CD%2049061%20-%2010%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2175/enforcement%20letters/2026/Allegiance%20Supported%20Living%202175%20CF%20CD%2076338%205%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-04 and 2026-05-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2175/enforcement%20letters/2024/Allegiance%20Supported%20Living%202175%20CF%20CD%2049061%20-%2010%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2175/enforcement%20letters/2026/Allegiance%20Supported%20Living%202175%20CF%20CD%2076338%205%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2586 Aegis Living Kirkland Waterfront

- facility_id: `43e3978c-8a90-4705-8a0b-2a17077860b8`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-02-19.
- after sentence: Washington DSHS imposed civil fines on 2026-02-19.
- before: Washington DSHS imposed a civil fine on 2026-02-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2586/enforcement%20letters/2026/Aegis%20Living%20Kirkland%20Waterfront%202586%20CF%20CD%2072593%202%2011%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-02-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2586/enforcement%20letters/2026/Aegis%20Living%20Kirkland%20Waterfront%202586%20CF%20CD%2072593%202%2011%2026.pdf). As of 2026-11-22.

### 2681 6 Stars Healthcare LLC

- facility_id: `44230130-23c2-4755-b7b1-8718f052fae9`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-02-25.
- after sentence: Washington DSHS imposed civil fines on 2025-02-25.
- before: Washington DSHS imposed a civil fine on 2025-02-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2681/enforcement%20letters/2025/6%20Stars%20Healthcare%20LLC%202681%20CF%20CD%2054645%20-%202%2011%202025.pdf). As of 2026-12-13.
- after: Washington DSHS imposed civil fines on 2025-02-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2681/enforcement%20letters/2025/6%20Stars%20Healthcare%20LLC%202681%20CF%20CD%2054645%20-%202%2011%202025.pdf). As of 2026-12-13.

### 2229 CHATEAU PACIFIC RETIREMENT COMMUNITY

- facility_id: `460a85bd-244c-4062-ba94-69229801b1c1`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-02-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-03-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-02-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2229/inspections/2024/R%20CHATEAU%20PACIFIC%20RETIREMENT%20COMMUNITY%20Inspection%2012-21-2023%20-%20bm.pdf). As of 2026-12-27.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-03-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2229/investigations/2024/R%20CHATEAU%20PACIFIC%20RETIREMENT%20COMMUNITY%20Complaint%2001-18-2024%20-%20EL.pdf). As of 2026-12-27.

### 2067 CHRISTOPHER HOUSE

- facility_id: `47306b62-3273-4cf8-8d2a-9485acf7f200`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-04-14.
- after sentence: Washington DSHS imposed civil fines on 2025-04-14.
- before: Washington DSHS imposed 3 civil fines on 2025-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2067/enforcement%20letters/2025/CHRISTOPHER%20HOUSE%202067%20CF%20CD%2056502%204%202%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2067/enforcement%20letters/2025/CHRISTOPHER%20HOUSE%202067%20CF%20CD%2056502%204%202%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 958 Covenant Living West

- facility_id: `4754ce32-3602-4c99-a3ff-87e1f32c7bbd`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-08-21.
- after sentence: Washington DSHS imposed civil fines on 2024-08-21.
- before: Washington DSHS imposed 3 civil fines on 2024-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/958/enforcement%20letters/2024/Covenant%20Living%20West%20958%20CF%20CD%2044945%20-%2008%2007%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/958/enforcement%20letters/2024/Covenant%20Living%20West%20958%20CF%20CD%2044945%20-%2008%2007%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2689 Aegis Living Ballard

- facility_id: `477bb909-ad1f-49c1-a799-5842b86b3819`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-10-16.
- after sentence: Washington DSHS imposed civil fines on 2026-10-16.
- before: Washington DSHS imposed a civil fine on 2026-10-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2689/enforcement%20letters/2026/Aegis%20Living%20Ballard%202689%20CF%20CD%2083894%2010%206%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-10-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2689/enforcement%20letters/2026/Aegis%20Living%20Ballard%202689%20CF%20CD%2083894%2010%206%2026.pdf). As of 2026-11-22.

### 2321 Bonaventure of Salmon Creek

- facility_id: `479cb425-f762-4d15-9cc3-6bf29f6cb773`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 14 civil fines on 2024-01-09, 2024-04-29, 2024-11-21, 2025-01-21, 2026-06-05, 2026-07-08, 2026-09-16.
- after sentence: Washington DSHS imposed civil fines on 2024-01-09, 2024-04-29, 2024-11-21, 2025-01-21, 2026-06-05, 2026-07-08 and 2026-09-16.
- before: Washington DSHS imposed 14 civil fines on 2024-01-09, 2024-04-29, 2024-11-21, 2025-01-21, 2026-06-05, 2026-07-08, 2026-09-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20%28CF%29%201%203%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20%28CF%29%20CD%2037384%20-%2004%2018%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2049773%20-%2011%2007%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2025/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2052136%20-%2001%2009%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2076709%205%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2079065%207%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2082912%209%202%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-09, 2024-04-29, 2024-11-21, 2025-01-21, 2026-06-05, 2026-07-08 and 2026-09-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20%28CF%29%201%203%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20%28CF%29%20CD%2037384%20-%2004%2018%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2024/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2049773%20-%2011%2007%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2025/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2052136%20-%2001%2009%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2076709%205%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2079065%207%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2321/enforcement%20letters/2026/Bonaventure%20of%20Salmon%20Creek%202321%20CF%20CD%2082912%209%202%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2536 Three Rivers Place Senior Living

- facility_id: `483e846e-27da-4227-adf0-fb3481d4eec3`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2025-04-14, 2025-06-10, 2025-07-23, 2025-07-28.
- after sentence: Washington DSHS imposed civil fines on 2025-04-14, 2025-06-10 and 2025-07-23.
- before: Washington DSHS imposed 6 civil fines on 2025-04-14, 2025-06-10, 2025-07-23, 2025-07-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2056128%204%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2058904%205%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2062294%207%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20Recission%20of%20CF%20CD%2062294%207%2011%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-14, 2025-06-10 and 2025-07-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2056128%204%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2058904%205%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2536/enforcement%20letters/2025/Three%20Rivers%20Place%20Senior%20Living%202536%20CF%20CD%2062294%207%2011%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2436 Madison House

- facility_id: `48cc09f4-ba39-4737-a4f1-0590f11fa66f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-04-26.
- after sentence: Washington DSHS imposed civil fines on 2024-04-26.
- before: Washington DSHS imposed 2 civil fines on 2024-04-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2436/enforcement%20letters/2024/Madison%20House%202436%20%28CF%29%20CD%2039742%20-%2004%2018%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2436/enforcement%20letters/2024/Madison%20House%202436%20%28CF%29%20CD%2039742%20-%2004%2018%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2319 Brookdale West Seattle

- facility_id: `49b1b328-8fe4-4586-9245-0a66525a2cb5`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-10-01.
- after sentence: Washington DSHS imposed civil fines on 2025-10-01.
- before: Washington DSHS imposed a civil fine on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2319/enforcement%20letters/2025/Brookdale%20West%20Seattle%202319%20CF%20CD%2065573%209%2025%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2319/enforcement%20letters/2025/Brookdale%20West%20Seattle%202319%20CF%20CD%2065573%209%2025%2025.pdf). As of 2026-12-06.

### 754532 Arcadia46 LLC

- facility_id: `49d703d3-8e17-4789-9b52-976a50808c40`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754532/inspections/2023/R%20Arcadia46%20LLC%20Inspection%2010-26-2023-ew.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754532/inspections/2025/R%20Arcadia46%20LLC%2058831%2062005%20-%20AC.pdf). As of 2026-11-22.

### 1913 SPRING CREEK RETIREMENT & ASSISTED LIVING COMMUNITY

- facility_id: `4a36c8f3-e965-4d3c-aad5-c7d7f995e8a6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2024-12-09, 2024-12-19, 2025-04-10, 2025-07-25.
- after sentence: Washington DSHS imposed civil fines on 2024-12-09, 2024-12-19, 2025-04-10 and 2025-07-25.
- before: Washington DSHS imposed 7 civil fines on 2024-12-09, 2024-12-19, 2025-04-10, 2025-07-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2024/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2050624%20-%2011%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2024/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2049217%20-%2012%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2025/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2055572%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2025/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2061478%207%2015%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-12-09, 2024-12-19, 2025-04-10 and 2025-07-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2024/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2050624%20-%2011%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2024/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2049217%20-%2012%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2025/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2055572%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1913/enforcement%20letters/2025/SPRING%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201913%20CF%20CD%2061478%207%2015%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755629 B2 AFH Care LLC

- facility_id: `4b2f2c33-3b71-4d9b-a84e-c429375a6bf9`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-06-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-11-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-06-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755629/investigations/2024/R%20B2%20AFH%20Care%20LLC%20Complaint%2003-27-2024%20-SW.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-11-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755629/investigations/2024/R%20B2%20AFH%20Care%20LLC%20Complaint%2010-15-2024-ew.pdf). As of 2026-11-22.

### 758036 Asante AFH LLC

- facility_id: `4b58428d-1d60-4c69-8a35-0d77c98700a7`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-10-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758036/investigations/2025/R%20Asante%20AFH%20LLC%2065651%2066927%20-%20SW.pdf). As of 2026-11-22.
- after: (no banner)

### 757030 Blue Orchid Adult Family Home

- facility_id: `4c0b1acd-a48e-4aee-acde-5ea9828862db`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-02-20, 2025-05-02.
- after sentence: Washington DSHS imposed civil fines on 2025-02-20 and 2025-05-02.
- before: Washington DSHS imposed 2 civil fines on 2025-02-20, 2025-05-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757030/enforcement%20letters/2025/Ware%20Blue%20Orchid%20Adult%20Family%20Home%20757030%20CF%20CD%2054718%202%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757030/enforcement%20letters/2025/Ware%20Blue%20Orchid%20Adult%20Family%20Home%20757030%20CF%20CD%2058372%204%2023%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-02-20 and 2025-05-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757030/enforcement%20letters/2025/Ware%20Blue%20Orchid%20Adult%20Family%20Home%20757030%20CF%20CD%2054718%202%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757030/enforcement%20letters/2025/Ware%20Blue%20Orchid%20Adult%20Family%20Home%20757030%20CF%20CD%2058372%204%2023%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2695 Vineyard Park of Bremerton

- facility_id: `4ee618db-ffd9-4fb2-b45f-84fc2f338da6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-11-21, 2025-01-14.
- after sentence: Washington DSHS imposed civil fines on 2024-11-21 and 2025-01-14.
- before: Washington DSHS imposed 2 civil fines on 2024-11-21, 2025-01-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2695/enforcement%20letters/2024/Vineyard%20Park%20of%20Bremerton%202695%20CF%20CD%2046959%20-%2011%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2695/enforcement%20letters/2025/Vineyard%20Park%20of%20Bremerton%202695%20CF%20CD%2050937%20-%2001%2008%202025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-21 and 2025-01-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2695/enforcement%20letters/2024/Vineyard%20Park%20of%20Bremerton%202695%20CF%20CD%2046959%20-%2011%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2695/enforcement%20letters/2025/Vineyard%20Park%20of%20Bremerton%202695%20CF%20CD%2050937%20-%2001%2008%202025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2141 Alpine Way Retirement Apartments

- facility_id: `5019f7d7-5f1a-4d55-a904-d081e641b90e`
- tier stored 2, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed 2 civil fines on 2024-05-08, 2025-09-03.
- after sentence: (no banner)
- before: Washington DSHS imposed 2 civil fines on 2024-05-08, 2025-09-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2141/enforcement%20letters/2024/Alpine%20Way%20Retirement%20Apartments%202141%20%28CF%29%20CD%2040253%20-%2004%2025%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2141/enforcement%20letters/2025/Alpine%20Way%20Retirement%20Apartments%202141%20CF%20CD%2064415%208%2020%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: (no banner)

### 2160 Spring Ridge Retirement, LLC

- facility_id: `50343f4e-2b22-4b6e-bb5b-8e2f19ccdcc5`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-04-05, 2024-06-26.
- after sentence: Washington DSHS imposed civil fines on 2024-04-05 and 2024-06-26.
- before: Washington DSHS imposed 2 civil fines on 2024-04-05, 2024-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2160/enforcement%20letters/2024/Spring%20Ridge%20Retirement%2C%20LLC%202160%20%28CF%29%20CD%2035085%20-%2004%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2160/enforcement%20letters/2024/Spring%20Ridge%20Retirement%2C%20LLC%202160%20%28CF%29%20CD%2039424%20-%2006%2012%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-05 and 2024-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2160/enforcement%20letters/2024/Spring%20Ridge%20Retirement%2C%20LLC%202160%20%28CF%29%20CD%2035085%20-%2004%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2160/enforcement%20letters/2024/Spring%20Ridge%20Retirement%2C%20LLC%202160%20%28CF%29%20CD%2039424%20-%2006%2012%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2143 San Juan Villa

- facility_id: `51a0561a-153d-42ce-a793-91e71eb1b935`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-02-05.
- after sentence: Washington DSHS imposed civil fines on 2025-02-05.
- before: Washington DSHS imposed a civil fine on 2025-02-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2143/enforcement%20letters/2025/San%20Juan%20Villa%202143%20CF%20CD%2053546%20-%201%2024%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-02-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2143/enforcement%20letters/2025/San%20Juan%20Villa%202143%20CF%20CD%2053546%20-%201%2024%2025.pdf). As of 2026-11-22.

### 2548 Jefferson House Memory Care Community

- facility_id: `53828d88-f94e-447a-8402-5bf9d09e497c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-04-02.
- after sentence: Washington DSHS imposed civil fines on 2026-04-02.
- before: Washington DSHS imposed a civil fine on 2026-04-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2548/enforcement%20letters/2026/Jefferson%20House%20Memory%20Care%20Community%202548%20CF%20CD%2074388%203%2026%2026.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2026-04-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2548/enforcement%20letters/2026/Jefferson%20House%20Memory%20Care%20Community%202548%20CF%20CD%2074388%203%2026%2026.pdf). As of 2026-12-06.

### 755227 Bluebird AFH

- facility_id: `555dd605-5376-4bf8-875d-a99f59f3d34d`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-05-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755227/inspections/2025/R%20Bluebird%20AFH%2057806%2059963%20-%20SW.pdf). As of 2026-11-22.
- after: (no banner)

### 2638 Parkside Retirement Community

- facility_id: `55f2db06-a441-4fd2-b479-c95772f21b32`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2025-08-06, 2025-11-19.
- after sentence: Washington DSHS imposed civil fines on 2025-08-06 and 2025-11-19.
- before: Washington DSHS imposed 7 civil fines on 2025-08-06, 2025-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2638/enforcement%20letters/2025/Parkside%20Retirement%20Community%202638%20CF%20CD%2063062%207%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2638/enforcement%20letters/2025/Parkside%20Retirement%20Community%202638%20Amended%20CF%20CD%2063062%207%2024%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-06 and 2025-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2638/enforcement%20letters/2025/Parkside%20Retirement%20Community%202638%20CF%20CD%2063062%207%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2638/enforcement%20letters/2025/Parkside%20Retirement%20Community%202638%20Amended%20CF%20CD%2063062%207%2024%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2521 Murano Senior Living

- facility_id: `57c2f537-b8b5-4977-bfdc-c28f5b3f6d5a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-12-10.
- after sentence: Washington DSHS imposed civil fines on 2024-12-10.
- before: Washington DSHS imposed a civil fine on 2024-12-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2521/enforcement%20letters/2024/Murano%20Senior%20Living%202521%20CF%20CD%2050886%20-%2012%2002%202024.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2024-12-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2521/enforcement%20letters/2024/Murano%20Senior%20Living%202521%20CF%20CD%2050886%20-%2012%2002%202024.pdf). As of 2026-11-29.

### 2334 COVENTRY HOUSE

- facility_id: `59173cd3-507d-4c35-b1bf-8a7141804f95`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-03-07, 2025-11-17.
- after sentence: Washington DSHS imposed civil fines on 2024-03-07 and 2025-11-17.
- before: Washington DSHS imposed 2 civil fines on 2024-03-07, 2025-11-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2334/enforcement%20letters/2024/Coventry%20House%202334%20%28CF%29%20CD%2037458%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2334/enforcement%20letters/2025/COVENTRY%20HOUSE%202334%20CF%20CD%2068228%2011%206%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-07 and 2025-11-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2334/enforcement%20letters/2024/Coventry%20House%202334%20%28CF%29%20CD%2037458%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2334/enforcement%20letters/2025/COVENTRY%20HOUSE%202334%20CF%20CD%2068228%2011%206%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2609 Centralia Point Assisted Living and Memory Care

- facility_id: `597ea312-6fdf-4a75-adc3-0b844bd58021`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 12 civil fines on 2024-07-10, 2024-07-10, 2024-10-08, 2024-12-20, 2025-06-03, 2026-04-16, 2026-05-20, 2026-10-28.
- after sentence: Washington DSHS imposed civil fines on 2024-07-10, 2024-07-10, 2024-10-08, 2024-12-20, 2025-06-03, 2026-04-16, 2026-05-20 and 2026-10-28.
- before: Washington DSHS imposed 12 civil fines on 2024-07-10, 2024-07-10, 2024-10-08, 2024-12-20, 2025-06-03, 2026-04-16, 2026-05-20, 2026-10-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2041791%20-%2006%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2043233%20-%2006%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2046617%20-09%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2051373%20-%2012%2009%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2025/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2058839%205%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2075642%204%209%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2076179%205%2011%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2084739%2010%2016%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-07-10, 2024-07-10, 2024-10-08, 2024-12-20, 2025-06-03, 2026-04-16, 2026-05-20 and 2026-10-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2041791%20-%2006%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2043233%20-%2006%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2046617%20-09%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2024/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2051373%20-%2012%2009%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2025/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2058839%205%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2075642%204%209%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2076179%205%2011%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2609/enforcement%20letters/2026/Centralia%20Point%20Assisted%20Living%20and%20Memory%20Care%202609%20CF%20CD%2084739%2010%2016%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755471 Banna Homes

- facility_id: `59c4f4c9-19f9-4ec7-9c75-cd60380eb670`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2024-12-06 and lifted them on 2025-02-10, and imposed 1 civil fine on 2025-11-25.
- after sentence: Washington DSHS placed conditions on the license on 2024-12-06 and lifted effective 2025-02-05 (letter dated 2025-02-10). Washington DSHS imposed civil fines on 2025-11-25.
- before: Washington DSHS placed conditions on the license on 2024-12-06 and lifted them on 2025-02-10, and imposed 1 civil fine on 2025-11-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2024/Ceesay%20-%20Banna%20Homes%20755471%20Cond%20CD%2047657%20-%2012%2004%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2025/Ceesay%20Banna%20Homes%20755471%20Lift%20Cond%20CD%2047657%202%2005%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2025/Ceesay%20Banna%20Homes%20755471%20CF%20CD%2068486%2011%2019%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2024-12-06 and lifted effective 2025-02-05 (letter dated 2025-02-10). Washington DSHS imposed civil fines on 2025-11-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2024/Ceesay%20-%20Banna%20Homes%20755471%20Cond%20CD%2047657%20-%2012%2004%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2025/Ceesay%20Banna%20Homes%20755471%20Lift%20Cond%20CD%2047657%202%2005%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755471/enforcement%20letters/2025/Ceesay%20Banna%20Homes%20755471%20CF%20CD%2068486%2011%2019%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1698 Brookdale Nine Mile

- facility_id: `5aa3ee41-3c22-477b-8785-ac774decd42e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-05-23, 2025-03-27, 2026-06-11.
- after sentence: Washington DSHS imposed civil fines on 2024-05-23, 2025-03-27 and 2026-06-11.
- before: Washington DSHS imposed 3 civil fines on 2024-05-23, 2025-03-27, 2026-06-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2024/Brookdale%20Nine%20Mile%201698%20%28CF%29%20CD%2040634%20-%2005%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2025/Brookdale%20Nine%20Mile%201698%20CF%20CD%2056318%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2026/Brookdale%20Nine%20Mile%201698%20CF%20CD%2078098%205%2029%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-23, 2025-03-27 and 2026-06-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2024/Brookdale%20Nine%20Mile%201698%20%28CF%29%20CD%2040634%20-%2005%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2025/Brookdale%20Nine%20Mile%201698%20CF%20CD%2056318%203%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1698/enforcement%20letters/2026/Brookdale%20Nine%20Mile%201698%20CF%20CD%2078098%205%2029%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756206 Bothell Adult Family Home 4

- facility_id: `5ad7aa45-a422-426f-b680-ef7327368c65`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-06-23.
- after sentence: Washington DSHS imposed civil fines on 2026-06-23.
- before: Washington DSHS imposed 2 civil fines on 2026-06-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756206/enforcement%20letters/2026/Hamisi%20Bothell%20Adult%20Family%20Home%204%20756206%20CF%20CD%2078866%206%2016%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-06-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756206/enforcement%20letters/2026/Hamisi%20Bothell%20Adult%20Family%20Home%204%20756206%20CF%20CD%2078866%206%2016%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756517 American Heroes Adult Family Home LLC

- facility_id: `5bcf8728-6982-43d3-90e6-7ff744109157`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-09-08.
- after sentence: Washington DSHS imposed civil fines on 2025-09-08.
- before: Washington DSHS imposed a civil fine on 2025-09-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756517/enforcement%20letters/2025/MICHENGI%20American%20Heroes%20Adult%20Family%20Home%20LLC%20756517%20CF%20CD%2064111%208%2028%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-09-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756517/enforcement%20letters/2025/MICHENGI%20American%20Heroes%20Adult%20Family%20Home%20LLC%20756517%20CF%20CD%2064111%208%2028%2025.pdf). As of 2026-11-22.

### 2556 Sycamore Glen at Quail Hollow

- facility_id: `5decc222-7dfc-4e44-be7f-586aa6547846`
- tier stored 1, main 1, branch 1
- review_status: pending
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-10-23, and placed conditions on the license on 2026-10-23.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-10-23. Washington DSHS placed conditions on the license on 2026-10-23.
- before: Washington DSHS issued a Stop Placement order on 2026-10-23, and placed conditions on the license on 2026-10-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2556/enforcement%20letters/2026/Sycamore%20Glen%20at%20Quail%20Hollow%202556%20Cont%20SP%20and%20Cond%20CD%2081737%2010%209%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-10-23. Washington DSHS placed conditions on the license on 2026-10-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2556/enforcement%20letters/2026/Sycamore%20Glen%20at%20Quail%20Hollow%202556%20Cont%20SP%20and%20Cond%20CD%2081737%2010%209%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2366 Brookdale Courtyard Puyallup

- facility_id: `5e00b9cf-a84f-4603-aa95-8e6817628816`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-05.
- after sentence: Washington DSHS imposed civil fines on 2025-03-05.
- before: Washington DSHS imposed a civil fine on 2025-03-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2366/enforcement%20letters/2025/Brookdale%20Courtyard%20Puyallup%202366%20CF%20CD%2052275%20-%202%2020%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-03-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2366/enforcement%20letters/2025/Brookdale%20Courtyard%20Puyallup%202366%20CF%20CD%2052275%20-%202%2020%2025.pdf). As of 2026-12-06.

### 755245 Beacons of Hope Adult Family Home One LLC

- facility_id: `5ef638d2-97d8-4781-8a6d-735c7c59dc98`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2025-07-14 and lifted it on 2025-11-12, and placed conditions on the license on 2025-07-14 and lifted them on 2025-11-12.
- after sentence: Washington DSHS issued a Stop Placement order on 2025-07-14 and lifted effective 2025-08-28 (letter dated 2025-11-12). Washington DSHS placed conditions on the license on 2025-07-14 and lifted effective 2025-08-28 (letter dated 2025-11-12).
- before: Washington DSHS issued a Stop Placement order on 2025-07-14 and lifted it on 2025-11-12, and placed conditions on the license on 2025-07-14 and lifted them on 2025-11-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755245/enforcement%20letters/2025/KINYANJUI%20Beacons%20of%20Hope%20Adult%20Family%20Home%20One%20LLC%20%20755245%20Cond%20-%20SPCD%2061894%20%20%207%201%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755245/enforcement%20letters/2025/KINYANJUI%20Beacons%20of%20Hope%20Adult%20Family%20Home%20One%20LLC%20755245%20Lift%20SP%20and%20Lift%20Cond%20CD%2061894%208%2028%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2025-07-14 and lifted effective 2025-08-28 (letter dated 2025-11-12). Washington DSHS placed conditions on the license on 2025-07-14 and lifted effective 2025-08-28 (letter dated 2025-11-12). Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755245/enforcement%20letters/2025/KINYANJUI%20Beacons%20of%20Hope%20Adult%20Family%20Home%20One%20LLC%20%20755245%20Cond%20-%20SPCD%2061894%20%20%207%201%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755245/enforcement%20letters/2025/KINYANJUI%20Beacons%20of%20Hope%20Adult%20Family%20Home%20One%20LLC%20755245%20Lift%20SP%20and%20Lift%20Cond%20CD%2061894%208%2028%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755723 Assurecare Adult Home

- facility_id: `5f3cb62d-4b15-4094-867d-9407ac3166b7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-05-05.
- after sentence: Washington DSHS imposed civil fines on 2026-05-05.
- before: Washington DSHS imposed 2 civil fines on 2026-05-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755723/enforcement%20letters/2026/Macandog%20Assurecare%20Adult%20Home%20755723%20CF%20CD%2076322%204%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755723/enforcement%20letters/2026/Macandog%20Assurecare%20Adult%20Home%20755723%20CF%20CD%2076322%204%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1186 NIKKEI MANOR

- facility_id: `60121a4c-cf10-44e5-8186-6ee9ecb9529c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2024-03-20, 2025-06-16, 2025-08-25, 2025-10-01.
- after sentence: Washington DSHS imposed civil fines on 2024-03-20, 2025-06-16, 2025-08-25 and 2025-10-01.
- before: Washington DSHS imposed 6 civil fines on 2024-03-20, 2025-06-16, 2025-08-25, 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2024/Nikkei%20Manor%201186%20%28CF%29%20CD%2037227%20-%2003%2008%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2059984%206%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2063576%208%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2065133%209%2022%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-20, 2025-06-16, 2025-08-25 and 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2024/Nikkei%20Manor%201186%20%28CF%29%20CD%2037227%20-%2003%2008%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2059984%206%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2063576%208%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1186/enforcement%20letters/2025/NIKKEI%20MANOR%201186%20CF%20CD%2065133%209%2022%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2185 Victoria Place

- facility_id: `60a5c196-0624-4924-a5c2-d4e4050e2529`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2025-01-16 and lifted it on 2025-03-05, and imposed 12 civil fines on 2025-01-16, 2025-03-05, 2025-05-05, 2026-10-22.
- after sentence: Washington DSHS issued a Stop Placement order on 2025-01-16 and lifted effective 2025-03-04 (letter dated 2025-03-05). Washington DSHS imposed civil fines on 2025-01-16, 2025-03-05, 2025-05-05 and 2026-10-22.
- before: Washington DSHS issued a Stop Placement order on 2025-01-16 and lifted it on 2025-03-05, and imposed 12 civil fines on 2025-01-16, 2025-03-05, 2025-05-05, 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20Cont%20SP%20and%20CF%20CD%2051633%20-%2001%2002%202025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20Lift%20SP%20CD%2054906%20-%203%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20CF%20CD%2054906%20-%202%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20CF%20CD%2057934%204%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2026/Victoria%20Place%202185%20CF%20CD%2085186%2010%2014%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2025-01-16 and lifted effective 2025-03-04 (letter dated 2025-03-05). Washington DSHS imposed civil fines on 2025-01-16, 2025-03-05, 2025-05-05 and 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20Cont%20SP%20and%20CF%20CD%2051633%20-%2001%2002%202025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20Lift%20SP%20CD%2054906%20-%203%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20CF%20CD%2054906%20-%202%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2025/Victoria%20Place%202185%20CF%20CD%2057934%204%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2185/enforcement%20letters/2026/Victoria%20Place%202185%20CF%20CD%2085186%2010%2014%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2555 Bonaventure of Puyallup

- facility_id: `60c1fe25-86d4-4fff-b1e4-32b11ae56128`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-04-03.
- after sentence: Washington DSHS imposed civil fines on 2024-04-03.
- before: Washington DSHS imposed a civil fine on 2024-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2555/enforcement%20letters/2024/Bonaventure%20of%20Puyallup%202555%20%28CF%29%20CD%2034799%20-%2003%2028%2024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2555/enforcement%20letters/2024/Bonaventure%20of%20Puyallup%202555%20%28CF%29%20CD%2034799%20-%2003%2028%2024.pdf). As of 2026-12-06.

### 2682 Avista Senior Living Yakima

- facility_id: `6321f6d5-8fdd-45a1-a4a6-a5c749f7413f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-07-21, 2026-10-01.
- after sentence: Washington DSHS imposed civil fines on 2025-07-21 and 2026-10-01.
- before: Washington DSHS imposed 2 civil fines on 2025-07-21, 2026-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2682/enforcement%20letters/2025/Avista%20Senior%20Living%20Yakima%202682%20CF%20CD%2060203%207%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2682/enforcement%20letters/2026/Avista%20Senior%20Living%20Yakima%202682%20CF%20CD%2082848%209%2022%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-07-21 and 2026-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2682/enforcement%20letters/2025/Avista%20Senior%20Living%20Yakima%202682%20CF%20CD%2060203%207%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2682/enforcement%20letters/2026/Avista%20Senior%20Living%20Yakima%202682%20CF%20CD%2082848%209%2022%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 128 THE KENNEY

- facility_id: `63d78e90-c160-4817-a08d-ff3037dc9859`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-01-16.
- after sentence: Washington DSHS imposed civil fines on 2024-01-16.
- before: Washington DSHS imposed a civil fine on 2024-01-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/128/enforcement%20letters/2024/The%20Kenney%20128%20%28CF%29%20CD%2033255%20-%201%2005%202024.pdf). As of 2026-12-20.
- after: Washington DSHS imposed civil fines on 2024-01-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/128/enforcement%20letters/2024/The%20Kenney%20128%20%28CF%29%20CD%2033255%20-%201%2005%202024.pdf). As of 2026-12-20.

### 2750 Magnolia Assisted Living

- facility_id: `6457d6fb-3573-4bea-97f3-8b3defe54bcf`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-08-29, 2025-12-01, 2026-11-06.
- after sentence: Washington DSHS imposed civil fines on 2025-08-29, 2025-12-01 and 2026-11-06.
- before: Washington DSHS imposed 3 civil fines on 2025-08-29, 2025-12-01, 2026-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2025/Magnolia%20Assisted%20Living%202750%20CF%20CD%2064109%208%2018%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2025/Magnolia%20Assisted%20Living%202750%20CF%20CD%2068255%2011%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2026/Magnolia%20Assisted%20Living%202750%20CF%20CD%2084892%2010%2029%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-29, 2025-12-01 and 2026-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2025/Magnolia%20Assisted%20Living%202750%20CF%20CD%2064109%208%2018%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2025/Magnolia%20Assisted%20Living%202750%20CF%20CD%2068255%2011%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2750/enforcement%20letters/2026/Magnolia%20Assisted%20Living%202750%20CF%20CD%2084892%2010%2029%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2650 Magnolia Care

- facility_id: `647f32e2-7623-472a-bcdc-52aff57fb521`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-02-05, 2026-02-11, 2026-09-18.
- after sentence: Washington DSHS imposed civil fines on 2025-02-05, 2026-02-11 and 2026-09-18.
- before: Washington DSHS imposed 5 civil fines on 2025-02-05, 2026-02-11, 2026-09-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2025/Magnolia%20Care%202650%20CF%20CD%2053651%2001%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2026/Magnolia%20Care%202650%20CF%20CD%2071624%201%2030%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2026/Magnolia%20Care%202650%20CF%20CD%2083279%209%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-02-05, 2026-02-11 and 2026-09-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2025/Magnolia%20Care%202650%20CF%20CD%2053651%2001%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2026/Magnolia%20Care%202650%20CF%20CD%2071624%201%2030%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2650/enforcement%20letters/2026/Magnolia%20Care%202650%20CF%20CD%2083279%209%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2507 Merrill Gardens at Ballard

- facility_id: `64b0b571-2693-4196-b8cb-1bd7f3182bcc`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2507/inspections/2023/R%20Merrill%20Gardens%20at%20Ballard%20Inspection%2009-26-2023%20-%20EL.pdf). As of 2026-11-29.
- after: (no banner)

### 757168 Bakhita Adult Family Home LLC

- facility_id: `657f7b85-9579-4600-8702-21bb4a0f7aca`
- tier stored 1, main 1, branch 1
- review_status: approved
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2025-08-01, and issued a Stop Placement order on 2025-08-01.
- after sentence: Washington DSHS revoked the license on 2025-08-01. Washington DSHS issued a Stop Placement order on 2025-08-01.
- before: Washington DSHS revoked the license on 2025-08-01, and issued a Stop Placement order on 2025-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757168/enforcement%20letters/2025/Kinyanjui%20Bakhita%20Adult%20Family%20Home%20LLC%20%20757168%20Rev%20and%20Cont%20SP%20CD%2061901%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2025-08-01. Washington DSHS issued a Stop Placement order on 2025-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757168/enforcement%20letters/2025/Kinyanjui%20Bakhita%20Adult%20Family%20Home%20LLC%20%20757168%20Rev%20and%20Cont%20SP%20CD%2061901%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2471 Issaquah Memory Care

- facility_id: `6981155e-2d2a-49be-a39b-0e1b7e89d086`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-04-08, 2026-10-30.
- after sentence: Washington DSHS imposed civil fines on 2025-04-08 and 2026-10-30.
- before: Washington DSHS imposed 5 civil fines on 2025-04-08, 2026-10-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2471/enforcement%20letters/2025/Ciel%20Senior%20Living%20of%20Issaquah%202471%20CF%20CD%2056582%203%2027%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2471/enforcement%20letters/2026/Issaquah%20Memory%20Care%202471%20CF%20CD%2085342%2010%2020%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-08 and 2026-10-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2471/enforcement%20letters/2025/Ciel%20Senior%20Living%20of%20Issaquah%202471%20CF%20CD%2056582%203%2027%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2471/enforcement%20letters/2026/Issaquah%20Memory%20Care%202471%20CF%20CD%2085342%2010%2020%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1701 Brookdale Allenmore AL (WA)

- facility_id: `69b8666e-687d-43d5-a4bd-1db07bbe5df2`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-10-21, 2026-01-26.
- after sentence: Washington DSHS imposed civil fines on 2025-10-21 and 2026-01-26.
- before: Washington DSHS imposed 4 civil fines on 2025-10-21, 2026-01-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1701/enforcement%20letters/2025/Brookdale%20Allenmore%20AL%20WA%201701%20CF%20CD%2066535%2010%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1701/enforcement%20letters/2026/Brookdale%20Allenmore%20AL%20WA%201701%20CF%20CD%2071194%201%2014%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-10-21 and 2026-01-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1701/enforcement%20letters/2025/Brookdale%20Allenmore%20AL%20WA%201701%20CF%20CD%2066535%2010%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1701/enforcement%20letters/2026/Brookdale%20Allenmore%20AL%20WA%201701%20CF%20CD%2071194%201%2014%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1977 THE COTTAGES AT MILL CREEK

- facility_id: `6a90cf7d-230a-4cb7-afb6-c74a52953fa8`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 8 civil fines on 2024-01-18, 2024-03-29, 2024-07-15, 2025-04-17, 2026-04-09, 2026-07-01.
- after sentence: Washington DSHS imposed civil fines on 2024-01-18, 2024-03-29, 2024-07-15, 2025-04-17, 2026-04-09 and 2026-07-01.
- before: Washington DSHS imposed 8 civil fines on 2024-01-18, 2024-03-29, 2024-07-15, 2025-04-17, 2026-04-09, 2026-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2034076%20-%201%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2037196%20-%2003%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2043286%20-%2007%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2025/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2056588%204%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2026/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2074767%203%2031%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2026/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2078426%206%2025%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-18, 2024-03-29, 2024-07-15, 2025-04-17, 2026-04-09 and 2026-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2034076%20-%201%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2037196%20-%2003%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2024/The%20Cottages%20at%20Mill%20Creek%201977%20%28CF%29%20CD%2043286%20-%2007%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2025/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2056588%204%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2026/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2074767%203%2031%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1977/enforcement%20letters/2026/THE%20COTTAGES%20AT%20MILL%20CREEK%201977%20CF%20CD%2078426%206%2025%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 758094 Anita's Comfort Care Home II LLC

- facility_id: `6b31e941-af88-48cc-8cbc-3a20482f5bc4`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758094/inspections/2025/R%20Anitas%20Comfort%20Care%20Home%20II%20LLC%2068942%2070056%20-%20SW.pdf). As of 2026-11-22.
- after: (no banner)

### 2712 Colonial Vista Senior Living

- facility_id: `6b48230d-654d-4afc-a749-c64afb49ade2`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-11-24.
- after sentence: Washington DSHS imposed civil fines on 2025-11-24.
- before: Washington DSHS imposed 3 civil fines on 2025-11-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2712/enforcement%20letters/2025/Colonial%20Vista%20Senior%20Living%202712%20CF%20CD%2065207%2011%2013%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2712/enforcement%20letters/2025/Colonial%20Vista%20Senior%20Living%202712%20CF%20CD%2065207%2011%2013%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2375 ISLAND HOUSE

- facility_id: `6b565ee0-621f-4515-9949-4486bd9fd00a`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2024-03-27 and lifted it on 2024-04-23, and imposed 4 civil fines on 2024-03-27, 2024-03-28.
- after sentence: Washington DSHS issued a Stop Placement order on 2024-03-27 and lifted effective 2024-04-23 (letter dated 2024-04-23). Washington DSHS imposed civil fines on 2024-03-27 and 2024-03-28.
- before: Washington DSHS issued a Stop Placement order on 2024-03-27 and lifted it on 2024-04-23, and imposed 4 civil fines on 2024-03-27, 2024-03-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28SP%20and%20CF%29%20CD%2038197%20-%2003%2014%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28Lift%20SP%29%20CD%2038197%20-%2004%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28CF%29%20CD%2038293%20-%2003%2019%202024.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2024-03-27 and lifted effective 2024-04-23 (letter dated 2024-04-23). Washington DSHS imposed civil fines on 2024-03-27 and 2024-03-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28SP%20and%20CF%29%20CD%2038197%20-%2003%2014%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28Lift%20SP%29%20CD%2038197%20-%2004%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2375/enforcement%20letters/2024/Island%20House%202375%20%28CF%29%20CD%2038293%20-%2003%2019%202024.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1588 ARBOR RIDGE ASSISTED LIVING

- facility_id: `6d43f35a-3131-4782-8048-3e8eefb192b6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-07-22, 2025-10-03.
- after sentence: Washington DSHS imposed civil fines on 2025-07-22 and 2025-10-03.
- before: Washington DSHS imposed 2 civil fines on 2025-07-22, 2025-10-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1588/enforcement%20letters/2025/ARBOR%20RIDGE%20ASSISTED%20LIVING%201588%20CF%20CD%2061242%207%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1588/enforcement%20letters/2025/ARBOR%20RIDGE%20ASSISTED%20LIVING%201588%20CF%20CD%2064599%209%2024%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-07-22 and 2025-10-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1588/enforcement%20letters/2025/ARBOR%20RIDGE%20ASSISTED%20LIVING%201588%20CF%20CD%2061242%207%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1588/enforcement%20letters/2025/ARBOR%20RIDGE%20ASSISTED%20LIVING%201588%20CF%20CD%2064599%209%2024%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2453 Cedar Creek Memory Care Community

- facility_id: `6d4d29f5-a935-4066-bca1-3acf9cb52ba6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-01-09, 2026-11-13.
- after sentence: Washington DSHS imposed civil fines on 2024-01-09 and 2026-11-13.
- before: Washington DSHS imposed 5 civil fines on 2024-01-09, 2026-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2453/enforcement%20letters/2024/Cedar%20Creek%20Memory%20Care%20Community%202453%20%28CF%29%201%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2453/enforcement%20letters/2026/Cedar%20Creek%20Memory%20Care%20Community%202453%20CF%20CD%2085286%2011%203%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-09 and 2026-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2453/enforcement%20letters/2024/Cedar%20Creek%20Memory%20Care%20Community%202453%20%28CF%29%201%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2453/enforcement%20letters/2026/Cedar%20Creek%20Memory%20Care%20Community%202453%20CF%20CD%2085286%2011%203%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2246 The Cottage

- facility_id: `6d758ebb-4cf1-4254-aaaa-3f29d4d1e776`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-02-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-02-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2246/investigations/2025/R%20The%20Cottage%2037830%2054106-ew.pdf). As of 2026-12-06.
- after: (no banner)

### 2207 Milford House

- facility_id: `6e7b86fc-de0c-4260-9a24-7c450735d7ce`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-12-23.
- after sentence: Washington DSHS imposed civil fines on 2026-12-23.
- before: Washington DSHS imposed a civil fine on 2026-12-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2207/enforcement%20letters/2026/Milford%20House%202207%20CF%20CD%2087751%2012%2011%2026.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2026-12-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2207/enforcement%20letters/2026/Milford%20House%202207%20CF%20CD%2087751%2012%2011%2026.pdf). As of 2026-12-27.

### 2148 Beehive Retirement and Assisted Living Community

- facility_id: `6eb4a9a9-8120-4b9c-8503-3c54ccdd5817`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2024-05-24, 2025-01-03, 2025-02-25, 2025-04-30, 2026-09-10.
- after sentence: Washington DSHS imposed civil fines on 2024-05-24, 2025-01-03, 2025-02-25, 2025-04-30 and 2026-09-10.
- before: Washington DSHS imposed 6 civil fines on 2024-05-24, 2025-01-03, 2025-02-25, 2025-04-30, 2026-09-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2024/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20%28CF%29%20CD%2041257%20-%2005%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2051938%20-%2012%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2053718%20-%202%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2057884%204%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2026/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2079061%208%2017%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-24, 2025-01-03, 2025-02-25, 2025-04-30 and 2026-09-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2024/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20%28CF%29%20CD%2041257%20-%2005%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2051938%20-%2012%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2053718%20-%202%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2025/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2057884%204%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2148/enforcement%20letters/2026/Beehive%20Retirement%20and%20Assisted%20Living%20Community%202148%20CF%20CD%2079061%208%2017%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2658 Grand Manor Care, Inc

- facility_id: `6f165063-3f10-49c9-b709-3dd2a2860293`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-05-21, 2026-07-24.
- after sentence: Washington DSHS imposed civil fines on 2026-05-21 and 2026-07-24.
- before: Washington DSHS imposed 2 civil fines on 2026-05-21, 2026-07-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2658/enforcement%20letters/2026/Grand%20Manor%20Care%20Inc%202658%20CF%20CD%2076725%205%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2658/enforcement%20letters/2026/Grand%20Manor%20Care%20Inc%202658%20CF%20CD%2080289%207%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-21 and 2026-07-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2658/enforcement%20letters/2026/Grand%20Manor%20Care%20Inc%202658%20CF%20CD%2076725%205%2013%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2658/enforcement%20letters/2026/Grand%20Manor%20Care%20Inc%202658%20CF%20CD%2080289%207%2010%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2686 Cogir of Kirkland

- facility_id: `70680738-9c15-4260-ad67-cdd8c289d1dd`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2025-05-13, 2025-07-09, 2026-11-04, 2026-11-13.
- after sentence: Washington DSHS imposed civil fines on 2025-05-13, 2025-07-09, 2026-11-04 and 2026-11-13.
- before: Washington DSHS imposed 7 civil fines on 2025-05-13, 2025-07-09, 2026-11-04, 2026-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2025/Cogir%20of%20Kirkland%202686%20CF%20CD%2059030%205%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2025/Cogir%20of%20Kirkland%202686%20CF%20CD%2061475%206%2025%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2026/Cogir%20of%20Kirkland%202686%20CF%20CD%2085023%2010%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2026/Cogir%20of%20Kirkland%202686%20CF%20CD%2084824%2011%203%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-05-13, 2025-07-09, 2026-11-04 and 2026-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2025/Cogir%20of%20Kirkland%202686%20CF%20CD%2059030%205%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2025/Cogir%20of%20Kirkland%202686%20CF%20CD%2061475%206%2025%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2026/Cogir%20of%20Kirkland%202686%20CF%20CD%2085023%2010%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2686/enforcement%20letters/2026/Cogir%20of%20Kirkland%202686%20CF%20CD%2084824%2011%203%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 950 SUNSHINE TERRACE

- facility_id: `7074c3aa-2917-42d6-a49e-a4bbe6dac576`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2026-07-06, 2026-10-23, 2026-12-18.
- after sentence: Washington DSHS imposed civil fines on 2026-07-06, 2026-10-23 and 2026-12-18.
- before: Washington DSHS imposed 5 civil fines on 2026-07-06, 2026-10-23, 2026-12-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2077884%206%2025%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2084935%2010%2012%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2087153%2012%2010%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-07-06, 2026-10-23 and 2026-12-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2077884%206%2025%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2084935%2010%2012%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/950/enforcement%20letters/2026/SUNSHINE%20TERRACE%20950%20CF%20CD%2087153%2012%2010%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2128 FAIRFIELD CARE

- facility_id: `70b5010b-26cb-44b2-8214-0897bc8ee147`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-02-24.
- after sentence: Washington DSHS imposed civil fines on 2025-02-24.
- before: Washington DSHS imposed a civil fine on 2025-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2128/enforcement%20letters/2025/FAIRFIELD%20CARE%202128%20CF%20CD%2054650%20-%202%2011%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2128/enforcement%20letters/2025/FAIRFIELD%20CARE%202128%20CF%20CD%2054650%20-%202%2011%2025.pdf). As of 2026-12-06.

### 757936 Angelic St George L.L.C

- facility_id: `713e2d80-d402-4db4-874f-3b842c4c6b28`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-12-07.
- after sentence: Washington DSHS imposed civil fines on 2026-12-07.
- before: Washington DSHS imposed a civil fine on 2026-12-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757936/enforcement%20letters/2026/Njunge%20Angelic%20St%20George%20L.L.C%20757936%20CF%20CD%2087180%2012%202%2026.pdf). As of 2026-12-13.
- after: Washington DSHS imposed civil fines on 2026-12-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757936/enforcement%20letters/2026/Njunge%20Angelic%20St%20George%20L.L.C%20757936%20CF%20CD%2087180%2012%202%2026.pdf). As of 2026-12-13.

### 2631 Community Pride Ritzville LLC

- facility_id: `718a467f-4000-4707-9cce-ea56819e1045`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2026-04-06, 2026-09-22, 2026-11-18.
- after sentence: Washington DSHS imposed civil fines on 2026-04-06, 2026-09-22 and 2026-11-18.
- before: Washington DSHS imposed 5 civil fines on 2026-04-06, 2026-09-22, 2026-11-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2074629%203%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2083195%209%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2085516%2011%205%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-04-06, 2026-09-22 and 2026-11-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2074629%203%2026%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2083195%209%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2631/enforcement%20letters/2026/Community%20Pride%20Ritzville%20LLC%202631%20CF%20CD%2085516%2011%205%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2704 Wesley Homes Des Moines LLC

- facility_id: `73d2d64c-1ccc-4dce-b500-2446cdb081e3`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-03-07, 2026-09-15.
- after sentence: Washington DSHS imposed civil fines on 2025-03-07 and 2026-09-15.
- before: Washington DSHS imposed 4 civil fines on 2025-03-07, 2026-09-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2704/enforcement%20letters/2025/Wesley%20Homes%20Des%20Moines%20LLC%202704%20CF%20CD%2055190%20-%202%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2704/enforcement%20letters/2026/Wesley%20Homes%20Des%20Moines%20LLC%202704%20CF%20CD%2082961%209%202%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-03-07 and 2026-09-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2704/enforcement%20letters/2025/Wesley%20Homes%20Des%20Moines%20LLC%202704%20CF%20CD%2055190%20-%202%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2704/enforcement%20letters/2026/Wesley%20Homes%20Des%20Moines%20LLC%202704%20CF%20CD%2082961%209%202%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1631 Garden Terrace Healthcare Center of Federal Way

- facility_id: `74727908-0ca6-4803-aa9c-80665dba6aca`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-08-21.
- after sentence: Washington DSHS imposed civil fines on 2025-08-21.
- before: Washington DSHS imposed 3 civil fines on 2025-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1631/enforcement%20letters/2025/Garden%20Terrace%20Healthcare%20Center%20of%20Federal%20Way%201631%20CF%20CD%2063431%208%208%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1631/enforcement%20letters/2025/Garden%20Terrace%20Healthcare%20Center%20of%20Federal%20Way%201631%20CF%20CD%2063431%208%208%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1793 SILVER CREEK RETIREMENT & ASSISTED LIVING COMMUNITY

- facility_id: `77dc0df0-79b6-43b3-992b-7c8e92fb137b`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2024-12-10, 2025-06-02, 2025-09-19, 2026-03-11.
- after sentence: Washington DSHS imposed civil fines on 2024-12-10, 2025-06-02, 2025-09-19 and 2026-03-11.
- before: Washington DSHS imposed 7 civil fines on 2024-12-10, 2025-06-02, 2025-09-19, 2026-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2024/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2044997%20-%2011%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2025/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2053674%205%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2025/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2064557%209%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2026/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2073799%203%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-12-10, 2025-06-02, 2025-09-19 and 2026-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2024/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2044997%20-%2011%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2025/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2053674%205%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2025/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2064557%209%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1793/enforcement%20letters/2026/SILVER%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201793%20CF%20CD%2073799%203%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2612 Everett Heritage Court

- facility_id: `783825de-2b7a-4c4e-b389-3bfe1876fa9f`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-01-24.
- after sentence: Washington DSHS imposed civil fines on 2025-01-24.
- before: Washington DSHS imposed a civil fine on 2025-01-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2612/enforcement%20letters/2025/Everett%20Heritage%20Court%202612%20CF%20CD%2052848%20-%201%2030%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-01-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2612/enforcement%20letters/2025/Everett%20Heritage%20Court%202612%20CF%20CD%2052848%20-%201%2030%2025.pdf). As of 2026-12-06.

### 2514 Summer Wood Alzheimer's Special Care Center

- facility_id: `786f08ff-3450-4b8b-9283-f409cd53398e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-04.
- after sentence: Washington DSHS imposed civil fines on 2025-11-04.
- before: Washington DSHS imposed a civil fine on 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2514/enforcement%20letters/2025/Summer%20Wood%20Alzheimers%20Special%20Care%20Center%202514%20CF%20CD%2067616%2010%2023%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2514/enforcement%20letters/2025/Summer%20Wood%20Alzheimers%20Special%20Care%20Center%202514%20CF%20CD%2067616%2010%2023%2025.pdf). As of 2026-11-22.

### 755464 Belmont Place AFH LLC

- facility_id: `7a1450cf-c274-41b7-adfa-d0187c377be7`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-01.
- after sentence: Washington DSHS imposed civil fines on 2026-06-01.
- before: Washington DSHS imposed a civil fine on 2026-06-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755464/enforcement%20letters/2026/Maingi%20Belmont%20Place%20AFH%20LLC%20755464%20CF%20CD%2076430%205%2019%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-06-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755464/enforcement%20letters/2026/Maingi%20Belmont%20Place%20AFH%20LLC%20755464%20CF%20CD%2076430%205%2019%2026.pdf). As of 2026-11-22.

### 2703 The Park at Belle Harbour

- facility_id: `7a7a9b0a-f47c-4003-93dd-792c6a30984f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-06-03.
- after sentence: Washington DSHS imposed civil fines on 2025-06-03.
- before: Washington DSHS imposed 3 civil fines on 2025-06-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2703/enforcement%20letters/2025/The%20Park%20at%20Belle%20Harbour%202703%20CF%20CD%2059932%205%2023%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-06-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2703/enforcement%20letters/2025/The%20Park%20at%20Belle%20Harbour%202703%20CF%20CD%2059932%205%2023%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2677 Avista Senior Living Ferndale

- facility_id: `7b4a3752-1078-4fa9-8a0c-fb383350b7e4`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-04-24, 2026-02-11.
- after sentence: Washington DSHS imposed civil fines on 2024-04-24 and 2026-02-11.
- before: Washington DSHS imposed 2 civil fines on 2024-04-24, 2026-02-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2677/enforcement%20letters/2024/Avista%20Senior%20Living%20Ferndale%202677%20%28CF%29%20CD%2039154%20-%2004%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2677/enforcement%20letters/2026/Avista%20Senior%20Living%20Ferndale%202677%20CF%20CD%2071357%202%203%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-24 and 2026-02-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2677/enforcement%20letters/2024/Avista%20Senior%20Living%20Ferndale%202677%20%28CF%29%20CD%2039154%20-%2004%2012%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2677/enforcement%20letters/2026/Avista%20Senior%20Living%20Ferndale%202677%20CF%20CD%2071357%202%203%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2519 Kin On Assisted Living

- facility_id: `7ba94339-23f6-4331-92ae-ff4cf01e6609`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-01-16, 2025-03-21.
- after sentence: Washington DSHS imposed civil fines on 2025-01-16 and 2025-03-21.
- before: Washington DSHS imposed 4 civil fines on 2025-01-16, 2025-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2519/enforcement%20letters/2025/Kin%20On%20Assisted%20Living%202519%20CF%20CD%2052131%20-%2001%2006%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2519/enforcement%20letters/2025/Kin%20On%20Assisted%20Living%202519%20CF%20CD%2055954%20%203%2011%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-01-16 and 2025-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2519/enforcement%20letters/2025/Kin%20On%20Assisted%20Living%202519%20CF%20CD%2052131%20-%2001%2006%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2519/enforcement%20letters/2025/Kin%20On%20Assisted%20Living%202519%20CF%20CD%2055954%20%203%2011%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2406 Merrill Gardens at Burien

- facility_id: `7bf781cc-2341-4879-a2dd-bcc8aeb84fdf`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-05-21.
- after sentence: Washington DSHS imposed civil fines on 2024-05-21.
- before: Washington DSHS imposed 2 civil fines on 2024-05-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2406/enforcement%20letters/2024/Merrill%20Gardens%20at%20Burien%202406%20%28CF%29%20CD%2041389%20-%2005%2016%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2406/enforcement%20letters/2024/Merrill%20Gardens%20at%20Burien%202406%20%28CF%29%20CD%2041389%20-%2005%2016%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2594 The Cottages of Covington

- facility_id: `7ca49fb1-273d-40d1-9030-6c7891eb43da`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-01-02.
- after sentence: Washington DSHS imposed civil fines on 2026-01-02.
- before: Washington DSHS imposed a civil fine on 2026-01-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2594/enforcement%20letters/2026/The%20Cottages%20of%20Covington%202594%20CF%20CD%2069840%2012%2018%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-01-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2594/enforcement%20letters/2026/The%20Cottages%20of%20Covington%202594%20CF%20CD%2069840%2012%2018%2025.pdf). As of 2026-11-22.

### 2524 Brookdale Hearthstone Moses Lake

- facility_id: `7d145853-312b-4b5c-ae37-6924fccafe90`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-11-20, 2025-11-04.
- after sentence: Washington DSHS imposed civil fines on 2024-11-20 and 2025-11-04.
- before: Washington DSHS imposed 2 civil fines on 2024-11-20, 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2524/enforcement%20letters/2024/Brookdale%20Hearthstone%20Moses%20Lake%202524%20CF%20CD%2048463%20-%2011%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2524/enforcement%20letters/2025/Brookdale%20Hearthstone%20Moses%20Lake%202524%20CF%20CD%2067475%2010%2022%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-20 and 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2524/enforcement%20letters/2024/Brookdale%20Hearthstone%20Moses%20Lake%202524%20CF%20CD%2048463%20-%2011%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2524/enforcement%20letters/2025/Brookdale%20Hearthstone%20Moses%20Lake%202524%20CF%20CD%2067475%2010%2022%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 754835 Beyond Care Plus AFH LLC

- facility_id: `7e7d603c-b9bd-46f0-9613-70388a4dba04`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-02-20.
- after sentence: Washington DSHS imposed civil fines on 2026-02-20.
- before: Washington DSHS imposed 2 civil fines on 2026-02-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754835/enforcement%20letters/2026/Ofosu%20Beyond%20Care%20Plus%20AFH%20LLC%20754835%20CF%20CD%2072711%202%2012%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-02-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754835/enforcement%20letters/2026/Ofosu%20Beyond%20Care%20Plus%20AFH%20LLC%20754835%20CF%20CD%2072711%202%2012%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1995 NORTH CREEK RETIREMENT & ASSISTED LIVING COMMUNITY

- facility_id: `7e967464-831d-43ed-a705-802e3d9bb584`
- tier stored 1, main 1, branch 1
- review_status: pending
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2026-11-05, and issued a Stop Placement order on 2026-11-05.
- after sentence: Washington DSHS revoked the license on 2026-11-05. Washington DSHS issued a Stop Placement order on 2026-11-05.
- before: Washington DSHS revoked the license on 2026-11-05, and issued a Stop Placement order on 2026-11-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1995/enforcement%20letters/2026/NORTH%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201995%20Rev%20of%20MCC%20and%20SP%20of%20MC%20CD%2085163%2010%2027%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2026-11-05. Washington DSHS issued a Stop Placement order on 2026-11-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1995/enforcement%20letters/2026/NORTH%20CREEK%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%201995%20Rev%20of%20MCC%20and%20SP%20of%20MC%20CD%2085163%2010%2027%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 804 PONDEROSA RETIREMENT CENTER

- facility_id: `817fa20b-fd7a-4c75-b76e-69243166a12e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-12-08.
- after sentence: Washington DSHS imposed civil fines on 2026-12-08.
- before: Washington DSHS imposed a civil fine on 2026-12-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/804/enforcement%20letters/2026/PONDEROSA%20RETIREMENT%20CENTER%20804%20CF%20CD%2085217%2011%2023%2026.pdf). As of 2026-12-20.
- after: Washington DSHS imposed civil fines on 2026-12-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/804/enforcement%20letters/2026/PONDEROSA%20RETIREMENT%20CENTER%20804%20CF%20CD%2085217%2011%2023%2026.pdf). As of 2026-12-20.

### 754275 Aysha's Loving Care AFH

- facility_id: `81ef68c3-01d0-48e2-aaf8-6facb4981faa`
- tier stored 1, main 0, branch 0
- review_status: pending
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS revoked the license on 2026-10-19, and issued a Stop Placement order on 2026-10-19.
- after sentence: (no banner)
- before: Washington DSHS revoked the license on 2026-10-19, and issued a Stop Placement order on 2026-10-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754275/enforcement%20letters/2026/Ahmedein%20Ayshas%20Loving%20Care%20AFH%20754275%20Rev%20SP%20CD%2084337%2010%205%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: (no banner)

### 2254 La Conner Retirement Inn

- facility_id: `825ed802-6fa0-470a-a948-47a2ca9ca983`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-03-13.
- after sentence: Washington DSHS imposed civil fines on 2024-03-13.
- before: Washington DSHS imposed a civil fine on 2024-03-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2254/enforcement%20letters/2024/La%20Conner%20Retirement%20Inn%202254%20%28CF%29%20CD%2036936%20-%2002%2029%202024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-03-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2254/enforcement%20letters/2024/La%20Conner%20Retirement%20Inn%202254%20%28CF%29%20CD%2036936%20-%2002%2029%202024.pdf). As of 2026-12-06.

### 751913 ANGELINA CARE HOME INC

- facility_id: `82a0feff-a42f-460c-ab89-c7f3a66b4ff9`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-01-05.
- after sentence: Washington DSHS imposed civil fines on 2026-01-05.
- before: Washington DSHS imposed a civil fine on 2026-01-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751913/enforcement%20letters/2026/Restauro%20ANGELINA%20CARE%20HOME%20INC%20751913%20CF%20CD%2070657%2012%2029%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-01-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751913/enforcement%20letters/2026/Restauro%20ANGELINA%20CARE%20HOME%20INC%20751913%20CF%20CD%2070657%2012%2029%2025.pdf). As of 2026-11-22.

### 2583 Fieldstone Memory Care of Silverdale

- facility_id: `845569de-e095-4da1-b426-d92a935d95a0`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-09-26.
- after sentence: Washington DSHS imposed civil fines on 2025-09-26.
- before: Washington DSHS imposed a civil fine on 2025-09-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2583/enforcement%20letters/2025/Fieldstone%20Memory%20Care%20of%20Silverdale%202583%20CF%20CD%2065497%209%2016%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-09-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2583/enforcement%20letters/2025/Fieldstone%20Memory%20Care%20of%20Silverdale%202583%20CF%20CD%2065497%209%2016%2025.pdf). As of 2026-11-22.

### 1328 DUNGENESS COURTE MEMORY CARE

- facility_id: `84d8821e-2e13-4f30-bf29-8768152f4709`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-02-13.
- after sentence: Washington DSHS imposed civil fines on 2024-02-13.
- before: Washington DSHS imposed a civil fine on 2024-02-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1328/enforcement%20letters/2024/Dungeness%20Courte%20Alzheimers%20Community%201328%20%28CF%29%20CD%2036315%20-%201%2031%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-02-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1328/enforcement%20letters/2024/Dungeness%20Courte%20Alzheimers%20Community%201328%20%28CF%29%20CD%2036315%20-%201%2031%202024.pdf). As of 2026-11-22.

### 753023 Best Comfort Adult Family Home LLC

- facility_id: `8705b913-865c-4744-bdf2-6854bbb8c3ad`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-05-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753023/investigations/2025/R%20Best%20Comfort%20Adult%20Family%20Home%20LLC%2055461%2059464%20-%20SW.pdf). As of 2026-11-22.
- after: (no banner)

### 1346 BETHANY AT SILVER CREST

- facility_id: `89776e04-be6e-44f7-9571-19b83c0671b2`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-02-27.
- after sentence: Washington DSHS imposed civil fines on 2025-02-27.
- before: Washington DSHS imposed a civil fine on 2025-02-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1346/enforcement%20letters/2025/BETHANY%20AT%20SILVER%20CREST%201346%20CF%20CD%2055023%202%2019%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-02-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1346/enforcement%20letters/2025/BETHANY%20AT%20SILVER%20CREST%201346%20CF%20CD%2055023%202%2019%2025.pdf). As of 2026-12-06.

### 2734 NorthCare Kennewick

- facility_id: `89a4ec30-a1e4-450f-b366-51ec25f95ee8`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-01-21.
- after sentence: Washington DSHS imposed civil fines on 2026-01-21.
- before: Washington DSHS imposed a civil fine on 2026-01-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2734/enforcement%20letters/2026/NorthCare%20Kennewick%202734%20CF%20CD%2071379%201%2012%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-01-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2734/enforcement%20letters/2026/NorthCare%20Kennewick%202734%20CF%20CD%2071379%201%2012%2026.pdf). As of 2026-11-29.

### 754168 Blessed Trinity Home Inc

- facility_id: `89d2dd98-8c43-453d-bd75-8fc318bc103c`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754168/inspections/2023/R%20Blessed%20Trinity%20Home%20Inc%20Inspection%2011-06-2023%20-%20EL.pdf). As of 2026-11-22.
- after: (no banner)

### 2542 Artesian Place

- facility_id: `89de4dd8-b811-4bc3-90f5-2ec290b9294c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-05-22, 2025-05-12, 2025-07-11, 2025-07-14.
- after sentence: Washington DSHS imposed civil fines on 2024-05-22, 2025-05-12, 2025-07-11 and 2025-07-14.
- before: Washington DSHS imposed 4 civil fines on 2024-05-22, 2025-05-12, 2025-07-11, 2025-07-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2024/Artesian%20Place%202542%20%28CF%29%20CD%2041151%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2058045%204%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2061921%207%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2061809%207%201%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-22, 2025-05-12, 2025-07-11 and 2025-07-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2024/Artesian%20Place%202542%20%28CF%29%20CD%2041151%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2058045%204%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2061921%207%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2542/enforcement%20letters/2025/Artesian%20Place%202542%20CF%20CD%2061809%207%201%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756680 Bella Serene Care Adult Family Home

- facility_id: `8a4bd244-1b9c-4dea-a47b-2df0f0cd1f28`
- tier stored 1, main 1, branch 2
- review_status: pending
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2026-08-21.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-08-21 and lifted effective 2026-11-05 (letter dated 2026-11-17). Washington DSHS placed conditions on the license on 2026-08-21. A later letter dated 2026-10-27 superseded those conditions with civil fines. Washington DSHS imposed civil fines on 2025-11-14 and 2026-10-27.
- before: Washington DSHS placed conditions on the license on 2026-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-08-21 and lifted effective 2026-11-05 (letter dated 2026-11-17). Washington DSHS placed conditions on the license on 2026-08-21. A later letter dated 2026-10-27 superseded those conditions with civil fines. Washington DSHS imposed civil fines on 2025-11-14 and 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Lift%20SP%20CD%2086203%2011%205%2026.pdf); superseding letter: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2025/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20CF%20CD%2068085%2011%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2621 Channel Point Village

- facility_id: `8ad79492-2dba-40e9-b4b1-df1f5001ec9f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-03-19, 2026-05-12.
- after sentence: Washington DSHS imposed civil fines on 2026-03-19 and 2026-05-12.
- before: Washington DSHS imposed 3 civil fines on 2026-03-19, 2026-05-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2621/enforcement%20letters/2026/Channel%20Point%20Village%202621%20CF%20CD%2073811%203%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2621/enforcement%20letters/2026/Channel%20Point%20Village%202621%20CF%20CD%2076393%205%205%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-03-19 and 2026-05-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2621/enforcement%20letters/2026/Channel%20Point%20Village%202621%20CF%20CD%2073811%203%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2621/enforcement%20letters/2026/Channel%20Point%20Village%202621%20CF%20CD%2076393%205%205%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1992 Evergreen Fountains Senior Living Community

- facility_id: `8c69caea-e65a-4de0-bea6-be30d71ff119`
- tier stored 3, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-09-16.
- after sentence: Washington DSHS imposed civil fines on 2025-09-16 and 2026-12-29.
- before: Washington DSHS imposed a civil fine on 2025-09-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1992/enforcement%20letters/2025/Evergreen%20Fountains%20Senior%20Living%20Community%201992%20CF%20CD%2065111%209%203%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-09-16 and 2026-12-29. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1992/enforcement%20letters/2025/Evergreen%20Fountains%20Senior%20Living%20Community%201992%20CF%20CD%2065111%209%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1992/enforcement%20letters/2026/Evergreen%20Fountains%20Senior%20Living%20Community%201992%20CF%20CD%2087757%2012%2016%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2276 Brookdale Stanwood

- facility_id: `8c898719-f257-4798-b2bc-6bd182ccaf00`
- tier stored 2, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed 2 civil fines on 2025-10-31.
- after sentence: (no banner)
- before: Washington DSHS imposed 2 civil fines on 2025-10-31. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2276/enforcement%20letters/2025/Brookdale%20Stanwood%202276%20CF%20CD%2065718%2010%2028%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: (no banner)

### 1709 Woodland Retirement & Assisted Living Community

- facility_id: `8cf27c32-7eb7-4e12-bbc0-867fa33efa78`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2024-02-21 and lifted them on 2024-04-25, and imposed 28 civil fines on 2024-02-21, 2024-03-18, 2024-04-25, 2024-05-01, 2024-07-17, 2025-03-31, 2025-07-11, 2025-10-07, 2026-08-07, 2026-10-06.
- after sentence: Washington DSHS placed conditions on the license on 2024-02-21 and lifted effective 2024-04-23 (letter dated 2024-04-25). Washington DSHS imposed civil fines on 2024-02-21, 2024-03-18, 2024-04-25, 2024-05-01, 2024-07-17, 2025-03-31, 2025-07-11, 2025-10-07, 2026-08-07 and 2026-10-06.
- before: Washington DSHS placed conditions on the license on 2024-02-21 and lifted them on 2024-04-25, and imposed 28 civil fines on 2024-02-21, 2024-03-18, 2024-04-25, 2024-05-01, 2024-07-17, 2025-03-31, 2025-07-11, 2025-10-07, 2026-08-07, 2026-10-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%20and%20Cond%29%20CD%2035378%20-%202%2007%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28Lift%20Cond%29%20CD%2039510%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2037625%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2039510%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2039908%20-%2004%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2043552%20-%2007%2003%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%203%2019%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2059276%207%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2065602%209%2025%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2026/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2080405%207%2029%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2026/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2084287%209%2025%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2024-02-21 and lifted effective 2024-04-23 (letter dated 2024-04-25). Washington DSHS imposed civil fines on 2024-02-21, 2024-03-18, 2024-04-25, 2024-05-01, 2024-07-17, 2025-03-31, 2025-07-11, 2025-10-07, 2026-08-07 and 2026-10-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%20and%20Cond%29%20CD%2035378%20-%202%2007%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28Lift%20Cond%29%20CD%2039510%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2037625%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2039510%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%26%20Assisted%20Living%20Community%201709%20%28CF%29%20CD%2039908%20-%2004%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2024/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2043552%20-%2007%2003%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%203%2019%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2059276%207%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2025/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2065602%209%2025%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2026/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2080405%207%2029%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1709/enforcement%20letters/2026/Woodland%20Retirement%20%20Assisted%20Living%20Community%201709%20CF%20CD%2084287%209%2025%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2306 Brookdale Admiral Heights

- facility_id: `8d2a1c60-7a62-4710-b88d-d944300d2b6c`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-07-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2306/inspections/2024/R%20Brookdale%20Admiral%20Heights%20Inspection%2006-11-2024-ew.pdf). As of 2026-12-06.
- after: (no banner)

### 2373 Mountlake Terrace Plaza

- facility_id: `8e6f0799-1df4-45c4-93a4-62bbd9403cef`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-10-28, 2026-01-22.
- after sentence: Washington DSHS imposed civil fines on 2024-10-28 and 2026-01-22.
- before: Washington DSHS imposed 3 civil fines on 2024-10-28, 2026-01-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2373/enforcement%20letters/2024/Mountlake%20Terrace%20Plaza%202373%20CF%20CD%2047489%20-%2010%2015%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2373/enforcement%20letters/2026/Mountlake%20Terrace%20Plaza%202373%20CF%20CD%2070336%201%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-10-28 and 2026-01-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2373/enforcement%20letters/2024/Mountlake%20Terrace%20Plaza%202373%20CF%20CD%2047489%20-%2010%2015%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2373/enforcement%20letters/2026/Mountlake%20Terrace%20Plaza%202373%20CF%20CD%2070336%201%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2275 Brookdale Olympia East

- facility_id: `8fc31652-0c4d-4544-b0f7-cd6465bb2afc`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed a civil fine on 2026-03-23.
- after sentence: (no banner)
- before: Washington DSHS imposed a civil fine on 2026-03-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2275/enforcement%20letters/2026/Brookdale%20Olympia%20East%202275%20CF%20CD%2072471%203%2010%2026.pdf). As of 2026-12-06.
- after: (no banner)

### 2564 Mirror Lake Village

- facility_id: `9027eb84-8019-4814-ac87-484a965b8fe7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 12 civil fines on 2024-08-01, 2024-09-27, 2024-11-20, 2026-01-27.
- after sentence: Washington DSHS imposed civil fines on 2024-08-01, 2024-09-27, 2024-11-20 and 2026-01-27.
- before: Washington DSHS imposed 12 civil fines on 2024-08-01, 2024-09-27, 2024-11-20, 2026-01-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2044188%20-%2007%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2047271%20-%2009%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2049841%20-%2011%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2026/Mirror%20Lake%20Village%202564%20CF%20CD%2071196%201%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-01, 2024-09-27, 2024-11-20 and 2026-01-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2044188%20-%2007%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2047271%20-%2009%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2024/Mirror%20Lake%20Village%202564%20CF%20CD%2049841%20-%2011%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2564/enforcement%20letters/2026/Mirror%20Lake%20Village%202564%20CF%20CD%2071196%201%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2676 Summer Hill Assisted Living

- facility_id: `911d337d-300a-4f7c-89cd-67e35b1251bd`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 8 civil fines on 2024-05-01, 2024-05-01, 2025-03-21, 2025-05-08.
- after sentence: Washington DSHS imposed civil fines on 2024-05-01, 2024-05-01, 2025-03-21 and 2025-05-08.
- before: Washington DSHS imposed 8 civil fines on 2024-05-01, 2024-05-01, 2025-03-21, 2025-05-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2024/Summer%20Hill%20Assisted%20Living%202676%20%28CF%20-%20Amended%20Typing%20Error%29%20CD%2039542%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2024/Summer%20Hill%20Assisted%20Living%202676%20%28CF%29%20CD%2039542%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2025/Summer%20Hill%20Assisted%20Living%202676%20CF%20CD%2056010%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2025/Summer%20Hill%20Assisted%20Living%202676%20CF%20CD%2058987%205%202%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-05-01, 2024-05-01, 2025-03-21 and 2025-05-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2024/Summer%20Hill%20Assisted%20Living%202676%20%28CF%20-%20Amended%20Typing%20Error%29%20CD%2039542%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2024/Summer%20Hill%20Assisted%20Living%202676%20%28CF%29%20CD%2039542%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2025/Summer%20Hill%20Assisted%20Living%202676%20CF%20CD%2056010%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2676/enforcement%20letters/2025/Summer%20Hill%20Assisted%20Living%202676%20CF%20CD%2058987%205%202%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2700 Quail Park of Lynnwood

- facility_id: `91f61bfe-a834-4b3f-98aa-2c2020ed164c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-10-01.
- after sentence: Washington DSHS imposed civil fines on 2025-10-01.
- before: Washington DSHS imposed a civil fine on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2700/enforcement%20letters/2025/Quail%20Park%20of%20Lynnwood%202700%20CF%20CD%2065224%209%2022%2025.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2700/enforcement%20letters/2025/Quail%20Park%20of%20Lynnwood%202700%20CF%20CD%2065224%209%2022%2025.pdf). As of 2026-12-27.

### 2432 High Point Village

- facility_id: `9354d666-408b-4d45-bbd4-7824cdc655de`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-05-12.
- after sentence: Washington DSHS imposed civil fines on 2025-05-12.
- before: Washington DSHS imposed 3 civil fines on 2025-05-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2432/enforcement%20letters/2025/High%20Point%20Village%202432%20CF%20CD%2058673%205%205%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-05-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2432/enforcement%20letters/2025/High%20Point%20Village%202432%20CF%20CD%2058673%205%205%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1712 OLYMPIC PLACE RETIREMENT AND ASSISTED LIVING COMMUNITY

- facility_id: `936caac9-4bd9-4eb8-a338-7f00607efa64`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-20.
- after sentence: Washington DSHS imposed civil fines on 2025-11-20.
- before: Washington DSHS imposed a civil fine on 2025-11-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1712/enforcement%20letters/2025/OLYMPIC%20PLACE%20RETIREMENT%20AND%20ASSISTED%20LIVING%20COMMUNITY%201712%20CF%20CD%2068404%2011%2013%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-11-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1712/enforcement%20letters/2025/OLYMPIC%20PLACE%20RETIREMENT%20AND%20ASSISTED%20LIVING%20COMMUNITY%201712%20CF%20CD%2068404%2011%2013%2025.pdf). As of 2026-12-06.

### 864 FRED LIND MANOR

- facility_id: `938979f8-27e8-478d-a73e-65974565272e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 12 civil fines on 2023-12-28, 2024-03-07, 2024-09-04, 2024-11-08, 2025-09-09, 2026-06-26.
- after sentence: Washington DSHS imposed civil fines on 2024-03-07, 2024-09-04, 2024-11-08, 2025-09-09 and 2026-06-26.
- before: Washington DSHS imposed 12 civil fines on 2023-12-28, 2024-03-07, 2024-09-04, 2024-11-08, 2025-09-09, 2026-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2023/Fred%20Lind%20Manor%20864%20%28CF%29%2012%2022%202023.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20%28CF%29%20CD%2036991%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20CF%20CD%2045272%20-%2008%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20CF%20CD%2048554%20-%2010%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2025/FRED%20LIND%20MANOR%20864%20CF%20CD%2064240%209%202%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2026/FRED%20LIND%20MANOR%20864%20CF%20CD%2078381%206%2017%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-07, 2024-09-04, 2024-11-08, 2025-09-09 and 2026-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20%28CF%29%20CD%2036991%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20CF%20CD%2045272%20-%2008%2022%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2024/Fred%20Lind%20Manor%20864%20CF%20CD%2048554%20-%2010%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2025/FRED%20LIND%20MANOR%20864%20CF%20CD%2064240%209%202%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/864/enforcement%20letters/2026/FRED%20LIND%20MANOR%20864%20CF%20CD%2078381%206%2017%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 754022 Angels Landing 1

- facility_id: `94cb2aac-0874-4929-a8d3-7f10e54a4be7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-03-17.
- after sentence: Washington DSHS imposed civil fines on 2026-03-17.
- before: Washington DSHS imposed 2 civil fines on 2026-03-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754022/enforcement%20letters/2026/Nderitu%20Angels%20Landing%201%20754022%20CF%20CD%2073770%203%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-03-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754022/enforcement%20letters/2026/Nderitu%20Angels%20Landing%201%20754022%20CF%20CD%2073770%203%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 621201 APPLE CREEK

- facility_id: `955f6f0d-308e-4fcb-ab7c-863508fa8d45`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-10-01.
- after sentence: Washington DSHS imposed civil fines on 2026-10-01.
- before: Washington DSHS imposed a civil fine on 2026-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/621201/enforcement%20letters/2026/Miller%20APPLE%20CREEK%20621201%20CF%20CD%2083749%209%2023%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/621201/enforcement%20letters/2026/Miller%20APPLE%20CREEK%20621201%20CF%20CD%2083749%209%2023%2026.pdf). As of 2026-11-22.

### 752760 BETHANY ADULT FAMILY HOME LLC

- facility_id: `97f354f0-a9d0-448e-8f8b-7bb454fc8bb8`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-10-17.
- after sentence: Washington DSHS imposed civil fines on 2025-10-17.
- before: Washington DSHS imposed 2 civil fines on 2025-10-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752760/enforcement%20letters/2025/Puloka%20BETHANY%20ADULT%20FAMILY%20HOME%20LLC%20752760%20CF%20CD%2066579%2010%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-10-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752760/enforcement%20letters/2025/Puloka%20BETHANY%20ADULT%20FAMILY%20HOME%20LLC%20752760%20CF%20CD%2066579%2010%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756639 Angle Care Kenmore AFH LLC

- facility_id: `996c77de-a990-4944-b1dd-2c89eb1fc1fb`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-08-28.
- after sentence: Washington DSHS imposed civil fines on 2026-08-28.
- before: Washington DSHS imposed a civil fine on 2026-08-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756639/enforcement%20letters/2026/Ghebreyouhannas%20Angle%20Care%20Kenmore%20AFH%20LLC%20756639%20CF%20CD%2082612%20%208%2021%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-08-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756639/enforcement%20letters/2026/Ghebreyouhannas%20Angle%20Care%20Kenmore%20AFH%20LLC%20756639%20CF%20CD%2082612%20%208%2021%2026.pdf). As of 2026-11-22.

### 2661 Peoples Senior Living LLC

- facility_id: `99705cb4-3eeb-4ee3-96e5-972e13a47424`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-03-06, 2026-06-22.
- after sentence: Washington DSHS imposed civil fines on 2025-03-06 and 2026-06-22.
- before: Washington DSHS imposed 2 civil fines on 2025-03-06, 2026-06-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2661/enforcement%20letters/2025/Peoples%20Senior%20Living%20LLC%202661%20CF%20CD%2055199%20-%202%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2661/enforcement%20letters/2026/Peoples%20Senior%20Living%20LLC%202661%20CF%20CD%2078539%206%208%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-03-06 and 2026-06-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2661/enforcement%20letters/2025/Peoples%20Senior%20Living%20LLC%202661%20CF%20CD%2055199%20-%202%2021%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2661/enforcement%20letters/2026/Peoples%20Senior%20Living%20LLC%202661%20CF%20CD%2078539%206%208%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2036 Bonaventure of Lacey

- facility_id: `9ab7ae05-7d4f-45f0-8c08-d05b84aaaedc`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 12 civil fines on 2023-12-19, 2024-02-06, 2025-03-17, 2025-05-08, 2025-05-12, 2025-07-22, 2025-11-18, 2026-08-04.
- after sentence: Washington DSHS imposed civil fines on 2024-02-06, 2025-03-17, 2025-05-08, 2025-05-12, 2025-07-22, 2025-11-18 and 2026-08-04.
- before: Washington DSHS imposed 12 civil fines on 2023-12-19, 2024-02-06, 2025-03-17, 2025-05-08, 2025-05-12, 2025-07-22, 2025-11-18, 2026-08-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2023/Bonaventure%20of%20Lacey%202036%20%28CF%29%2012%2006%2023.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2024/Bonaventure%20of%20Lacey%202036%20%28CF%29%20CD%2034932%20-%2001%2024%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2053875%20-%203%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2057477%204%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2058440%205%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2060606%207%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2066953%2011%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2026/Bonaventure%20of%20Lacey%202036%20CF%20CD%2080872%207%2022%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-06, 2025-03-17, 2025-05-08, 2025-05-12, 2025-07-22, 2025-11-18 and 2026-08-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2024/Bonaventure%20of%20Lacey%202036%20%28CF%29%20CD%2034932%20-%2001%2024%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2053875%20-%203%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2057477%204%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2058440%205%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2060606%207%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2025/Bonaventure%20of%20Lacey%202036%20CF%20CD%2066953%2011%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2036/enforcement%20letters/2026/Bonaventure%20of%20Lacey%202036%20CF%20CD%2080872%207%2022%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 755407 Avian Adult Family Home E

- facility_id: `9c6f892e-345c-4b5c-931d-9fcf46869bd4`
- tier stored 1, main 1, branch 1
- review_status: approved
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2025-01-07, and issued a Stop Placement order on 2025-01-07.
- after sentence: Washington DSHS revoked the license on 2025-01-07. Washington DSHS issued a Stop Placement order on 2025-01-07.
- before: Washington DSHS revoked the license on 2025-01-07, and issued a Stop Placement order on 2025-01-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755407/enforcement%20letters/2025/Ndiritu%20-%20Avian%20Adult%20Family%20Home%20E%20755407%20Rev%20and%20SP%20CD%2049404%20-%2012%2031%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2025-01-07. Washington DSHS issued a Stop Placement order on 2025-01-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755407/enforcement%20letters/2025/Ndiritu%20-%20Avian%20Adult%20Family%20Home%20E%20755407%20Rev%20and%20SP%20CD%2049404%20-%2012%2031%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2026 BONAVENTURE OF EAST WENATCHEE

- facility_id: `9cebf690-4e32-4228-8468-a87e05911e0f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 18 civil fines on 2024-04-30, 2024-06-04, 2025-02-19, 2025-06-27, 2025-08-21, 2025-11-21, 2026-10-08.
- after sentence: Washington DSHS imposed civil fines on 2024-04-30, 2024-06-04, 2025-02-19, 2025-06-27, 2025-08-21, 2025-11-21 and 2026-10-08.
- before: Washington DSHS imposed 18 civil fines on 2024-04-30, 2024-06-04, 2025-02-19, 2025-06-27, 2025-08-21, 2025-11-21, 2026-10-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2024/Bonaventure%20of%20East%20Wenatchee%202026%20%28CF%29%20CD%2035545%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2024/Bonaventure%20of%20East%20Wenatchee%202026%20%28CF%29%20CD%2041872%20-%2005%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2051369%20-%202%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2060194%206%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2063702%208%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2063265%2011%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2026/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2083713%209%2029%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-30, 2024-06-04, 2025-02-19, 2025-06-27, 2025-08-21, 2025-11-21 and 2026-10-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2024/Bonaventure%20of%20East%20Wenatchee%202026%20%28CF%29%20CD%2035545%20-%2004%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2024/Bonaventure%20of%20East%20Wenatchee%202026%20%28CF%29%20CD%2041872%20-%2005%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2051369%20-%202%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2060194%206%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2063702%208%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2025/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2063265%2011%2013%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2026/enforcement%20letters/2026/BONAVENTURE%20OF%20EAST%20WENATCHEE%202026%20CF%20CD%2083713%209%2029%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 753541 Beatrice Adult Family Homes Inc

- facility_id: `9ddcfe4b-55c8-4a1f-badb-cf24703d220d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-08-20 and lifted it on 2026-10-14, placed conditions on the license on 2026-08-20 and lifted them on 2026-10-14, and imposed 2 civil fines on 2026-08-20.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-08-20 and lifted effective 2026-10-05 (letter dated 2026-10-14). Washington DSHS placed conditions on the license on 2026-08-20 and lifted effective 2026-10-05 (letter dated 2026-10-14). Washington DSHS imposed civil fines on 2026-08-20.
- before: Washington DSHS issued a Stop Placement order on 2026-08-20 and lifted it on 2026-10-14, placed conditions on the license on 2026-08-20 and lifted them on 2026-10-14, and imposed 2 civil fines on 2026-08-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753541/enforcement%20letters/2026/Del%20Rosario%20Beatrice%20Adult%20Family%20Homes%20Inc%20753541%20Cont%20SP%20and%20Cond%20w%20CF%20CD%2080374%208%207%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753541/enforcement%20letters/2026/Del%20Rosario%20Beatrice%20Adult%20Family%20Homes%20Inc%20753541%20Lift%20Cont%20SP%20and%20Lift%20Cond%20CD%2084592%2010%205%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-08-20 and lifted effective 2026-10-05 (letter dated 2026-10-14). Washington DSHS placed conditions on the license on 2026-08-20 and lifted effective 2026-10-05 (letter dated 2026-10-14). Washington DSHS imposed civil fines on 2026-08-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753541/enforcement%20letters/2026/Del%20Rosario%20Beatrice%20Adult%20Family%20Homes%20Inc%20753541%20Cont%20SP%20and%20Cond%20w%20CF%20CD%2080374%208%207%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753541/enforcement%20letters/2026/Del%20Rosario%20Beatrice%20Adult%20Family%20Homes%20Inc%20753541%20Lift%20Cont%20SP%20and%20Lift%20Cond%20CD%2084592%2010%205%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2274 Brookdale Montclair Poulsbo

- facility_id: `a07bfe2b-3a95-4a89-a199-a86a489500cb`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-03-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2274/inspections/2025/R%20Brookdale%20Montclair%20Poulsbo%2045550%2055824%20-NF.pdf). As of 2026-11-29.
- after: (no banner)

### 1172 FAIRWINDS BRITTANY PARK

- facility_id: `a212769f-5863-4913-8192-ee57ba456757`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-08-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1172/inspections/2024/R%20FAIRWINDS%20BRITTANY%20PARK%2042632%2045637-ew.pdf). As of 2026-12-06.
- after: (no banner)

### 227401 Black's AFH

- facility_id: `a259cc48-8e33-4c81-b167-c27dcd3a9ce5`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-05-28.
- after sentence: Washington DSHS imposed civil fines on 2026-05-28.
- before: Washington DSHS imposed 3 civil fines on 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/227401/enforcement%20letters/2026/Black%20Blacks%20AFH%20227401%20CF%20CD%2077077%205%2019%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/227401/enforcement%20letters/2026/Black%20Blacks%20AFH%20227401%20CF%20CD%2077077%205%2019%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2056 THE CANNON HOUSE

- facility_id: `a2705e34-62df-4f1c-8fee-a463924e6a2a`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2024-04-18, 2024-10-18, 2024-12-27, 2025-03-12, 2025-05-22.
- after sentence: Washington DSHS imposed civil fines on 2024-04-18, 2024-10-18, 2024-12-27, 2025-03-12 and 2025-05-22.
- before: Washington DSHS imposed 7 civil fines on 2024-04-18, 2024-10-18, 2024-12-27, 2025-03-12, 2025-05-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/The%20Cannon%20House%202056%20%28CF%29%20CD%2038703%20-%2004%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/The%20Cannon%20House%202056%20CF%20CD%2045631%20-%2010%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/THE%20CANNON%20HOUSE%202056%20CF%20CD%2051433%20-%2012%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2025/THE%20CANNON%20HOUSE%202056%20CF%20CD%2054926%203%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2025/THE%20CANNON%20HOUSE%202056%20CF%20CD%2058920%205%2013%2025.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-18, 2024-10-18, 2024-12-27, 2025-03-12 and 2025-05-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/The%20Cannon%20House%202056%20%28CF%29%20CD%2038703%20-%2004%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/The%20Cannon%20House%202056%20CF%20CD%2045631%20-%2010%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2024/THE%20CANNON%20HOUSE%202056%20CF%20CD%2051433%20-%2012%2019%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2025/THE%20CANNON%20HOUSE%202056%20CF%20CD%2054926%203%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2056/enforcement%20letters/2025/THE%20CANNON%20HOUSE%202056%20CF%20CD%2058920%205%2013%2025.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 956 TULALIP TRIBES BOARDING HOME

- facility_id: `a314ec0b-be98-4433-b049-80f325dc683e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-09-17, 2025-12-11, 2026-03-24.
- after sentence: Washington DSHS imposed civil fines on 2024-09-17, 2025-12-11 and 2026-03-24.
- before: Washington DSHS imposed 3 civil fines on 2024-09-17, 2025-12-11, 2026-03-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2024/Tulalip%20Tribes%20Boarding%20Home%20956%20CF%20CD%2046795%20-%2009%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2025/TULALIP%20TRIBES%20BOARDING%20HOME%20956%20CF%20CD%2069659%2012%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2026/TULALIP%20TRIBES%20BOARDING%20HOME%20956%20CF%20CD%2074147%203%2012%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-09-17, 2025-12-11 and 2026-03-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2024/Tulalip%20Tribes%20Boarding%20Home%20956%20CF%20CD%2046795%20-%2009%2010%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2025/TULALIP%20TRIBES%20BOARDING%20HOME%20956%20CF%20CD%2069659%2012%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/956/enforcement%20letters/2026/TULALIP%20TRIBES%20BOARDING%20HOME%20956%20CF%20CD%2074147%203%2012%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2362 Harbour Pointe Retirement & Assisted Living Center

- facility_id: `a333d2ec-77d5-45ca-b5e9-9f9b87aabdf7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-01-26, 2024-04-16, 2024-06-24, 2025-08-13, 2025-10-07.
- after sentence: Washington DSHS imposed civil fines on 2024-01-26, 2024-04-16, 2024-06-24, 2025-08-13 and 2025-10-07.
- before: Washington DSHS imposed 5 civil fines on 2024-01-26, 2024-04-16, 2024-06-24, 2025-08-13, 2025-10-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2035031%20-%201%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2038738%20-%2004%2003%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2042144%20-%2006%2012%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2025/Harbour%20Pointe%20Retirement%20%20Assisted%20Living%20Center%202362%20CF%20CD%2063368%207%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2025/Harbour%20Pointe%20Retirement%20%20Assisted%20Living%20Center%202362%20CF%20CD%2066079%209%2025%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-26, 2024-04-16, 2024-06-24, 2025-08-13 and 2025-10-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2035031%20-%201%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2038738%20-%2004%2003%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2024/Harbour%20Pointe%20Retirement%20%26%20Assisted%20Living%20Center%202362%20%28CF%29%20CD%2042144%20-%2006%2012%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2025/Harbour%20Pointe%20Retirement%20%20Assisted%20Living%20Center%202362%20CF%20CD%2063368%207%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2362/enforcement%20letters/2025/Harbour%20Pointe%20Retirement%20%20Assisted%20Living%20Center%202362%20CF%20CD%2066079%209%2025%2025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1695 Brookdale Yakima

- facility_id: `a564d661-8df8-4733-8c3c-df0800d03fdf`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-11-14.
- after sentence: Washington DSHS imposed civil fines on 2024-11-14.
- before: Washington DSHS imposed a civil fine on 2024-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1695/enforcement%20letters/2024/Brookdale%20Yakima%201695%20CF%2048895%20-%2010%2031%202024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1695/enforcement%20letters/2024/Brookdale%20Yakima%201695%20CF%2048895%20-%2010%2031%202024.pdf). As of 2026-12-06.

### 753579 Annas Homes Inc

- facility_id: `a5bcb802-51b3-42d7-802d-b5f73864b8a5`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-02-13.
- after sentence: Washington DSHS imposed civil fines on 2026-02-13.
- before: Washington DSHS imposed a civil fine on 2026-02-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753579/enforcement%20letters/2026/Gonzalez%20Annas%20Homes%20Inc%20753579%20CF%20CD%2071546%202%209%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-02-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753579/enforcement%20letters/2026/Gonzalez%20Annas%20Homes%20Inc%20753579%20CF%20CD%2071546%202%209%2026.pdf). As of 2026-11-22.

### 2669 Fields Senior Living at Spokane Valley

- facility_id: `a80c3718-7bf6-484f-9043-1ffa5de3d7c5`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-12-04.
- after sentence: Washington DSHS imposed civil fines on 2026-12-04.
- before: Washington DSHS imposed 3 civil fines on 2026-12-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2669/enforcement%20letters/2026/Fields%20Senior%20Living%20at%20Spokane%20Valley%202669%20CF%20CD%2086907%2011%2020%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-12-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2669/enforcement%20letters/2026/Fields%20Senior%20Living%20at%20Spokane%20Valley%202669%20CF%20CD%2086907%2011%2020%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2015 BONAVENTURE OF THE TRI-CITIES

- facility_id: `a851ca18-586f-43e1-93d4-02f3d93febde`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-04-16.
- after sentence: Washington DSHS imposed civil fines on 2025-04-16.
- before: Washington DSHS imposed a civil fine on 2025-04-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2015/enforcement%20letters/2025/BONAVENTURE%20OF%20THE%20TRI-CITIES%202015%20CF%20CD%2055536%204%203%2025.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2025-04-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2015/enforcement%20letters/2025/BONAVENTURE%20OF%20THE%20TRI-CITIES%202015%20CF%20CD%2055536%204%203%2025.pdf). As of 2026-12-27.

### 754652 Asis

- facility_id: `a95ef051-467c-4bda-b53c-28c2d2bea380`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-09-23.
- after sentence: Washington DSHS imposed civil fines on 2026-09-23.
- before: Washington DSHS imposed a civil fine on 2026-09-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754652/enforcement%20letters/2026/Kendagor%20Asis%20754652%20CF%20CD%2075093%209%2010%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-09-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754652/enforcement%20letters/2026/Kendagor%20Asis%20754652%20CF%20CD%2075093%209%2010%2026.pdf). As of 2026-11-22.

### 2209 AEGIS OF MARYMOOR

- facility_id: `a9db9bbf-0d0f-47cb-af43-09c7db6d9566`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-01-11.
- after sentence: Washington DSHS imposed civil fines on 2024-01-11.
- before: Washington DSHS imposed a civil fine on 2024-01-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2209/enforcement%20letters/2024/Aegis%20of%20Marymoor%202209%20%28CF%29%201%2002%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-01-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2209/enforcement%20letters/2024/Aegis%20of%20Marymoor%202209%20%28CF%29%201%2002%202024.pdf). As of 2026-11-22.

### 2451 Columbia Place

- facility_id: `aa62b171-5cae-4b77-bc91-47926ae2267f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-11-01, 2026-03-17.
- after sentence: Washington DSHS imposed civil fines on 2024-11-01 and 2026-03-17.
- before: Washington DSHS imposed 2 civil fines on 2024-11-01, 2026-03-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2451/enforcement%20letters/2024/Columbia%20Place%202451%20CF%20CD%2048913%20-%2010%2021%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2451/enforcement%20letters/2026/Columbia%20Place%202451%20CF%20CD%2073389%203%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-01 and 2026-03-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2451/enforcement%20letters/2024/Columbia%20Place%202451%20CF%20CD%2048913%20-%2010%2021%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2451/enforcement%20letters/2026/Columbia%20Place%202451%20CF%20CD%2073389%203%204%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756169 Bedington Adult Family Home Care

- facility_id: `ab76ab28-72d2-46be-bd71-52ad181760d3`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-06-24.
- after sentence: Washington DSHS imposed civil fines on 2025-06-24.
- before: Washington DSHS imposed 4 civil fines on 2025-06-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756169/enforcement%20letters/2025/An%20Bedington%20Adult%20Family%20Home%20Care%20756169%20CF%20CD%2059688%206%2010%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-06-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756169/enforcement%20letters/2025/An%20Bedington%20Adult%20Family%20Home%20Care%20756169%20CF%20CD%2059688%206%2010%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2670 Weatherly Inn - Renton LLC

- facility_id: `ab90efe6-0587-48df-bd71-9bec1f11f735`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-12.
- after sentence: Washington DSHS imposed civil fines on 2025-11-12.
- before: Washington DSHS imposed a civil fine on 2025-11-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2670/enforcement%20letters/2025/Weatherly%20Inn%20-%20Renton%20LLC%202670%20CF%20CD%2068010%2010%2031%2025.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2025-11-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2670/enforcement%20letters/2025/Weatherly%20Inn%20-%20Renton%20LLC%202670%20CF%20CD%2068010%2010%2031%2025.pdf). As of 2026-12-27.

### 2452 Rose Pointe Assisted Living

- facility_id: `abf8cf58-f95f-4774-b75d-53cda54a869d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 8 civil fines on 2024-08-09, 2025-12-24, 2026-07-24, 2026-08-05.
- after sentence: Washington DSHS imposed civil fines on 2024-08-09, 2025-12-24, 2026-07-24 and 2026-08-05.
- before: Washington DSHS imposed 8 civil fines on 2024-08-09, 2025-12-24, 2026-07-24, 2026-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2024/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2045082%20-%2008%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2025/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2069505%2012%2010%2025%20mh.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2026/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2078484%207%2014%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2026/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2080261%207%2027%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-09, 2025-12-24, 2026-07-24 and 2026-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2024/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2045082%20-%2008%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2025/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2069505%2012%2010%2025%20mh.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2026/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2078484%207%2014%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2452/enforcement%20letters/2026/Rose%20Pointe%20Assisted%20Living%202452%20CF%20CD%2080261%207%2027%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2567 Aegis Living Bellevue Overlake

- facility_id: `ac4e53f1-2202-4106-9cf4-8844e75f333a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-08-13.
- after sentence: Washington DSHS imposed civil fines on 2024-08-13.
- before: Washington DSHS imposed a civil fine on 2024-08-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2567/enforcement%20letters/2024/Aegis%20Living%20Bellevue%20Overlake%202567%20CF%20CD%2045144%20-%2008%2005%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-08-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2567/enforcement%20letters/2024/Aegis%20Living%20Bellevue%20Overlake%202567%20CF%20CD%2045144%20-%2008%2005%202024.pdf). As of 2026-11-22.

### 754935 Bountiful Grace AFH LLC

- facility_id: `ac7fd7e1-71c9-4cc2-b8fa-ecc67590a07b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-04-16.
- after sentence: Washington DSHS imposed civil fines on 2026-04-16.
- before: Washington DSHS imposed a civil fine on 2026-04-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754935/enforcement%20letters/2026/KAGIA%20Bountiful%20Grace%20AFH%20LLC%20754935%20CF%20CD%2075372%204%207%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-04-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754935/enforcement%20letters/2026/KAGIA%20Bountiful%20Grace%20AFH%20LLC%20754935%20CF%20CD%2075372%204%207%2026.pdf). As of 2026-11-22.

### 2637 Vista Manor

- facility_id: `acc8665e-173a-45dc-9a1a-1105572c7d04`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-02.
- after sentence: Washington DSHS imposed civil fines on 2026-06-02.
- before: Washington DSHS imposed a civil fine on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2637/enforcement%20letters/2026/Vista%20Manor%202637%20CF%20CD%2077600%205%2019%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-06-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2637/enforcement%20letters/2026/Vista%20Manor%202637%20CF%20CD%2077600%205%2019%2026.pdf). As of 2026-11-29.

### 2732 Trustwell Living at Evergreen Place

- facility_id: `ae096d32-8926-4705-bbfc-b303197115ac`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-09-03, 2025-11-04.
- after sentence: Washington DSHS imposed civil fines on 2025-09-03 and 2025-11-04.
- before: Washington DSHS imposed 4 civil fines on 2025-09-03, 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2732/enforcement%20letters/2025/Trustwell%20Living%20at%20Evergreen%20Place%202732%20CF%20CD%2063875%208%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2732/enforcement%20letters/2025/Trustwell%20Living%20at%20Evergreen%20Place%202732%20CF%20CD%2067543%2010%2027%2025.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-09-03 and 2025-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2732/enforcement%20letters/2025/Trustwell%20Living%20at%20Evergreen%20Place%202732%20CF%20CD%2063875%208%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2732/enforcement%20letters/2025/Trustwell%20Living%20at%20Evergreen%20Place%202732%20CF%20CD%2067543%2010%2027%2025.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 758587 AZOE ADULT FAMILY HOME

- facility_id: `ae1fc33a-0b38-40a7-920a-29a425409344`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-08-05.
- after sentence: Washington DSHS imposed civil fines on 2026-08-05.
- before: Washington DSHS imposed 2 civil fines on 2026-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758587/enforcement%20letters/2026/Mwanzia%20AZOE%20ADULT%20FAMILY%20HOME%20758587%20CF%20CD%2080248%207%2023%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-08-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758587/enforcement%20letters/2026/Mwanzia%20AZOE%20ADULT%20FAMILY%20HOME%20758587%20CF%20CD%2080248%207%2023%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2705 East Wenatchee Senior Living

- facility_id: `aeb2867e-bd72-458a-b746-47864a024736`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-09-28.
- after sentence: Washington DSHS imposed civil fines on 2026-09-28.
- before: Washington DSHS imposed 2 civil fines on 2026-09-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2705/enforcement%20letters/2026/East%20Wenatchee%20Senior%20Living%202705%20CF%20CD%2076471%209%2015%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-09-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2705/enforcement%20letters/2026/East%20Wenatchee%20Senior%20Living%202705%20CF%20CD%2076471%209%2015%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 753367 Bridges AFH 2

- facility_id: `af0db906-b657-4462-a63b-3bf4c7a2b323`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-08-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753367/inspections/2024/R%20Bridges%20AFH%202%20Inspection%206-27-2024%20-NF.pdf). As of 2026-11-22.
- after: (no banner)

### 756048 Angaza II AFH LLC

- facility_id: `af3ee648-562d-4060-b280-dd785acc0163`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2024-11-26 and lifted them on 2025-01-28.
- after sentence: Washington DSHS placed conditions on the license on 2024-11-26 and lifted effective 2025-01-27 (letter dated 2025-01-28).
- before: Washington DSHS placed conditions on the license on 2024-11-26 and lifted them on 2025-01-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756048/enforcement%20letters/2024/Kanyiri%20-%20Angaza%20II%20AFH%20LLC%20756048%20Cond%20CD%2046923%20-%2011%2015%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756048/enforcement%20letters/2025/Kanyiri%20Angaza%20II%20AFH%20LLC%20756048%20Lift%20Cond%20CD%2051768%201%2027%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2024-11-26 and lifted effective 2025-01-27 (letter dated 2025-01-28). Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756048/enforcement%20letters/2024/Kanyiri%20-%20Angaza%20II%20AFH%20LLC%20756048%20Cond%20CD%2046923%20-%2011%2015%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756048/enforcement%20letters/2025/Kanyiri%20Angaza%20II%20AFH%20LLC%20756048%20Lift%20Cond%20CD%2051768%201%2027%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1565 UNIVERSITY HOUSE AT ISSAQUAH

- facility_id: `b03ed0d7-ce76-4791-8990-648f6d05977d`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-03-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-08-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-03-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1565/inspections/2024/R%20UNIVERSITY%20HOUSE%20AT%20ISSAQUAH%20inspection%2012-28-2023%20-%20CS.pdf). As of 2026-12-06.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-08-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1565/inspections/2025/R%20UNIVERSITY%20HOUSE%20AT%20ISSAQUAH%2061133%2064423%20-%20SW.pdf). As of 2026-12-06.

### 2761 The Village Senior Living

- facility_id: `b3cffa4f-7174-4757-93b5-3108afb9864d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-04-22.
- after sentence: Washington DSHS imposed civil fines on 2026-04-22.
- before: Washington DSHS imposed 3 civil fines on 2026-04-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2761/enforcement%20letters/2026/The%20Village%20Senior%20Living%202761%20CF%20CD%2075541%204%2010%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-04-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2761/enforcement%20letters/2026/The%20Village%20Senior%20Living%202761%20CF%20CD%2075541%204%2010%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756400 Beacons of Hope Adult Family Home LLC

- facility_id: `b4104605-cfc4-4d7c-a606-86032a79702f`
- tier stored 1, main 1, branch 1
- review_status: approved
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2026-09-15, issued a Stop Placement order on 2026-05-29, and mailed that notice again on 2026-10-22.
- after sentence: Washington DSHS revoked the license on 2026-09-15. Washington DSHS issued a Stop Placement order on 2026-09-15. Washington DSHS mailed that notice again on 2026-10-22.
- before: Washington DSHS revoked the license on 2026-09-15, issued a Stop Placement order on 2026-05-29, and mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Cont%20SP%20CD%2074545%205%2018%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2026-09-15. Washington DSHS issued a Stop Placement order on 2026-09-15. Washington DSHS mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1268 HAWTHORNE COURT

- facility_id: `b5e20bfa-0ac3-48aa-b3e4-2de0a55a448e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-07-09.
- after sentence: Washington DSHS imposed civil fines on 2025-07-09.
- before: Washington DSHS imposed a civil fine on 2025-07-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1268/enforcement%20letters/2025/HAWTHORNE%20COURT%201268%20CF%20CD%2060274%206%2025%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-07-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1268/enforcement%20letters/2025/HAWTHORNE%20COURT%201268%20CF%20CD%2060274%206%2025%2025.pdf). As of 2026-12-06.

### 2701 Riverview Manor

- facility_id: `b5fd28e7-0a21-4517-b9d8-8378dbf2e30d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2026-05-20, 2026-07-16, 2026-09-11, 2026-11-16.
- after sentence: Washington DSHS imposed civil fines on 2026-05-20, 2026-07-16, 2026-09-11 and 2026-11-16.
- before: Washington DSHS imposed 4 civil fines on 2026-05-20, 2026-07-16, 2026-09-11, 2026-11-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2074778%205%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2079435%207%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2083025%208%2031%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2085331%2011%204%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-20, 2026-07-16, 2026-09-11 and 2026-11-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2074778%205%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2079435%207%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2083025%208%2031%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2701/enforcement%20letters/2026/Riverview%20Manor%202701%20CF%20CD%2085331%2011%204%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2671 Wedgewood Park Senior Living

- facility_id: `b658a604-7aa2-4562-9a0e-c1589a6fe307`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-04-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-12-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-04-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2671/inspections/2024/R%20Royal%20Park%20Retirement%20Center%20Inspection%2002-15-2024%20-%20KP.pdf). As of 2026-12-06.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2671/inspections/2025/R%20Royal%20Park%20Retirement%20Center%2066877%2070092-ew.pdf). As of 2026-12-06.

### 2424 Welcome Home (Oak Harbor Senior Memory Care)

- facility_id: `b681d643-c3a1-410c-a138-ca8675320a05`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-12-16, 2026-02-20.
- after sentence: Washington DSHS imposed civil fines on 2025-12-16 and 2026-02-20.
- before: Washington DSHS imposed 5 civil fines on 2025-12-16, 2026-02-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2424/enforcement%20letters/2025/Welcome%20Home%20Oak%20Harbor%20Senior%20Memory%20Care%202424%20CF%20CD%2068896%2012%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2424/enforcement%20letters/2026/Welcome%20Home%20Oak%20Harbor%20Senior%20Memory%20Care%202424%20CF%20CD%2072339%202%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-12-16 and 2026-02-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2424/enforcement%20letters/2025/Welcome%20Home%20Oak%20Harbor%20Senior%20Memory%20Care%202424%20CF%20CD%2068896%2012%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2424/enforcement%20letters/2026/Welcome%20Home%20Oak%20Harbor%20Senior%20Memory%20Care%202424%20CF%20CD%2072339%202%2013%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2513 Pine Ridge Alzheimer's Special Care Center

- facility_id: `b6ae292a-4804-4f32-b050-b1eb4e9cf240`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-05-27, 2025-07-29, 2025-10-07.
- after sentence: Washington DSHS imposed civil fines on 2025-05-27, 2025-07-29 and 2025-10-07.
- before: Washington DSHS imposed 3 civil fines on 2025-05-27, 2025-07-29, 2025-10-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2059237%205%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2062449%207%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2065922%209%2025%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-05-27, 2025-07-29 and 2025-10-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2059237%205%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2062449%207%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2513/enforcement%20letters/2025/Pine%20Ridge%20Alzheimers%20Special%20Care%20Center%202513%20CF%20CD%2065922%209%2025%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756604 Angelic Adult Care LLC

- facility_id: `b6f9c257-d56f-48da-b69b-d2dfccf41b59`
- tier stored 1, main 1, branch 1
- review_status: approved
- cause: branch differs from main
- before sentence: Washington DSHS revoked the license on 2026-02-24, issued a Stop Placement order on 2026-02-24, and placed conditions on the license on 2026-02-24.
- after sentence: Washington DSHS revoked the license on 2026-02-24. Washington DSHS issued a Stop Placement order on 2026-02-24. Washington DSHS placed conditions on the license on 2026-02-24.
- before: Washington DSHS revoked the license on 2026-02-24, issued a Stop Placement order on 2026-02-24, and placed conditions on the license on 2026-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756604/enforcement%20letters/2026/Starbuck%20Angelic%20Adult%20Care%20LLC%20756604%20Rev%20Cont%20SP%20Cont%20and%20Amended%20Cond%20CD%2071934%202%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS revoked the license on 2026-02-24. Washington DSHS issued a Stop Placement order on 2026-02-24. Washington DSHS placed conditions on the license on 2026-02-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756604/enforcement%20letters/2026/Starbuck%20Angelic%20Adult%20Care%20LLC%20756604%20Rev%20Cont%20SP%20Cont%20and%20Amended%20Cond%20CD%2071934%202%209%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2614 Renton Assisted Living

- facility_id: `b7568987-7a0c-4cfd-9703-2a530df26244`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2024-03-07 and lifted them on 2024-10-02, issued a Stop Placement order on 2025-07-30 and lifted it on 2025-10-31, and imposed 13 civil fines on 2023-12-21, 2024-03-07, 2024-07-29, 2024-12-19, 2025-02-04, 2025-04-18, 2025-09-18, 2026-06-16, 2026-08-11.
- after sentence: Washington DSHS placed conditions on the license on 2024-03-07 and lifted effective 2024-04-16 (letter dated 2024-10-02). Washington DSHS issued a Stop Placement order on 2025-07-30 and lifted effective 2025-10-29 (letter dated 2025-10-31). Washington DSHS imposed civil fines on 2024-03-07, 2024-07-29, 2024-12-19, 2025-02-04, 2025-04-18, 2025-09-18, 2026-06-16 and 2026-08-11.
- before: Washington DSHS placed conditions on the license on 2024-03-07 and lifted them on 2024-10-02, issued a Stop Placement order on 2025-07-30 and lifted it on 2025-10-31, and imposed 13 civil fines on 2023-12-21, 2024-03-07, 2024-07-29, 2024-12-19, 2025-02-04, 2025-04-18, 2025-09-18, 2026-06-16, 2026-08-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20%28CF%20and%20Cond%29%20CD%2037096%20-%202%2026%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20Lift%20Cond%20CD%2037096%20-%2004%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20SP%20CD%2061634%207%2017%202025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20Lift%20SP%20CD%2068005%2010%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2023/Renton%20Assisted%20Living%202614%20%28CF%29%2012%2008%202023.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20CF%20CD%2044033%20-%2007%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20CF%20CD%2051312%20-%2012%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20CD%2053502%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20CD%2057078%204%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20and%20Cont%20SP%20CD%2065090%209%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2026/Renton%20Assisted%20Living%202614%20CF%20CD%2077542%206%204%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2026/Renton%20Assisted%20Living%202614%20CF%20CD%2081109%207%2028%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2024-03-07 and lifted effective 2024-04-16 (letter dated 2024-10-02). Washington DSHS issued a Stop Placement order on 2025-07-30 and lifted effective 2025-10-29 (letter dated 2025-10-31). Washington DSHS imposed civil fines on 2024-03-07, 2024-07-29, 2024-12-19, 2025-02-04, 2025-04-18, 2025-09-18, 2026-06-16 and 2026-08-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20%28CF%20and%20Cond%29%20CD%2037096%20-%202%2026%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20Lift%20Cond%20CD%2037096%20-%2004%2016%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20SP%20CD%2061634%207%2017%202025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20Lift%20SP%20CD%2068005%2010%2029%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20CF%20CD%2044033%20-%2007%2017%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2024/Renton%20Assisted%20Living%202614%20CF%20CD%2051312%20-%2012%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20CD%2053502%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20CD%2057078%204%209%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2025/Renton%20Assisted%20Living%202614%20CF%20and%20Cont%20SP%20CD%2065090%209%208%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2026/Renton%20Assisted%20Living%202614%20CF%20CD%2077542%206%204%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2614/enforcement%20letters/2026/Renton%20Assisted%20Living%202614%20CF%20CD%2081109%207%2028%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2097 HIGHGATE SENIOR LIVING

- facility_id: `b8c8c2c4-25c8-4418-9a9c-4f6cad2b7c1b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-03-13.
- after sentence: Washington DSHS imposed civil fines on 2024-03-13.
- before: Washington DSHS imposed a civil fine on 2024-03-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2097/enforcement%20letters/2024/Highgate%20Senior%20Living%202097%20%28CF%29%20CD%2037212%20-%2002%2029%202024.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2024-03-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2097/enforcement%20letters/2024/Highgate%20Senior%20Living%202097%20%28CF%29%20CD%2037212%20-%2002%2029%202024.pdf). As of 2026-11-29.

### 1020 COUNTRY MEADOW VILLAGE

- facility_id: `b94d6e08-83d3-4efe-b576-989d01a63408`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-09-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-04-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-09-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1020/inspections/2024/R%20COUNTRY%20MEADOW%20VILLAGE%20Inspection%2008-02-2024%20-%20SI.pdf). As of 2026-12-06.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-04-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1020/inspections/2026/R%20COUNTRY%20MEADOW%20VILLAGE%2073304%2076382-ew.pdf). As of 2026-12-06.

### 2496 The Cottages of Renton

- facility_id: `b9b832df-57c5-4f9b-bb72-099936dd8c2e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-09-23.
- after sentence: Washington DSHS imposed civil fines on 2025-09-23.
- before: Washington DSHS imposed 2 civil fines on 2025-09-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2496/enforcement%20letters/2025/The%20Cottages%20of%20Renton%20LIC%202496%20CF%20CD%2065549%209%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-09-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2496/enforcement%20letters/2025/The%20Cottages%20of%20Renton%20LIC%202496%20CF%20CD%2065549%209%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1278 HILLTOP MANOR BOARDING HOME

- facility_id: `b9d8741f-526a-415c-a6a8-e65eef889e9d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-01-30, 2025-06-25, 2026-12-09.
- after sentence: Washington DSHS imposed civil fines on 2025-01-30, 2025-06-25 and 2026-12-09.
- before: Washington DSHS imposed 3 civil fines on 2025-01-30, 2025-06-25, 2026-12-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2025/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2051946%20-%201%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2025/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2060695%206%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2026/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2086434%2011%2024%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-01-30, 2025-06-25 and 2026-12-09. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2025/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2051946%20-%201%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2025/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2060695%206%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1278/enforcement%20letters/2026/HILLTOP%20MANOR%20BOARDING%20HOME%201278%20CF%20CD%2086434%2011%2024%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 754702 Bella Vue AFH LLC

- facility_id: `ba786069-77fa-40c7-b5a6-25abe6d25c4c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-10-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754702/inspections/2023/R%20Bella%20Vue%20AFH%20LLC%20Inspection%2011-13-2023%20-%20EL.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754702/inspections/2025/R%20Bella%20Vue%20AFH%20LLC%2066203%2068047-ew.pdf). As of 2026-11-22.

### 2632 Community Pride Sunnyside LLC

- facility_id: `bb6884e3-00ed-419a-8bc4-b8d930143cb1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-01-25, 2024-03-21.
- after sentence: Washington DSHS imposed civil fines on 2024-01-25 and 2024-03-21.
- before: Washington DSHS imposed 5 civil fines on 2024-01-25, 2024-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2632/enforcement%20letters/2024/Community%20Pride%20Sunnyside%20LLC%202632%20%28CF%29%20CD%2034031%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2632/enforcement%20letters/2024/Community%20Pride%20Sunnyside%20LLC%202632%20%28CF%29%20CD%2037489%20-%2003%2011%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-25 and 2024-03-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2632/enforcement%20letters/2024/Community%20Pride%20Sunnyside%20LLC%202632%20%28CF%29%20CD%2034031%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2632/enforcement%20letters/2024/Community%20Pride%20Sunnyside%20LLC%202632%20%28CF%29%20CD%2037489%20-%2003%2011%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1810 PARK VISTA RETIREMENT& ASSISTED LIVING COMMUNITY

- facility_id: `c0664567-4c9f-4444-90d3-652ab08bd64c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2024-11-08, 2024-12-12, 2025-02-20, 2026-01-15, 2026-05-01.
- after sentence: Washington DSHS imposed civil fines on 2024-11-08, 2024-12-12, 2025-02-20, 2026-01-15 and 2026-05-01.
- before: Washington DSHS imposed 6 civil fines on 2024-11-08, 2024-12-12, 2025-02-20, 2026-01-15, 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2024/Park%20Vista%20Retirement%20%20Assisted%20Living%20Community%201810%20CF%20CD%2049050%2010%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2024/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2051087%20-%2012%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2025/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2054502%20-%202%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2026/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2071160%201%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2026/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2076487%204%2027%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-11-08, 2024-12-12, 2025-02-20, 2026-01-15 and 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2024/Park%20Vista%20Retirement%20%20Assisted%20Living%20Community%201810%20CF%20CD%2049050%2010%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2024/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2051087%20-%2012%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2025/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2054502%20-%202%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2026/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2071160%201%208%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1810/enforcement%20letters/2026/PARK%20VISTA%20RETIREMENT%20ASSISTED%20LIVING%20COMMUNITY%201810%20CF%20CD%2076487%204%2027%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 754760 Ashford at Rotary Park

- facility_id: `c10cd7f9-9424-444d-99da-0fc58a3d481e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-02-10.
- after sentence: Washington DSHS imposed civil fines on 2026-02-10.
- before: Washington DSHS imposed a civil fine on 2026-02-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754760/enforcement%20letters/2026/Troy%20Ashford%20at%20Rotary%20Park%20754760%20CF%20CD%2072326%202%203%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-02-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/754760/enforcement%20letters/2026/Troy%20Ashford%20at%20Rotary%20Park%20754760%20CF%20CD%2072326%202%203%2026.pdf). As of 2026-11-22.

### 2593 Vineyard Park of Covington

- facility_id: `c2054f79-630e-45b2-8aae-2b36b3cbd127`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-04-12.
- after sentence: Washington DSHS imposed civil fines on 2024-04-12.
- before: Washington DSHS imposed 3 civil fines on 2024-04-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2593/enforcement%20letters/2024/Vineyard%20Park%20of%20Covington%202593%20%28CF%29%20CD%2039426%20-%2004%2008%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2593/enforcement%20letters/2024/Vineyard%20Park%20of%20Covington%202593%20%28CF%29%20CD%2039426%20-%2004%2008%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1993 ARBOR VILLAGE RETIREMENT & ASSISTED LIVING COMMUNITY

- facility_id: `c3b2b1b4-737b-48ff-b0e7-0cf2acaeace6`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-04-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-04-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1993/inspections/2025/R%20ARBOR%20VILLAGE%20RETIREMENT%20%20ASSISTED%20LIVING%20COMMUNITY%2054682%2058134-ew.pdf). As of 2026-12-06.
- after: (no banner)

### 2506 Merrill Gardens at Auburn

- facility_id: `c5781397-7506-4805-b253-995faacf89a7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-01-15.
- after sentence: Washington DSHS imposed civil fines on 2025-01-15.
- before: Washington DSHS imposed 3 civil fines on 2025-01-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2506/enforcement%20letters/2025/Merrill%20Gardens%20at%20Auburn%202506%20CF%20CD%2052301%20-%2001%2003%202025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-01-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2506/enforcement%20letters/2025/Merrill%20Gardens%20at%20Auburn%202506%20CF%20CD%2052301%20-%2001%2003%202025.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 362 WARM BEACH HEALTH CARE CENTER

- facility_id: `c5ddb274-6acf-4b73-a80a-fcff7bf682ac`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-04.
- after sentence: Washington DSHS imposed civil fines on 2026-06-04.
- before: Washington DSHS imposed a civil fine on 2026-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/362/enforcement%20letters/2026/WARM%20BEACH%20HEALTH%20CARE%20CENTER%20362%20CF%20CD%2077479%205%2021%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/362/enforcement%20letters/2026/WARM%20BEACH%20HEALTH%20CARE%20CENTER%20362%20CF%20CD%2077479%205%2021%2026.pdf). As of 2026-11-29.

### 2580 Kadie Glen Assisted Living

- facility_id: `c6526a80-bca8-446d-b563-2e1260ef961a`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2024-03-06.
- after sentence: Washington DSHS imposed civil fines on 2024-03-06.
- before: Washington DSHS imposed 3 civil fines on 2024-03-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2580/enforcement%20letters/2024/Kadie%20Glen%20Assisted%20Living%202580%20%28CF%29%20CD%2035712%20-%202%2022%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2580/enforcement%20letters/2024/Kadie%20Glen%20Assisted%20Living%202580%20%28CF%29%20CD%2035712%20-%202%2022%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2225 HIGHGATE SENIOR LIVING

- facility_id: `c8195932-36f0-435b-9513-b7919eadd7e8`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-05-01.
- after sentence: Washington DSHS imposed civil fines on 2026-05-01.
- before: Washington DSHS imposed a civil fine on 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2225/enforcement%20letters/2026/HIGHGATE%20SENIOR%20LIVING%202225%20CF%20CD%2075610%204%2027%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2225/enforcement%20letters/2026/HIGHGATE%20SENIOR%20LIVING%202225%20CF%20CD%2075610%204%2027%2026.pdf). As of 2026-11-29.

### 1613 RIVER MOUNTAIN VILLAGE ASSISTED LIVING

- facility_id: `c9af1250-3757-4f1e-9643-6e35abcb1b70`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-08-29, 2025-10-14, 2026-12-16.
- after sentence: Washington DSHS imposed civil fines on 2025-08-29, 2025-10-14 and 2026-12-16.
- before: Washington DSHS imposed 5 civil fines on 2025-08-29, 2025-10-14, 2026-12-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2025/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2064229%208%2019%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2025/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2066328%2010%202%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2026/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2087071%2012%208%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-29, 2025-10-14 and 2026-12-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2025/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2064229%208%2019%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2025/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2066328%2010%202%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1613/enforcement%20letters/2026/RIVER%20MOUNTAIN%20VILLAGE%20ASSISTED%20LIVING%201613%20CF%20CD%2087071%2012%208%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2415 Wenatchee Senior Living

- facility_id: `cab395f6-21a0-4ab8-86d9-4127990d54b8`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2026-05-13, 2026-10-02.
- after sentence: Washington DSHS imposed civil fines on 2026-05-13 and 2026-10-02.
- before: Washington DSHS imposed 4 civil fines on 2026-05-13, 2026-10-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2415/enforcement%20letters/2026/Wenatchee%20Senior%20Living%202415%20CF%20CD%2075807%205%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2415/enforcement%20letters/2026/Wenatchee%20Senior%20Living%202415%20CF%20CD%2080747%209%2022%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-13 and 2026-10-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2415/enforcement%20letters/2026/Wenatchee%20Senior%20Living%202415%20CF%20CD%2075807%205%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2415/enforcement%20letters/2026/Wenatchee%20Senior%20Living%202415%20CF%20CD%2080747%209%2022%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 569 Josephine Caring Community

- facility_id: `cc3f1bec-f314-4804-8d28-f8e974bec96d`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-02-03.
- after sentence: Washington DSHS imposed civil fines on 2026-02-03.
- before: Washington DSHS imposed 3 civil fines on 2026-02-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/569/enforcement%20letters/2026/Josephine%20Caring%20Community%20569%20CF%20CD%2071346%201%2026%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-02-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/569/enforcement%20letters/2026/Josephine%20Caring%20Community%20569%20CF%20CD%2071346%201%2026%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2227 The Hampton at Salmon Creek Memory Care Community

- facility_id: `cc867fb2-bcb7-4468-b54e-c64642a7d28f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2026-05-28, 2026-06-03, 2026-10-27.
- after sentence: Washington DSHS imposed civil fines on 2026-05-28 and 2026-10-27.
- before: Washington DSHS imposed 3 civil fines on 2026-05-28, 2026-06-03, 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2227/enforcement%20letters/2026/The%20Hampton%20at%20Salmon%20Creek%20Memory%20Care%20Community%202227%20CF%20CD%2075317%205%2015%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2227/enforcement%20letters/2026/The%20Hampton%20at%20Salmon%20Creek%20Memory%20Care%20Community%202227%20Recission%20of%20CF%20CD%2075317%205%2015%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2227/enforcement%20letters/2026/The%20Hampton%20at%20Salmon%20Creek%20Memory%20Care%20Community%202227%20CF%20CD%2081067%2010%2015%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-28 and 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2227/enforcement%20letters/2026/The%20Hampton%20at%20Salmon%20Creek%20Memory%20Care%20Community%202227%20CF%20CD%2075317%205%2015%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2227/enforcement%20letters/2026/The%20Hampton%20at%20Salmon%20Creek%20Memory%20Care%20Community%202227%20CF%20CD%2081067%2010%2015%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756266 Beloved Homecare

- facility_id: `cd0ffc29-a3aa-4a79-96e9-643d7c13c261`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756266/investigations/2023/R%20Beloved%20Homecare%20Complaint%2010-17-2023%20-%20LT.pdf). As of 2026-11-22.
- after: (no banner)

### 2566 Kenmore Senior Living

- facility_id: `cd378a58-f4b0-4ddc-989c-6bb6aaf340f4`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-01-22, 2024-10-24, 2024-11-13, 2024-11-13, 2026-05-28.
- after sentence: Washington DSHS imposed civil fines on 2024-01-22, 2024-10-24, 2024-11-13, 2024-11-13 and 2026-05-28.
- before: Washington DSHS imposed 5 civil fines on 2024-01-22, 2024-10-24, 2024-11-13, 2024-11-13, 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20%28CF%29%20CD%2032732%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2047313%20-%2010%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2049479%20-%2010%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2049502%20-%2011%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2026/Kenmore%20Senior%20Living%202566%20CF%20CD%2077271%205%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-22, 2024-10-24, 2024-11-13, 2024-11-13 and 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20%28CF%29%20CD%2032732%20-%201%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2047313%20-%2010%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2049479%20-%2010%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2024/Kenmore%20Senior%20Living%202566%20CF%20CD%2049502%20-%2011%2001%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2566/enforcement%20letters/2026/Kenmore%20Senior%20Living%202566%20CF%20CD%2077271%205%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2472 Cogir Vancouver Orchards

- facility_id: `cda1507c-26a1-40a6-969d-26a3db24f026`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-04-14.
- after sentence: Washington DSHS imposed civil fines on 2026-04-14.
- before: Washington DSHS imposed a civil fine on 2026-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2472/enforcement%20letters/2026/Cogir%20Vancouver%20Orchards%202472%20CF%20CD%2072969%204%202%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2472/enforcement%20letters/2026/Cogir%20Vancouver%20Orchards%202472%20CF%20CD%2072969%204%202%2026.pdf). As of 2026-11-29.

### 1254 ROCK COVE ASSISTED LIVING

- facility_id: `ce5ab12a-754c-45b5-a914-dda092fced7c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-26.
- after sentence: Washington DSHS imposed civil fines on 2025-03-26.
- before: Washington DSHS imposed a civil fine on 2025-03-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1254/enforcement%20letters/2025/ROCK%20COVE%20ASSISTED%20LIVING%201254%20CF%20CD%2055250%203%2013%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-03-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1254/enforcement%20letters/2025/ROCK%20COVE%20ASSISTED%20LIVING%201254%20CF%20CD%2055250%203%2013%2025.pdf). As of 2026-12-06.

### 757003 AT COMFORT AFH LLC

- facility_id: `ce9d53ab-3511-457c-8895-6a8e874f754e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-03.
- after sentence: Washington DSHS imposed civil fines on 2025-03-03.
- before: Washington DSHS imposed a civil fine on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757003/enforcement%20letters/2025/Ngwaro%20AT%20COMFORT%20AFH%20LLC%20757003%20CF%20CD%2054931%202%2025%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757003/enforcement%20letters/2025/Ngwaro%20AT%20COMFORT%20AFH%20LLC%20757003%20CF%20CD%2054931%202%2025%2025.pdf). As of 2026-11-22.

### 2529 Van Vista Assisted Living

- facility_id: `ceaaa838-1a9b-49ef-af6c-f0fe156c7a45`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-04-02.
- after sentence: Washington DSHS imposed civil fines on 2025-04-02.
- before: Washington DSHS imposed a civil fine on 2025-04-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2529/enforcement%20letters/2025/Van%20Vista%20Assisted%20Living%202529%20CF%20CD%2055089%203%2021%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-04-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2529/enforcement%20letters/2025/Van%20Vista%20Assisted%20Living%202529%20CF%20CD%2055089%203%2021%2025.pdf). As of 2026-12-06.

### 1580 CANTERBURY GARDENS

- facility_id: `cf327d1c-4190-480f-baa8-8cd7f6ee34e0`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-05-30.
- after sentence: Washington DSHS imposed civil fines on 2025-05-30.
- before: Washington DSHS imposed a civil fine on 2025-05-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1580/enforcement%20letters/2025/CANTERBURY%20GARDENS%201580%20CF%20CD%2059950%205%2021%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-05-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1580/enforcement%20letters/2025/CANTERBURY%20GARDENS%201580%20CF%20CD%2059950%205%2021%2025.pdf). As of 2026-11-22.

### 2592 Aegis Living Shoreline

- facility_id: `d00e83db-6a8d-4959-a9a7-13dcc4ca858e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-11-10.
- after sentence: Washington DSHS imposed civil fines on 2025-11-10.
- before: Washington DSHS imposed 3 civil fines on 2025-11-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2592/enforcement%20letters/2025/Aegis%20Living%20Shoreline%202592%20CF%20CD%2067388%2010%2030%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-10. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2592/enforcement%20letters/2025/Aegis%20Living%20Shoreline%202592%20CF%20CD%2067388%2010%2030%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1568 FOUNTAIN COURT ASSISTED LIVING

- facility_id: `d0791431-32cc-4daa-9b4f-3c8e825e4e2e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-12-26.
- after sentence: Washington DSHS imposed civil fines on 2024-12-26.
- before: Washington DSHS imposed 4 civil fines on 2024-12-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1568/enforcement%20letters/2024/FOUNTAIN%20COURT%20ASSISTED%20LIVING%201568%20CF%20CD%2051466%20-%2012%2012%202024.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-12-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1568/enforcement%20letters/2024/FOUNTAIN%20COURT%20ASSISTED%20LIVING%201568%20CF%20CD%2051466%20-%2012%2012%202024.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2754 Sunnyside Care

- facility_id: `d2637848-fef8-40bd-bbaf-fd5c187e1b6d`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-06.
- after sentence: Washington DSHS imposed civil fines on 2025-11-06.
- before: Washington DSHS imposed a civil fine on 2025-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2754/enforcement%20letters/2025/Sunnyside%20Care%202754%20CF%20CD%2066759%2010%2028%2025.pdf). As of 2026-12-13.
- after: Washington DSHS imposed civil fines on 2025-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2754/enforcement%20letters/2025/Sunnyside%20Care%202754%20CF%20CD%2066759%2010%2028%2025.pdf). As of 2026-12-13.

### 2127 THE BLAIR HOUSE

- facility_id: `d2f48ca8-8e70-4e00-b466-4e4193aa3aa4`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 10 civil fines on 2024-01-26, 2024-03-13, 2025-07-29, 2026-11-20.
- after sentence: Washington DSHS imposed civil fines on 2024-01-26, 2024-03-13, 2025-07-29 and 2026-11-20.
- before: Washington DSHS imposed 10 civil fines on 2024-01-26, 2024-03-13, 2025-07-29, 2026-11-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2024/The%20Blair%20House%202127%20%28CF%29%20CD35040%20-%2001%2016%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2024/The%20Blair%20House%202127%20%28CF%29%20CD%2037865%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2025/THE%20BLAIR%20HOUSE%202127%20CF%20CD%2062667%207%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2026/THE%20BLAIR%20HOUSE%202127%20CF%20CD%2086020%2011%206%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-26, 2024-03-13, 2025-07-29 and 2026-11-20. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2024/The%20Blair%20House%202127%20%28CF%29%20CD35040%20-%2001%2016%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2024/The%20Blair%20House%202127%20%28CF%29%20CD%2037865%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2025/THE%20BLAIR%20HOUSE%202127%20CF%20CD%2062667%207%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2127/enforcement%20letters/2026/THE%20BLAIR%20HOUSE%202127%20CF%20CD%2086020%2011%206%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2470 Maplewood Gardens Assisted Living

- facility_id: `d397aa58-c238-4dd6-a454-3e1d34def405`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 9 civil fines on 2024-02-20, 2024-11-07, 2025-06-25, 2025-08-20, 2025-11-19, 2025-12-12, 2026-01-14.
- after sentence: Washington DSHS imposed civil fines on 2024-02-20, 2024-11-07, 2025-06-25, 2025-08-20, 2025-11-19, 2025-12-12 and 2026-01-14.
- before: Washington DSHS imposed 9 civil fines on 2024-02-20, 2024-11-07, 2025-06-25, 2025-08-20, 2025-11-19, 2025-12-12, 2026-01-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2024/Maplewood%20Gardens%20Assisted%20Living%202470%20%28CF%29%20CD%2035081%20-%202%2007%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2024/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2048960%20-%2010%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2060598%206%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2063821%208%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2066954%2011%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2069051%2012%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2026/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2070226%201%205%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-20, 2024-11-07, 2025-06-25, 2025-08-20, 2025-11-19, 2025-12-12 and 2026-01-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2024/Maplewood%20Gardens%20Assisted%20Living%202470%20%28CF%29%20CD%2035081%20-%202%2007%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2024/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2048960%20-%2010%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2060598%206%2011%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2063821%208%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2066954%2011%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2025/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2069051%2012%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2470/enforcement%20letters/2026/Maplewood%20Gardens%20Assisted%20Living%202470%20CF%20CD%2070226%201%205%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2035 GUARDIAN ANGEL HOMES LIBERTY LAKE

- facility_id: `d3c80cff-d731-4557-a447-d0ab878c11e2`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-03-12.
- after sentence: Washington DSHS imposed civil fines on 2024-03-12.
- before: Washington DSHS imposed a civil fine on 2024-03-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2035/enforcement%20letters/2024/Guardian%20Angel%20Homes%20Liberty%20Lake%202035%20%28CF%29%20CD%2036099%20-%202%2029%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-03-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2035/enforcement%20letters/2024/Guardian%20Angel%20Homes%20Liberty%20Lake%202035%20%28CF%29%20CD%2036099%20-%202%2029%202024.pdf). As of 2026-11-22.

### 756205 Bothell Adult Family Home 3

- facility_id: `d40ef520-a85c-4497-9f84-e77df9170904`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-06-11.
- after sentence: Washington DSHS imposed civil fines on 2026-06-11.
- before: Washington DSHS imposed 2 civil fines on 2026-06-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756205/enforcement%20letters/2026/Ogureno%20Bothell%20Adult%20Family%20Home%203%20756205%20CF%20CD%2078272%206%201%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-06-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756205/enforcement%20letters/2026/Ogureno%20Bothell%20Adult%20Family%20Home%203%20756205%20CF%20CD%2078272%206%201%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 621301 APPLE CREEK

- facility_id: `d5895f5c-176e-4341-a03e-ac45b5029c4e`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 3 civil fines on 2025-04-07.
- after sentence: Washington DSHS imposed civil fines on 2025-04-07.
- before: Washington DSHS imposed 3 civil fines on 2025-04-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/621301/enforcement%20letters/2025/Miller%20APPLE%20CREEK%20AFH%20621301%20CF%20CD%2056392%203%2025%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/621301/enforcement%20letters/2025/Miller%20APPLE%20CREEK%20AFH%20621301%20CF%20CD%2056392%203%2025%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2627 Gig Harbor Memory Care

- facility_id: `d596307c-4a98-4bd5-a8c6-bfa00baa2d84`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2025-07-03, 2025-08-21, 2025-10-02.
- after sentence: Washington DSHS imposed civil fines on 2025-07-03, 2025-08-21 and 2025-10-02.
- before: Washington DSHS imposed 6 civil fines on 2025-07-03, 2025-08-21, 2025-10-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2060819%206%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2063876%208%208%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2066002%209%2019%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-07-03, 2025-08-21 and 2025-10-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2060819%206%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2063876%208%208%202025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2627/enforcement%20letters/2025/Gig%20Harbor%20Memory%20Care%202627%20CF%20CD%2066002%209%2019%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2427 Bridgeport Place

- facility_id: `d61e43e5-51e1-40f0-9160-fcf8ddc1b24d`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2427/investigations/2023/R%20Bridgeport%20Place%20Complaint%2006-23-2023%20-%20EL.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-07-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2427/inspections/2025/R%20Bridgeport%20Place%2058763%2063296%20-%20SI.pdf). As of 2026-11-22.

### 1946 The Hampton Alzheimers Community

- facility_id: `d6ac8d72-d208-4eca-95e2-5f2e2a0d7374`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-23.
- after sentence: Washington DSHS imposed civil fines on 2026-06-23.
- before: Washington DSHS imposed a civil fine on 2026-06-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1946/enforcement%20letters/2026/The%20Hampton%20Alzheimers%20Community%201946%20CF%20CD%2078139%206%2010%2026.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2026-06-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1946/enforcement%20letters/2026/The%20Hampton%20Alzheimers%20Community%201946%20CF%20CD%2078139%206%2010%2026.pdf). As of 2026-11-29.

### 1795 FIRWOOD

- facility_id: `d79e7079-9481-4691-8bf7-c2d0e41df5b8`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-03.
- after sentence: Washington DSHS imposed civil fines on 2025-03-03.
- before: Washington DSHS imposed a civil fine on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1795/enforcement%20letters/2025/FIRWOOD%201795%20CF%20CD%2054895%20-%202%2019%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-03-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1795/enforcement%20letters/2025/FIRWOOD%201795%20CF%20CD%2054895%20-%202%2019%2025.pdf). As of 2026-12-06.

### 2172 OVENELL HOME ALF INC

- facility_id: `d7ac1225-fb60-4b43-b9c9-167c7d5f0f6c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-06-05.
- after sentence: Washington DSHS imposed civil fines on 2025-06-05.
- before: Washington DSHS imposed a civil fine on 2025-06-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2172/enforcement%20letters/2025/OVENELL%20HOME%20ALF%20INC%202172%20CF%20CD%2059066%205%2023%202025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-06-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2172/enforcement%20letters/2025/OVENELL%20HOME%20ALF%20INC%202172%20CF%20CD%2059066%205%2023%202025.pdf). As of 2026-12-06.

### 2503 The Orchards at Grandview

- facility_id: `d9bf1703-3fd4-4ae1-a58c-0a68b7f3d601`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS imposed a civil fine on 2023-12-13.
- after sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-01-01.
- before: Washington DSHS imposed a civil fine on 2023-12-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2503/enforcement%20letters/2023/The%20Orchards%20at%20Grandview%202503%20%28CF%29%2012%2004%202023.pdf). As of 2026-11-22.
- after: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-01-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2503/investigations/2026/R%20The%20Orchards%20at%20Grandview%2068992%2071459-ew.pdf). As of 2026-11-22.

### 2578 Deer Ridge Memory Care Community

- facility_id: `d9dc9659-6dde-4f54-a38f-822cc26b24d1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 8 civil fines on 2024-02-15, 2024-06-05, 2025-07-02, 2025-07-15, 2026-10-05.
- after sentence: Washington DSHS imposed civil fines on 2024-02-15, 2024-06-05, 2025-07-02, 2025-07-15 and 2026-10-05.
- before: Washington DSHS imposed 8 civil fines on 2024-02-15, 2024-06-05, 2025-07-02, 2025-07-15, 2026-10-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2024/Deer%20Ridge%20Memory%20Care%20Community%202578%20%28CF%29%20CD%2035805%20-%202%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2024/Deer%20Ridge%20Memory%20Care%20Community%202578%20%28CF%29%20CD%2037207%20-%2005%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2025/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2055940%206%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2025/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2062145%207%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2026/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2082202%209%2024%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-15, 2024-06-05, 2025-07-02, 2025-07-15 and 2026-10-05. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2024/Deer%20Ridge%20Memory%20Care%20Community%202578%20%28CF%29%20CD%2035805%20-%202%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2024/Deer%20Ridge%20Memory%20Care%20Community%202578%20%28CF%29%20CD%2037207%20-%2005%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2025/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2055940%206%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2025/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2062145%207%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2578/enforcement%20letters/2026/Deer%20Ridge%20Memory%20Care%20Community%202578%20CF%20CD%2082202%209%2024%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2120 CHARLTON PLACE

- facility_id: `da78a597-6226-4c99-8d49-37babde02e54`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-02-01.
- after sentence: Washington DSHS imposed civil fines on 2026-12-24.
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-02-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2120/investigations/2025/R%20CHARLTON%20PLACE%2051286%2055024-ew.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2026-12-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2120/enforcement%20letters/2026/CHARLTON%20PLACE%202120%20CF%20CD%2088142%2012%2016%2026.pdf). As of 2026-12-06.

### 2497 Brookdale Olympia West

- facility_id: `da9659b2-a3a1-4269-83d4-d46bff1e7d9f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2024-03-04 and lifted it on 2024-04-16, and imposed 18 civil fines on 2024-02-09, 2024-03-19, 2024-04-04, 2024-05-21, 2024-05-21, 2024-07-24, 2024-09-05, 2025-08-21.
- after sentence: Washington DSHS issued a Stop Placement order on 2024-03-04 and lifted on 2024-04-16. Washington DSHS imposed civil fines on 2024-02-09, 2024-03-19, 2024-04-04, 2024-05-21, 2024-05-21, 2024-07-24, 2024-09-05 and 2025-08-21.
- before: Washington DSHS issued a Stop Placement order on 2024-03-04 and lifted it on 2024-04-16, and imposed 18 civil fines on 2024-02-09, 2024-03-19, 2024-04-04, 2024-05-21, 2024-05-21, 2024-07-24, 2024-09-05, 2025-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28Cont%20SP%29%20CD%2036948%20-%202%2021%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28Lift%20SP%29%20CD%2039738%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2035302%20-%201%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2036297%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2037855%20-%2003%2026%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2040727%20-%2005%2009%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2040963%20-%2005%2009%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20CF%20CD%2043731%20-%2007%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20CF%20CD%2046198%20-%2008%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2025/Brookdale%20Olympia%20West%202497%20CF%20CD%2063850%208%208%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2024-03-04 and lifted on 2024-04-16. Washington DSHS imposed civil fines on 2024-02-09, 2024-03-19, 2024-04-04, 2024-05-21, 2024-05-21, 2024-07-24, 2024-09-05 and 2025-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28Cont%20SP%29%20CD%2036948%20-%202%2021%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28Lift%20SP%29%20CD%2039738%20-%2004%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2035302%20-%201%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2036297%20-%2003%2006%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2037855%20-%2003%2026%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2040727%20-%2005%2009%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20%28CF%29%20CD%2040963%20-%2005%2009%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20CF%20CD%2043731%20-%2007%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2024/Brookdale%20Olympia%20West%202497%20CF%20CD%2046198%20-%2008%2023%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2497/enforcement%20letters/2025/Brookdale%20Olympia%20West%202497%20CF%20CD%2063850%208%208%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2481 Cordata Court, Assisted Living & Memory Care

- facility_id: `dac4b91f-760b-4014-9909-7542600e89e1`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2024-02-27 and lifted it on 2024-04-16, and imposed 4 civil fines on 2024-01-24, 2024-02-27.
- after sentence: Washington DSHS issued a Stop Placement order on 2024-02-27 and lifted on 2024-04-16. Washington DSHS imposed civil fines on 2024-01-24 and 2024-02-27.
- before: Washington DSHS issued a Stop Placement order on 2024-02-27 and lifted it on 2024-04-16, and imposed 4 civil fines on 2024-01-24, 2024-02-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28CF%20and%20SP%29%20CD%2036480%20-%202%2016%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28Lift%20SP%29%20CD%2039519%20-%2004%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28CF%29%20CD%2035003%20-%201%2010%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2024-02-27 and lifted on 2024-04-16. Washington DSHS imposed civil fines on 2024-01-24 and 2024-02-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28CF%20and%20SP%29%20CD%2036480%20-%202%2016%202024.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28Lift%20SP%29%20CD%2039519%20-%2004%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2481/enforcement%20letters/2024/Cordata%20Court%2C%20Assisted%20Living%20%26%20Memory%20Care%202481%20%28CF%29%20CD%2035003%20-%201%2010%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2322 Brookdale College Place

- facility_id: `dada42df-d0d2-4825-900f-e148fa0c1b15`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2026-08-21, 2026-11-04.
- after sentence: Washington DSHS imposed civil fines on 2026-08-21 and 2026-11-04.
- before: Washington DSHS imposed 5 civil fines on 2026-08-21, 2026-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2322/enforcement%20letters/2026/Brookdale%20College%20Place%202322%20CF%20CD%2081198%208%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2322/enforcement%20letters/2026/Brookdale%20College%20Place%202322%20CF%20CD%2085144%2010%2027%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-08-21 and 2026-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2322/enforcement%20letters/2026/Brookdale%20College%20Place%202322%20CF%20CD%2081198%208%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2322/enforcement%20letters/2026/Brookdale%20College%20Place%202322%20CF%20CD%2085144%2010%2027%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2484 Gencare Lifestyle Federal Way at Steel Lake

- facility_id: `dade979e-290b-46ad-bc96-98212c2336af`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2026-06-24, 2026-06-25.
- after sentence: Washington DSHS imposed civil fines on 2026-06-24 and 2026-06-25.
- before: Washington DSHS imposed 6 civil fines on 2026-06-24, 2026-06-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2484/enforcement%20letters/2026/Gencare%20Lifestyle%20Federal%20Way%20at%20Steel%20Lake%202484%20CF%20CD%2078398%206%2015%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2484/enforcement%20letters/2026/Gencare%20Lifestyle%20Federal%20Way%20at%20Steel%20Lake%202484%20Amended%20CF%20CD%2078398%206%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-06-24 and 2026-06-25. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2484/enforcement%20letters/2026/Gencare%20Lifestyle%20Federal%20Way%20at%20Steel%20Lake%202484%20CF%20CD%2078398%206%2015%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2484/enforcement%20letters/2026/Gencare%20Lifestyle%20Federal%20Way%20at%20Steel%20Lake%202484%20Amended%20CF%20CD%2078398%206%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2261 Brookdale Fishers Landing

- facility_id: `db03f882-01aa-4ad8-9cd9-676dc5dd2a5f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-01-09, 2025-03-19, 2025-12-03, 2026-04-23, 2026-07-30.
- after sentence: Washington DSHS imposed civil fines on 2025-01-09, 2025-03-19, 2025-12-03, 2026-04-23 and 2026-07-30.
- before: Washington DSHS imposed 5 civil fines on 2025-01-09, 2025-03-19, 2025-12-03, 2026-04-23, 2026-07-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2051844%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2053921%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2066932%2011%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2026/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2072698%204%2016%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2026/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2080412%207%2024%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-01-09, 2025-03-19, 2025-12-03, 2026-04-23 and 2026-07-30. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2051844%20-%2012%2030%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2053921%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2025/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2066932%2011%2020%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2026/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2072698%204%2016%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2261/enforcement%20letters/2026/Brookdale%20Fishers%20Landing%202261%20CF%20CD%2080412%207%2024%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2626 The Watermark at Bellevue

- facility_id: `dc25bc48-57d5-48b5-9377-1e1789285928`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2024-10-24.
- after sentence: Washington DSHS imposed civil fines on 2024-10-24.
- before: Washington DSHS imposed 2 civil fines on 2024-10-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2626/enforcement%20letters/2024/The%20Watermark%20at%20Bellevue%202626%20CF%20CD%2048528%20-%2010%2011%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-10-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2626/enforcement%20letters/2024/The%20Watermark%20at%20Bellevue%202626%20CF%20CD%2048528%20-%2010%2011%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2640 Cogir at the Quarry

- facility_id: `dce114e3-1ca0-41e0-8898-efb1089f40a5`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-10-14.
- after sentence: Washington DSHS imposed civil fines on 2026-10-14.
- before: Washington DSHS imposed a civil fine on 2026-10-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2640/enforcement%20letters/2026/Cogir%20at%20the%20Quarry%202640%20CF%20CD%2084109%2010%201%2026.pdf). As of 2026-12-27.
- after: Washington DSHS imposed civil fines on 2026-10-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2640/enforcement%20letters/2026/Cogir%20at%20the%20Quarry%202640%20CF%20CD%2084109%2010%201%2026.pdf). As of 2026-12-27.

### 752273 ARGONNE ADULT FAMILY HOME

- facility_id: `de764bc1-ccc2-4c1f-bdd5-d03338074d8e`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-13.
- after sentence: Washington DSHS imposed civil fines on 2025-11-13.
- before: Washington DSHS imposed a civil fine on 2025-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752273/enforcement%20letters/2025/Arceo%20ARGONNE%20ADULT%20FAMILY%20HOME%20752273%20CF%20CD%2068107%2011%206%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-11-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/752273/enforcement%20letters/2025/Arceo%20ARGONNE%20ADULT%20FAMILY%20HOME%20752273%20CF%20CD%2068107%2011%206%2025.pdf). As of 2026-11-22.

### 756153 Anchor of Love Adult Family Home LLC

- facility_id: `df44a6d1-679e-43c7-a100-a29c325a10f9`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2023-12-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756153/inspections/2023/R%20Anchor%20of%20Love%20Adult%20Family%20Home%20LLC%20Inspection%2010-30-2023-ew.pdf). As of 2026-11-22.
- after: (no banner)

### 1579 HAMPTON SPECIAL CARE - TUMWATER

- facility_id: `dfbfa309-83b7-4339-9367-15daebcdb5b7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-09-25, 2025-02-05, 2025-04-22, 2025-12-23.
- after sentence: Washington DSHS imposed civil fines on 2024-09-25, 2025-02-05, 2025-04-22 and 2025-12-23.
- before: Washington DSHS imposed 4 civil fines on 2024-09-25, 2025-02-05, 2025-04-22, 2025-12-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2024/Hampton%20Special%20Care%20-%20Tumwater%201579%20CF%20CD%2046165%20-%2009%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2053078%20-%201%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2057742%204%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2068883%2012%2011%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-09-25, 2025-02-05, 2025-04-22 and 2025-12-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2024/Hampton%20Special%20Care%20-%20Tumwater%201579%20CF%20CD%2046165%20-%2009%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2053078%20-%201%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2057742%204%2010%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1579/enforcement%20letters/2025/HAMPTON%20SPECIAL%20CARE%20-%20TUMWATER%201579%20CF%20CD%2068883%2012%2011%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2324 Amber Waves ALF LLC

- facility_id: `e0d66bb9-f906-46e8-b9d4-b1a7a3778582`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-06-27, 2024-09-12.
- after sentence: Washington DSHS imposed civil fines on 2024-06-27 and 2024-09-12.
- before: Washington DSHS imposed 5 civil fines on 2024-06-27, 2024-09-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2324/enforcement%20letters/2024/Amber%20Waves%20ALF%20LLC%202324%20%28CF%29%20CD%2042032%20-%2006%2018%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2324/enforcement%20letters/2024/Amber%20Waves%20ALF%20LLC%202324%20CF%20CD%2045704%20-%2008%2029%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-06-27 and 2024-09-12. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2324/enforcement%20letters/2024/Amber%20Waves%20ALF%20LLC%202324%20%28CF%29%20CD%2042032%20-%2006%2018%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2324/enforcement%20letters/2024/Amber%20Waves%20ALF%20LLC%202324%20CF%20CD%2045704%20-%2008%2029%202024.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2702 Van Mall Retirement

- facility_id: `e1cf100d-8639-4832-b174-06201567be91`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2025-06-11, 2026-04-23.
- after sentence: Washington DSHS imposed civil fines on 2025-06-11 and 2026-04-23.
- before: Washington DSHS imposed 5 civil fines on 2025-06-11, 2026-04-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2702/enforcement%20letters/2025/Van%20Mall%20Retirement%202702%20CF%20CD%2060271%206%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2702/enforcement%20letters/2026/Van%20Mall%20Retirement%202702%20CF%20CD%2068398%204%2016%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-06-11 and 2026-04-23. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2702/enforcement%20letters/2025/Van%20Mall%20Retirement%202702%20CF%20CD%2060271%206%203%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2702/enforcement%20letters/2026/Van%20Mall%20Retirement%202702%20CF%20CD%2068398%204%2016%2026.pdf). As of 2026-12-13. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1169 EVERGREEN INN, THE

- facility_id: `e2ce2704-edd4-45c4-9f66-00ca08350aa1`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-09-26.
- after sentence: Washington DSHS imposed civil fines on 2025-09-26.
- before: Washington DSHS imposed a civil fine on 2025-09-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1169/enforcement%20letters/2025/EVERGREEN%20INN%20THE%201169%20CF%20CD%2065407%209%2018%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-09-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1169/enforcement%20letters/2025/EVERGREEN%20INN%20THE%201169%20CF%20CD%2065407%209%2018%2025.pdf). As of 2026-12-06.

### 2140 ELDORADO WEST RETIREMENT COMMUNITY

- facility_id: `e3347d25-8132-47be-a52b-8cab3d79242a`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-02-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2026-02-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2140/inspections/2026/R%20ELDORADO%20WEST%20RETIREMENT%20COMMUNITY%2071548%2073473-ew.pdf). As of 2026-11-22.
- after: (no banner)

### 2363 Riverside Place

- facility_id: `e57cdbc5-79e7-4394-a005-455f97b11c34`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-02-05, 2025-04-11, 2025-08-13.
- after sentence: Washington DSHS imposed civil fines on 2024-02-05, 2025-04-11 and 2025-08-13.
- before: Washington DSHS imposed 5 civil fines on 2024-02-05, 2025-04-11, 2025-08-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2053068%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2056579%20%204%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2063288%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-05, 2025-04-11 and 2025-08-13. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2053068%20-%201%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2056579%20%204%201%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2363/enforcement%20letters/2025/Riverside%20Place%202363%20CF%20CD%2063288%208%201%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2600 Memory Care At The Lodges

- facility_id: `e6a33644-38e9-4c06-ae41-759a6ce25a47`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 37 civil fines on 2024-08-16, 2024-10-07, 2024-11-26, 2024-11-27, 2025-02-07, 2025-02-12, 2025-03-19, 2025-04-08, 2025-04-08, 2025-04-30, 2025-05-21, 2025-05-22, 2025-05-30, 2025-08-05, 2026-02-05, 2026-04-16, 2026-06-09, 2026-09-22, 2026-12-03.
- after sentence: Washington DSHS imposed civil fines on 2024-08-16, 2024-10-07, 2024-11-26, 2024-11-27, 2025-02-07, 2025-02-12, 2025-03-19, 2025-04-08, 2025-04-08, 2025-04-30, 2025-05-21, 2025-05-22, 2025-05-30, 2025-08-05, 2026-02-05, 2026-04-16, 2026-06-09, 2026-09-22 and 2026-12-03.
- before: Washington DSHS imposed 37 civil fines on 2024-08-16, 2024-10-07, 2024-11-26, 2024-11-27, 2025-02-07, 2025-02-12, 2025-03-19, 2025-04-08, 2025-04-08, 2025-04-30, 2025-05-21, 2025-05-22, 2025-05-30, 2025-08-05, 2026-02-05, 2026-04-16, 2026-06-09, 2026-09-22, 2026-12-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2044383%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2046818%20-%2009%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2050454%20-%2011%2020%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2048795%20-%2011%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2053154%20-%201%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2051869%20-%201%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2055370%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056738%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056857%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056858%204%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2058169%205%2014%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2058171%205%2014%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2059785%205%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2062995%207%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2065676%202%202%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2072250%204%207%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2077927%205%2028%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2082839%209%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2085693%2011%2018%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-16, 2024-10-07, 2024-11-26, 2024-11-27, 2025-02-07, 2025-02-12, 2025-03-19, 2025-04-08, 2025-04-08, 2025-04-30, 2025-05-21, 2025-05-22, 2025-05-30, 2025-08-05, 2026-02-05, 2026-04-16, 2026-06-09, 2026-09-22 and 2026-12-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2044383%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2046818%20-%2009%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2050454%20-%2011%2020%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2024/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2048795%20-%2011%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2053154%20-%201%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2051869%20-%201%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2055370%20-%203%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056738%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056857%203%2028%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2056858%204%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2058169%205%2014%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2058171%205%2014%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2059785%205%2022%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2025/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2062995%207%2023%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2065676%202%202%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2072250%204%207%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2077927%205%2028%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2082839%209%2010%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2600/enforcement%20letters/2026/Memory%20Care%20At%20The%20Lodges%202600%20CF%20CD%2085693%2011%2018%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2616 Amber Hills Assisted Living

- facility_id: `e79ce594-652d-4ead-993c-2a002b415190`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 5 civil fines on 2024-04-17, 2024-10-01, 2024-11-06, 2025-06-26, 2026-05-15.
- after sentence: Washington DSHS imposed civil fines on 2024-04-17, 2024-10-01, 2024-11-06, 2025-06-26 and 2026-05-15.
- before: Washington DSHS imposed 5 civil fines on 2024-04-17, 2024-10-01, 2024-11-06, 2025-06-26, 2026-05-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20%28CF%29%20CD%2038974%20-%2004%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2046400%20-%2009%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2047808%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2025/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2061003%206%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2026/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2074571%205%2011%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-17, 2024-10-01, 2024-11-06, 2025-06-26 and 2026-05-15. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20%28CF%29%20CD%2038974%20-%2004%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2046400%20-%2009%2018%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2024/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2047808%20-%2010%2024%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2025/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2061003%206%2012%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2616/enforcement%20letters/2026/Amber%20Hills%20Assisted%20Living%202616%20CF%20CD%2074571%205%2011%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2316 Creekside Continuing Care Community

- facility_id: `e8a7f316-71d5-43fb-9e19-b7e73f9927ba`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-10-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2024-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2316/investigations/2024/R%20Creekside%20Continuing%20Care%20Community%20Complaint%2008-21-2024-ew.pdf). As of 2026-11-29.
- after: (no banner)

### 2121 PATRIOTS GLEN

- facility_id: `e8bb20ad-c6c9-4d72-8079-a1a4f11ee023`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-08-26.
- after sentence: Washington DSHS imposed civil fines on 2025-08-26.
- before: Washington DSHS imposed 2 civil fines on 2025-08-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2121/enforcement%20letters/2025/PATRIOTS%20GLEN%202121%20CF%20CD%2063451%208%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2121/enforcement%20letters/2025/PATRIOTS%20GLEN%202121%20CF%20CD%2063451%208%2014%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2332 Park View Villas

- facility_id: `e9dfa938-aa59-4b7a-b86b-2b192c221ac7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-07-02.
- after sentence: Washington DSHS imposed civil fines on 2025-07-02.
- before: Washington DSHS imposed 2 civil fines on 2025-07-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2332/enforcement%20letters/2025/Park%20View%20Villas%202332%20CF%20CD%2061139%206%2018%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-07-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2332/enforcement%20letters/2025/Park%20View%20Villas%202332%20CF%20CD%2061139%206%2018%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2645 Cogir of Glenwood Place

- facility_id: `ea3cfd13-2a2e-4a50-86ff-93439f7e7115`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-11-25, 2026-01-30, 2026-03-25, 2026-09-17.
- after sentence: Washington DSHS imposed civil fines on 2025-11-25, 2026-01-30, 2026-03-25 and 2026-09-17.
- before: Washington DSHS imposed 4 civil fines on 2025-11-25, 2026-01-30, 2026-03-25, 2026-09-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2025/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2068803%2011%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2071025%201%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2074028%203%2018%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2079627%209%203%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-25, 2026-01-30, 2026-03-25 and 2026-09-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2025/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2068803%2011%2018%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2071025%201%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2074028%203%2018%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2645/enforcement%20letters/2026/Cogir%20of%20Glenwood%20Place%202645%20CF%20CD%2079627%209%203%2026.pdf). As of 2026-11-29. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2517 Silverado Bellingham

- facility_id: `ea61bd6f-602b-4fd5-a1e6-a2571f6bbd8d`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-07-17.
- after sentence: Washington DSHS imposed civil fines on 2026-07-17.
- before: Washington DSHS imposed a civil fine on 2026-07-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2517/enforcement%20letters/2026/Silverado%20Bellingham%202517%20CF%20CD%2079431%207%208%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-07-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2517/enforcement%20letters/2026/Silverado%20Bellingham%202517%20CF%20CD%2079431%207%208%2026.pdf). As of 2026-11-22.

### 1970 GOLDEN SANDS AT KLIPSAN BEACH

- facility_id: `ea65d0fa-0da4-41b1-ae07-52ae0c472cab`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-04-10, 2025-04-14.
- after sentence: Washington DSHS imposed civil fines on 2025-04-10 and 2025-04-14.
- before: Washington DSHS imposed 4 civil fines on 2025-04-10, 2025-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1970/enforcement%20letters/2025/GOLDEN%20SANDS%20AT%20KLIPSAN%20BEACH%201970%20CF%20CD%2056827%203%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1970/enforcement%20letters/2025/GOLDEN%20SANDS%20AT%20KLIPSAN%20BEACH%201970%20Amended%20CF%20CD%2056827%203%2031%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-10 and 2025-04-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1970/enforcement%20letters/2025/GOLDEN%20SANDS%20AT%20KLIPSAN%20BEACH%201970%20CF%20CD%2056827%203%2031%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1970/enforcement%20letters/2025/GOLDEN%20SANDS%20AT%20KLIPSAN%20BEACH%201970%20Amended%20CF%20CD%2056827%203%2031%2025.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2697 Madison Villa

- facility_id: `ea973c8c-82cb-470d-b084-e597b871fe1b`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-06-17.
- after sentence: Washington DSHS imposed civil fines on 2026-06-17.
- before: Washington DSHS imposed a civil fine on 2026-06-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2697/enforcement%20letters/2026/Madison%20Villa%202697%20CF%20CD%2078409%206%208%2026.pdf). As of 2026-12-13.
- after: Washington DSHS imposed civil fines on 2026-06-17. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2697/enforcement%20letters/2026/Madison%20Villa%202697%20CF%20CD%2078409%206%208%2026.pdf). As of 2026-12-13.

### 1574 DELAWARE PLAZA RETIREMENT INN

- facility_id: `ec23e6d6-3071-42d0-b461-11331c910c0f`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-07-23, 2026-11-04.
- after sentence: Washington DSHS imposed civil fines on 2026-07-23 and 2026-11-04.
- before: Washington DSHS imposed 2 civil fines on 2026-07-23, 2026-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1574/enforcement%20letters/2026/DELAWARE%20PLAZA%20RETIREMENT%20INN%201574%20CF%20CD%2078470%207%2014%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1574/enforcement%20letters/2026/DELAWARE%20PLAZA%20RETIREMENT%20INN%201574%20CF%20CD%2083568%2010%2027%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-07-23 and 2026-11-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1574/enforcement%20letters/2026/DELAWARE%20PLAZA%20RETIREMENT%20INN%201574%20CF%20CD%2078470%207%2014%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1574/enforcement%20letters/2026/DELAWARE%20PLAZA%20RETIREMENT%20INN%201574%20CF%20CD%2083568%2010%2027%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 1604 THE GARDENS AT TOWN SQUARE

- facility_id: `ec4eaa23-844c-4607-92c7-a95c8095e5ff`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-03-11.
- after sentence: Washington DSHS imposed civil fines on 2025-03-11.
- before: Washington DSHS imposed a civil fine on 2025-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1604/enforcement%20letters/2025/THE%20GARDENS%20AT%20TOWN%20SQUARE%201604%20CF%20CD%2055420%20-%202%2026%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-03-11. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1604/enforcement%20letters/2025/THE%20GARDENS%20AT%20TOWN%20SQUARE%201604%20CF%20CD%2055420%20-%202%2026%2025.pdf). As of 2026-11-22.

### 2685 Wellspring Centralia LLC

- facility_id: `ec94bc8d-33df-48c5-b4b8-f94a10ddda54`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 7 civil fines on 2025-10-10, 2026-05-20, 2026-08-26, 2026-10-01.
- after sentence: Washington DSHS imposed civil fines on 2025-10-10, 2026-05-20, 2026-08-26, 2026-10-01 and 2026-11-24.
- before: Washington DSHS imposed 7 civil fines on 2025-10-10, 2026-05-20, 2026-08-26, 2026-10-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2025/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2065812%2010%2001%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2077263%205%2012%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2082401%208%2018%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2084242%209%2024%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-10-10, 2026-05-20, 2026-08-26, 2026-10-01 and 2026-11-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2025/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2065812%2010%2001%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2077263%205%2012%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2082401%208%2018%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2084242%209%2024%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2685/enforcement%20letters/2026/Wellspring%20Centralia%20LLC%202685%20CF%20CD%2086574%2011%2013%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2449 TRI-CITIES SENIOR LIVING

- facility_id: `ed456d7f-cbbb-4f4c-bd3f-5404e1ce9a5c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-06-04.
- after sentence: Washington DSHS imposed civil fines on 2024-06-04.
- before: Washington DSHS imposed a civil fine on 2024-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2449/enforcement%20letters/2024/Columbia%20Crossing%20of%20Grandridge%202449%20%28CF%29%20CD%2039809%20-%2005%2023%202024.pdf). As of 2026-12-20.
- after: Washington DSHS imposed civil fines on 2024-06-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2449/enforcement%20letters/2024/Columbia%20Crossing%20of%20Grandridge%202449%20%28CF%29%20CD%2039809%20-%2005%2023%202024.pdf). As of 2026-12-20.

### 753477 Amazing Palace AFH LLC

- facility_id: `edfa0073-f803-45da-a18e-a847fa9840ad`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS placed conditions on the license on 2025-07-18 and lifted them on 2025-09-19, and imposed 3 civil fines on 2025-05-05, 2025-07-18.
- after sentence: Washington DSHS placed conditions on the license on 2025-07-18 and lifted effective 2025-09-15 (letter dated 2025-09-19). Washington DSHS imposed civil fines on 2025-05-05 and 2025-07-18.
- before: Washington DSHS placed conditions on the license on 2025-07-18 and lifted them on 2025-09-19, and imposed 3 civil fines on 2025-05-05, 2025-07-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20%20753477%20CF%20and%20Cond%20CD%2061451%207%2014%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20753477%20Lift%20Cond%20CD%2065653%209%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20753477%20CF%20CD%2057785%204%2030%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS placed conditions on the license on 2025-07-18 and lifted effective 2025-09-15 (letter dated 2025-09-19). Washington DSHS imposed civil fines on 2025-05-05 and 2025-07-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20%20753477%20CF%20and%20Cond%20CD%2061451%207%2014%2025.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20753477%20Lift%20Cond%20CD%2065653%209%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/753477/enforcement%20letters/2025/Mwangi%20Amazing%20Palace%20AFH%20LLC%20753477%20CF%20CD%2057785%204%2030%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2525 Brookdale Fairhaven

- facility_id: `ee32d275-0299-4b2f-b3ae-dcf01c34182a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-10-04.
- after sentence: Washington DSHS imposed civil fines on 2024-10-04.
- before: Washington DSHS imposed a civil fine on 2024-10-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2525/enforcement%20letters/2024/Brookdale%20Fairhaven%202525%20CF%20CD%2047592%20-%2009%2024%202024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-10-04. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2525/enforcement%20letters/2024/Brookdale%20Fairhaven%202525%20CF%20CD%2047592%20-%2009%2024%202024.pdf). As of 2026-12-06.

### 751440 ANDERSON LOVING CARE AFH LLC

- facility_id: `f013b937-405e-44e0-98a5-294a7860fd82`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-04-30, 2025-05-07.
- after sentence: Washington DSHS imposed civil fines on 2024-04-30 and 2025-05-07.
- before: Washington DSHS imposed 4 civil fines on 2024-04-30, 2025-05-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751440/enforcement%20letters/2024/Anderson%20-%20Anderson%20Loving%20Care%20AFH%20LLC%20751440%20%28CF%29%20CD%2038717%20-%2004%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751440/enforcement%20letters/2025/ANDERSON%20ANDERSON%20LOVING%20CARE%20AFH%20LLC%20751440%20CF%20CD%2057079%204%2030%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-04-30 and 2025-05-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751440/enforcement%20letters/2024/Anderson%20-%20Anderson%20Loving%20Care%20AFH%20LLC%20751440%20%28CF%29%20CD%2038717%20-%2004%2029%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751440/enforcement%20letters/2025/ANDERSON%20ANDERSON%20LOVING%20CARE%20AFH%20LLC%20751440%20CF%20CD%2057079%204%2030%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 756133 Belinda's Adult Family Home

- facility_id: `f16b2948-067b-491a-81b2-6e9389a67b24`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-12-24.
- after sentence: Washington DSHS imposed civil fines on 2024-12-24.
- before: Washington DSHS imposed a civil fine on 2024-12-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756133/enforcement%20letters/2024/RODRIGUEZ%20-%20Belindas%20Adult%20Family%20Home%20756133%20CF%20CD%2051676%20-%2012%2008%202024.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2024-12-24. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756133/enforcement%20letters/2024/RODRIGUEZ%20-%20Belindas%20Adult%20Family%20Home%20756133%20CF%20CD%2051676%20-%2012%2008%202024.pdf). As of 2026-11-22.

### 61 FRANKE TOBEY JONES

- facility_id: `f16f312b-111a-4a83-80b2-19c2d3ca01ae`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-11-07.
- after sentence: Washington DSHS imposed civil fines on 2025-11-07.
- before: Washington DSHS imposed a civil fine on 2025-11-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/61/enforcement%20letters/2025/FRANKE%20TOBEY%20JONES%2061%20CF%20CD%2067807%2010%2028%2025.pdf). As of 2026-11-29.
- after: Washington DSHS imposed civil fines on 2025-11-07. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/61/enforcement%20letters/2025/FRANKE%20TOBEY%20JONES%2061%20CF%20CD%2067807%2010%2028%2025.pdf). As of 2026-11-29.

### 2696 Greenlake Emerald City

- facility_id: `f192fbda-0301-4692-93d6-ebfabc4c8688`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 13 civil fines on 2024-12-05, 2025-04-22, 2025-06-20, 2025-08-19, 2025-11-14.
- after sentence: Washington DSHS imposed civil fines on 2024-12-05, 2025-04-22, 2025-06-20, 2025-08-19 and 2025-11-14.
- before: Washington DSHS imposed 13 civil fines on 2024-12-05, 2025-04-22, 2025-06-20, 2025-08-19, 2025-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2024/Greenlake%20Emerald%20City%202696%20CF%20CD%2050369%20-%2011%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%204%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2059473%206%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2063313%208%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2065114%2010%2031%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-12-05, 2025-04-22, 2025-06-20, 2025-08-19 and 2025-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2024/Greenlake%20Emerald%20City%202696%20CF%20CD%2050369%20-%2011%2026%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%204%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2059473%206%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2063313%208%207%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2696/enforcement%20letters/2025/Greenlake%20Emerald%20City%202696%20CF%20CD%2065114%2010%2031%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 758590 AMATHY ADULT FAMILY HOME LLC

- facility_id: `f1b0c59e-4c8a-466f-b8c1-fe7f38f4a37c`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-09-02.
- after sentence: Washington DSHS imposed civil fines on 2026-09-02.
- before: Washington DSHS imposed a civil fine on 2026-09-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758590/enforcement%20letters/2026/Wainaina%20AMATHY%20ADULT%20FAMILY%20HOME%20LLC%20758590%20CF%20CD%2077579%208%2024%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-09-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758590/enforcement%20letters/2026/Wainaina%20AMATHY%20ADULT%20FAMILY%20HOME%20LLC%20758590%20CF%20CD%2077579%208%2024%2026.pdf). As of 2026-11-22.

### 2751 Cherrywood Care

- facility_id: `f2b162f7-bdcb-4819-90fe-18c9abd84c7c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2026-03-13, 2026-07-30, 2026-09-17, 2026-12-02.
- after sentence: Washington DSHS imposed civil fines on 2026-03-13, 2026-07-30, 2026-09-17 and 2026-12-02.
- before: Washington DSHS imposed 4 civil fines on 2026-03-13, 2026-07-30, 2026-09-17, 2026-12-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2073374%203%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2080463%207%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2083304%209%203%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2086493%2011%2019%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-03-13, 2026-07-30, 2026-09-17 and 2026-12-02. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2073374%203%206%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2080463%207%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2083304%209%203%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2751/enforcement%20letters/2026/Cherrywood%20Care%202751%20CF%20CD%2086493%2011%2019%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2526 Brookdale Federal Way

- facility_id: `f4078db2-a59b-44eb-95dc-8d7ac9875d28`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-02-28.
- after sentence: Washington DSHS imposed civil fines on 2024-02-28.
- before: Washington DSHS imposed 4 civil fines on 2024-02-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2526/enforcement%20letters/2024/Brookdale%20Federal%20Way%202526%20%28CF%29%20CD%2035932%20-%202%2015%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-02-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2526/enforcement%20letters/2024/Brookdale%20Federal%20Way%202526%20%28CF%29%20CD%2035932%20-%202%2015%202024.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2460 Avamere at Englewood Heights

- facility_id: `f465f226-f991-4814-a1b4-8d8caef709f6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2026-05-14, 2026-10-27.
- after sentence: Washington DSHS imposed civil fines on 2026-05-14 and 2026-10-27.
- before: Washington DSHS imposed 2 civil fines on 2026-05-14, 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2460/enforcement%20letters/2026/Avamere%20at%20Englewood%20Heights%202460%20CF%20CD%2074772%205%207%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2460/enforcement%20letters/2026/Avamere%20at%20Englewood%20Heights%202460%20CF%20CD%2083062%2010%2014%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2026-05-14 and 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2460/enforcement%20letters/2026/Avamere%20at%20Englewood%20Heights%202460%20CF%20CD%2074772%205%207%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2460/enforcement%20letters/2026/Avamere%20at%20Englewood%20Heights%202460%20CF%20CD%2083062%2010%2014%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2152 Westhaven Villa

- facility_id: `f5b0501b-9626-4276-b71a-0ed2ca555c5c`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS issued a Stop Placement order on 2026-05-01 and lifted it on 2026-06-08, and imposed 3 civil fines on 2026-01-28, 2026-03-16, 2026-05-01.
- after sentence: Washington DSHS issued a Stop Placement order on 2026-05-01 and lifted effective 2026-06-04 (letter dated 2026-06-08). Washington DSHS imposed civil fines on 2026-01-28, 2026-03-16 and 2026-05-01.
- before: Washington DSHS issued a Stop Placement order on 2026-05-01 and lifted it on 2026-06-08, and imposed 3 civil fines on 2026-01-28, 2026-03-16, 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20SP%20and%20CF%20CD%2076394%205%201%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20Lift%20SP%20CD%2076394%206%204%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20CF%20CD%2071753%201%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20CF%20CD%2073815%203%206%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS issued a Stop Placement order on 2026-05-01 and lifted effective 2026-06-04 (letter dated 2026-06-08). Washington DSHS imposed civil fines on 2026-01-28, 2026-03-16 and 2026-05-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20SP%20and%20CF%20CD%2076394%205%201%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20Lift%20SP%20CD%2076394%206%204%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20CF%20CD%2071753%201%2022%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2152/enforcement%20letters/2026/Westhaven%20Villa%202152%20CF%20CD%2073815%203%206%2026.pdf). As of 2026-12-06. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2241 AEGIS OF MADISON

- facility_id: `f5d7452d-12b3-40be-8603-62510a839527`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-08-18, 2026-05-28.
- after sentence: Washington DSHS imposed civil fines on 2025-08-18 and 2026-05-28.
- before: Washington DSHS imposed 2 civil fines on 2025-08-18, 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2241/enforcement%20letters/2025/AEGIS%20OF%20MADISON%202241%20CF%20CD%2062980%208%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2241/enforcement%20letters/2026/AEGIS%20OF%20MADISON%202241%20CF%20CD%2076131%205%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-08-18 and 2026-05-28. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2241/enforcement%20letters/2025/AEGIS%20OF%20MADISON%202241%20CF%20CD%2062980%208%205%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2241/enforcement%20letters/2026/AEGIS%20OF%20MADISON%202241%20CF%20CD%2076131%205%2015%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2019 ALJOYA MERCER ISLAND

- facility_id: `f5f24c4e-e007-466b-9f40-e100b1013d5a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-10-14.
- after sentence: Washington DSHS imposed civil fines on 2025-10-14.
- before: Washington DSHS imposed a civil fine on 2025-10-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2019/enforcement%20letters/2025/ALJOYA%20MERCER%20ISLAND%202019%20CF%20CD%2066379%2010%202%2025.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2025-10-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2019/enforcement%20letters/2025/ALJOYA%20MERCER%20ISLAND%202019%20CF%20CD%2066379%2010%202%2025.pdf). As of 2026-12-06.

### 2461 Avamere at South Hill

- facility_id: `f6f37024-a884-45ac-8ade-b0f4737e8c57`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2024-07-16.
- after sentence: Washington DSHS imposed civil fines on 2024-07-16.
- before: Washington DSHS imposed a civil fine on 2024-07-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2461/enforcement%20letters/2024/Avamere%20at%20South%20Hill%202461%20CF%20CD%2043649%20-%2007%2003%202024.pdf). As of 2026-12-06.
- after: Washington DSHS imposed civil fines on 2024-07-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2461/enforcement%20letters/2024/Avamere%20at%20South%20Hill%202461%20CF%20CD%2043649%20-%2007%2003%202024.pdf). As of 2026-12-06.

### 756467 Arcade Adult Family Home LLC

- facility_id: `f7ef7716-dfb4-40ca-809c-e19908bd540a`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2025-05-14.
- after sentence: Washington DSHS imposed civil fines on 2025-05-14.
- before: Washington DSHS imposed a civil fine on 2025-05-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756467/enforcement%20letters/2025/Gathenya%20Arcade%20Adult%20Family%20Home%20LLC%20756467%20CF%20CD%2058187%205%209%2025.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2025-05-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756467/enforcement%20letters/2025/Gathenya%20Arcade%20Adult%20Family%20Home%20LLC%20756467%20CF%20CD%2058187%205%209%2025.pdf). As of 2026-11-22.

### 2492 Aegis Lodge of Kirkland

- facility_id: `f8453628-22b7-43a2-b0cf-ce2eded9d6b6`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 2 civil fines on 2025-06-26.
- after sentence: Washington DSHS imposed civil fines on 2025-06-26.
- before: Washington DSHS imposed 2 civil fines on 2025-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2492/enforcement%20letters/2025/Aegis%20Lodge%20of%20Kirkland%202492%20CF%20CD%2061019%206%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-06-26. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2492/enforcement%20letters/2025/Aegis%20Lodge%20of%20Kirkland%202492%20CF%20CD%2061019%206%2012%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 757161 AVALON SPRING ADULT FAMILY HOME LLC

- facility_id: `fabb3f63-eeaf-47f9-94f8-babdf8c0c934`
- tier stored 3, main 3, branch 3
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed a civil fine on 2026-09-22.
- after sentence: Washington DSHS imposed civil fines on 2026-09-22.
- before: Washington DSHS imposed a civil fine on 2026-09-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757161/enforcement%20letters/2026/Emeri%20AVALON%20SPRING%20ADULT%20FAMILY%20HOME%20LLC%20757161%20CF%20CD%2081045%209%208%2026.pdf). As of 2026-11-22.
- after: Washington DSHS imposed civil fines on 2026-09-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/757161/enforcement%20letters/2026/Emeri%20AVALON%20SPRING%20ADULT%20FAMILY%20HOME%20LLC%20757161%20CF%20CD%2081045%209%208%2026.pdf). As of 2026-11-22.

### 2628 Redmond Heights Senior Living

- facility_id: `fb138959-49d7-4867-9e96-8a8af30eede0`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 6 civil fines on 2025-04-03, 2026-07-08.
- after sentence: Washington DSHS imposed civil fines on 2025-04-03 and 2026-07-08.
- before: Washington DSHS imposed 6 civil fines on 2025-04-03, 2026-07-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2628/enforcement%20letters/2025/Redmond%20Heights%20Senior%20Living%202628%20CF%20CD%2056422%203%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2628/enforcement%20letters/2026/Redmond%20Heights%20Senior%20Living%202628%20CF%20CD%2079543%206%2030%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-04-03 and 2026-07-08. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2628/enforcement%20letters/2025/Redmond%20Heights%20Senior%20Living%202628%20CF%20CD%2056422%203%2024%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2628/enforcement%20letters/2026/Redmond%20Heights%20Senior%20Living%202628%20CF%20CD%2079543%206%2030%2026.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2480 South Hill Village, Assisted Living & Memory Care

- facility_id: `fb2864c3-6671-4327-ad77-a76e0d78f5fe`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-03-28, 2025-01-29, 2025-09-17, 2026-11-06.
- after sentence: Washington DSHS imposed civil fines on 2024-03-28, 2025-01-29, 2025-09-17 and 2026-11-06.
- before: Washington DSHS imposed 4 civil fines on 2024-03-28, 2025-01-29, 2025-09-17, 2026-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2024/South%20Hill%20Village%2C%20Assisted%20Living%20%26%20Memory%20Care%202480%20%28CF%29%20CD%2037914%20-%2003%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2025/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2052448%201%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2025/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2064314%209%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2026/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2084783%2010%2028%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-28, 2025-01-29, 2025-09-17 and 2026-11-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2024/South%20Hill%20Village%2C%20Assisted%20Living%20%26%20Memory%20Care%202480%20%28CF%29%20CD%2037914%20-%2003%2015%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2025/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2052448%201%2015%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2025/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2064314%209%204%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2480/enforcement%20letters/2026/South%20Hill%20Village%20Assisted%20Living%20%20Memory%20Care%202480%20CF%20CD%2084783%2010%2028%2026.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2381 Aegis of Queen Anne at Rodgers Park

- facility_id: `fbbd7d44-2dde-43d4-895b-d638ead729d0`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2024-03-07, 2024-10-18.
- after sentence: Washington DSHS imposed civil fines on 2024-03-07 and 2024-10-18.
- before: Washington DSHS imposed 4 civil fines on 2024-03-07, 2024-10-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2381/enforcement%20letters/2024/Aegis%20of%20Queen%20Anne%20at%20Rodgers%20Park%202381%20%28CF%29%20CD%2035339%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2381/enforcement%20letters/2024/Aegis%20of%20Queen%20Anne%20at%20Rodgers%20Park%202381%20CF%20CD%2047206%20-%2010%2014%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-03-07 and 2024-10-18. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2381/enforcement%20letters/2024/Aegis%20of%20Queen%20Anne%20at%20Rodgers%20Park%202381%20%28CF%29%20CD%2035339%20-%202%2027%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2381/enforcement%20letters/2024/Aegis%20of%20Queen%20Anne%20at%20Rodgers%20Park%202381%20CF%20CD%2047206%20-%2010%2014%202024.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 751523 ANAS ADULT FAMILY HOME

- facility_id: `fc2ce0ab-87e6-4e8d-8d0d-09960fea2d80`
- tier stored 3, main 0, branch 0
- review_status: None
- cause: branch matches main; stored text differs from current letters
- before sentence: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-01-01.
- after sentence: (no banner)
- before: Washington DSHS posted an inspection report with a Statement of Deficiencies on 2025-01-01. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/751523/inspections/2025/R%20Anas%20Adult%20Family%20Home%2052133%2053951%20-NF.pdf). As of 2026-11-22.
- after: (no banner)

### 1111 GARDEN COURTE ALZHEIMER COMMUNITY

- facility_id: `fd07de49-e910-41cd-b88f-46919b3176ba`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 22 civil fines on 2024-01-17, 2024-01-24, 2024-04-02, 2024-04-03, 2024-05-23, 2024-05-24, 2024-07-09, 2024-07-16, 2024-12-17, 2025-01-30, 2026-12-16.
- after sentence: Washington DSHS imposed civil fines on 2024-01-17, 2024-01-24, 2024-04-02, 2024-04-03, 2024-05-23, 2024-05-24, 2024-07-09, 2024-07-16, 2024-12-17, 2025-01-30 and 2026-12-16.
- before: Washington DSHS imposed 22 civil fines on 2024-01-17, 2024-01-24, 2024-04-02, 2024-04-03, 2024-05-23, 2024-05-24, 2024-07-09, 2024-07-16, 2024-12-17, 2025-01-30, 2026-12-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2031252%20-%2001%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2033985%20-%2001%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2038292%20-%2003%2020%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2037843%20-%2003%2020%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2041010%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2041009%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2043018%20-%2006%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20CF%20CD%2043293%20-%2007%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2051110%20-%2012%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2025/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2053259%20-%201%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2026/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2087687%2012%2010%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-01-17, 2024-01-24, 2024-04-02, 2024-04-03, 2024-05-23, 2024-05-24, 2024-07-09, 2024-07-16, 2024-12-17, 2025-01-30 and 2026-12-16. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2031252%20-%2001%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2033985%20-%2001%2011%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2038292%20-%2003%2020%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2037843%20-%2003%2020%2024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2041010%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2041009%20-%2005%2013%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20%28CF%29%20CD%2043018%20-%2006%2025%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/Garden%20Courte%20Alzheimer%20Community%201111%20CF%20CD%2043293%20-%2007%2002%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2024/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2051110%20-%2012%2004%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2025/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2053259%20-%201%2017%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/1111/enforcement%20letters/2026/GARDEN%20COURTE%20ALZHEIMER%20COMMUNITY%201111%20CF%20CD%2087687%2012%2010%2026.pdf). As of 2026-12-20. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2144 Easthaven Villa

- facility_id: `fd5c3ad3-11fa-426f-94d6-6bc8d7b65173`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 10 civil fines on 2024-08-14, 2024-08-19, 2024-11-08, 2025-03-17, 2025-06-06.
- after sentence: Washington DSHS imposed civil fines on 2024-08-14, 2024-08-19, 2024-11-08, 2025-03-17 and 2025-06-06.
- before: Washington DSHS imposed 10 civil fines on 2024-08-14, 2024-08-19, 2024-11-08, 2025-03-17, 2025-06-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2044167%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2044167%20-%2008%2005%202024%20Certified%20Mail.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2049160%20-%2010%2028%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2025/Easthaven%20Villa%202144%20CF%20CD%2055695%20-%203%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2025/Easthaven%20Villa%202144%20CF%20CD%2059558%205%2027%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2024-08-14, 2024-08-19, 2024-11-08, 2025-03-17 and 2025-06-06. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2044167%20-%2008%2005%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2044167%20-%2008%2005%202024%20Certified%20Mail.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2024/Easthaven%20Villa%202144%20CF%20CD%2049160%20-%2010%2028%202024.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2025/Easthaven%20Villa%202144%20CF%20CD%2055695%20-%203%206%2025.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2144/enforcement%20letters/2025/Easthaven%20Villa%202144%20CF%20CD%2059558%205%2027%2025.pdf). As of 2026-11-22. This is a state record, not a rating of care quality; families may want to ask the home about it.

### 2601 Fields Senior Living at Smokey Point

- facility_id: `ffb78cab-b428-48f3-b639-8585c1d653a7`
- tier stored 2, main 2, branch 2
- review_status: None
- cause: branch differs from main
- before sentence: Washington DSHS imposed 4 civil fines on 2025-11-14.
- after sentence: Washington DSHS imposed civil fines on 2025-11-14.
- before: Washington DSHS imposed 4 civil fines on 2025-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2601/enforcement%20letters/2025/Fields%20Senior%20Living%20at%20Smokey%20Point%202601%20CF%20CD%2067830%2010%2031%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
- after: Washington DSHS imposed civil fines on 2025-11-14. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/BH/2601/enforcement%20letters/2025/Fields%20Senior%20Living%20at%20Smokey%20Point%202601%20CF%20CD%2067830%2010%2031%2025.pdf). As of 2026-12-27. This is a state record, not a rating of care quality; families may want to ask the home about it.
