# WA banner fix dry run, 2027-01-01

This earlier comparison covered 872 licenses and used the later-letter date rule. The stored-row comparison is `docs/compliance/wa_banner_stored_dryrun_20270102.md`.

This is a read-only comparison. Nothing was written to Supabase.

## Method

- Roster: the 872 Washington licenses in the attached `flags_latest.jsonl`.
- Letters: live DSHS AFH forms pages and PDFs, read with the production reader.
- Before: current `main` classifier, as of 2027-01-01.
- After: this branch's classifier, same letter text, same as-of date.
- `scrapers/compliance_flags_run.py --dry-run` needs `DATABASE_URL`. That variable was not set here, so the dry run called the same reader and classifier without opening a database connection.
- Read-only SQL on project `fwvrupjgwvvzqiutwwdg` confirmed the live stored banners for the three example homes. No other project was queried.
- The database has 7308 Washington facilities with a license number. This dry run covers the 872 licenses in `flags_latest.jsonl`, which is the set the local prototype scored.

Homes compared: 872. Homes whose production output changed: **3**.

## Changed homes

### 756400 Beacons of Hope Adult Family Home LLC

- Before tier: 1
- After tier: 1
- Before banner: Washington DSHS revoked the license on 2026-09-15, issued a Stop Placement order on 2026-05-29, and mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Cont%20SP%20CD%2074545%205%2018%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- After banner: Washington DSHS revoked the license on 2026-09-15, issued a Stop Placement order on 2026-09-15, and mailed that notice again on 2026-10-22. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- Before dates: `[{"type": "revocation", "date": "2026-09-15", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf", "lifted_by": null}, {"type": "stop_placement", "date": "2026-05-29", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Cont%20SP%20CD%2074545%205%2018%2026.pdf", "lifted_by": null}, {"type": "returned_mail", "date": "2026-10-22", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Returned%20Mail%20CD%2083023%209%201%2026.pdf", "lifted_by": null}]`
- After dates: `[{"type": "revocation", "date": "2026-09-15", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf", "lifted_by": null}, {"type": "stop_placement", "date": "2026-09-15", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Rev%20SP%20CD%2083023%209%201%2026.pdf", "lifted_by": null}, {"type": "returned_mail", "date": "2026-10-22", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756400/enforcement%20letters/2026/Mwaura%20Beacons%20of%20Hope%20Adult%20Family%20Home%20LLC%20756400%20Returned%20Mail%20CD%2083023%209%201%2026.pdf", "lifted_by": null}]`

### 756680 Bella Serene Care Adult Family Home

- Before tier: 1
- After tier: 2
- Before banner: Washington DSHS placed conditions on the license on 2026-08-21. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- After banner: Washington DSHS issued a Stop Placement order on 2026-10-27 and lifted it on 2026-11-17, placed conditions on the license on 2026-08-21, and a later letter dated 2026-10-27 superseded those conditions with civil fines, and imposed 3 civil fines on 2025-11-14, 2026-10-27. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Lift%20SP%20CD%2086203%2011%205%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf); superseding letter: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf); Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2025/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20CF%20CD%2068085%2011%2010%2025.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- Before dates: `[{"type": "conditions", "date": "2026-08-21", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf", "lifted_by": null}]`
- After dates: `[{"type": "stop_placement", "date": "2026-10-27", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Lift%20SP%20CD%2086203%2011%205%2026.pdf"}, {"type": "conditions", "date": "2026-08-21", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20SP%20and%20Cond%20CD%2082118%208%2018%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf"}, {"type": "civil_fine", "date": "2025-11-14", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2025/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20CF%20CD%2068085%2011%2010%2025.pdf", "lifted_by": null}, {"type": "civil_fine", "date": "2026-10-27", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/756680/enforcement%20letters/2026/Edris%20Bella%20Serene%20Care%20Adult%20Family%20Home%20756680%20Cont%20SP%20and%20CF%20Superseding%20Cond%20CD%2085242%2010%2019%2026.pdf", "lifted_by": null}]`

### 758114 BEST COMFORT ADULT FAMILY HOME 2 LLC

- Before tier: 2
- After tier: 2
- Before banner: Washington DSHS issued a Stop Placement order on 2026-02-17 and lifted it on 2026-04-03, and placed conditions on the license on 2026-02-17 and lifted them on 2026-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- After banner: Washington DSHS issued a Stop Placement order on 2026-02-19 and lifted it on 2026-04-03, and placed conditions on the license on 2026-02-19 and lifted them on 2026-04-03. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf); lift: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- Before dates: `[{"type": "stop_placement", "date": "2026-02-17", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf"}, {"type": "conditions", "date": "2026-02-17", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf"}]`
- After dates: `[{"type": "stop_placement", "date": "2026-02-19", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf"}, {"type": "conditions", "date": "2026-02-19", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%202%2012%2026.pdf", "lifted_by": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/758114/enforcement%20letters/2026/Abireha%20BEST%20COMFORT%20ADULT%20FAMILY%20HOME%202%20LLC%20758114%20Lift%20Amended%20Cont%20SP%20and%20Cond%20CD%2072005%203%2023%2026.pdf"}]`

### 755287 Blessed Shades Adult Family Home LLC

This home did not change. Stop Placement already read 2026-10-07 on main, from the October 7 letter, not the November 19 returned-mail notice.

- Before tier: 1
- After tier: 1
- Before banner: Washington DSHS revoked the license on 2026-10-07, issued a Stop Placement order on 2026-10-07, and mailed that notice again on 2026-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- After banner: Washington DSHS revoked the license on 2026-10-07, issued a Stop Placement order on 2026-10-07, and mailed that notice again on 2026-11-19. Source: DSHS (https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf). As of 2027-01-01. This is a state record, not a rating of care quality; families may want to ask the home about it.
- After dates: `[{"type": "revocation", "date": "2026-10-07", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf", "lifted_by": null}, {"type": "stop_placement", "date": "2026-10-07", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Notice%20of%20Cont%20SP%20CD%2081669%209%2028%2026.pdf", "lifted_by": null}, {"type": "returned_mail", "date": "2026-11-19", "url": "https://fortress.wa.gov/dshs/adsaapps/lookup/RCSForms/AF/755287/enforcement%20letters/2026/Rimui%20Blessed%20Shades%20Adult%20Family%20Home%20LLC%20755287%20Returned%20Mail%20CD%2081669%209%2028%2026.pdf", "lifted_by": null}]`

## Comparison with flags_latest.jsonl

The local prototype and the production builder are different programs. Banner wording, Tier 3 deficiency detection, civil-fine counting, and license-limit letters already differed before this fix. Those differences are listed here and were not changed.

Homes whose after-tier differs from `flags_latest.jsonl`: 84.

Tier pairs (production after, flags_latest):

- production 0 vs flags_latest 3: 43
- production 0 vs flags_latest 1: 16
- production 2 vs flags_latest 3: 13
- production 3 vs flags_latest None: 6
- production 0 vs flags_latest 2: 2
- production 2 vs flags_latest 1: 2
- production 3 vs flags_latest 1: 2

The largest groups:

- Production has no license-limit action. `flags_latest` marks many homes Tier 1 from a limitations letter.
- Production Tier 3 looks for a Statement of Deficiencies or Plan of Correction in the last three years. The prototype's cited-report test is different, so some Tier 3 homes do not match.
- Some homes returned no documents on this live fetch. `flags_latest` still has older cached letters for a few of those licenses.
- Production counts civil fines from dollar amounts on the letter. The prototype counts letters. For 756680, production says 3 civil fines and `flags_latest` says 2.
- For 756680, production dates the lifted Stop Placement from the October 27, 2026 continuation letter and the November 17, 2026 lift letter. `flags_latest` dates the order from the August 18, 2026 effective date, the August 21 notice, and the November 5 effective lift date.
- For 755287, production cites the October 7 Notice of Continued Stop Placement. `flags_latest` cites the October 7 Rev and Cont SP letter. Both date the Stop Placement 2026-10-07.

Full per-home tier differences are in `docs/compliance/wa_banner_fix_dryrun_20270101.json`.
