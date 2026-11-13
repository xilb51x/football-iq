# r19-followups (Nov 13 2026, off improve-r19 ddace21) - CTO round-2 review follow-ups

Branch only. Live /workspace/football and /workspace/football-db are unchanged until the CTO reviews. Nothing deployed, no schedules
enabled, no DB writes. The football.duckdb view change takes effect at the next `update.py` run after this is installed.

| item | change |
|---|---|
| F1 `wed` window | `wed` is a valid `--window` in postinactives.py, inactives_fetch.py, run.sh help, refreeze_post_inactives.sh and the Notte gate (W12 Wed Nov 25 GB@LA 8:00 PM ET). Gate crons: `0/15 22-23 ? * WED *` + THU at hour 0 (inactives ~6:30 PM ET = 23:30 UTC; auto band 23:20 Wed-00:00 Thu UTC). |
| F2 sunday-inactives | `_src/football-sunday-inactives.py` window_of() now maps Thursday to thu_early / thu_late / tnf (and the Fri/Sat/Wed rules below); built main.py staged as v1.2. **NOT redeployed** (needs James's OK); schedule.json, VERSION.txt and FUNCTION-IDS.json untouched (CTO's fdc2651 owns the schedule). |
| F3 Fri/Sat split | Same as Thursday: `fri_early` < 4 PM (Black Friday 3:00, Christmas 1:00), `fri_late` 4-6:59 PM (Christmas 4:30), `fri` 7 PM+ (Christmas 8:15); `sat_early` < 4 PM, `sat_late` 4-6:59 PM (Dec 19 5:00), `sat` 7 PM+ (Dec 19 8:20). All four copies (postinactives, inactives_fetch, Notte gate, staged sunday-inactives) agree. |
| F4 Christmas night | Gate crons add SAT to the hour-0 and 01:00 UTC schedules (Christmas LA@SEA 8:15 PM ET: inactives ~23:45 UTC Fri, band through 00:55 UTC Sat). |
| nits | run.sh help lists all windows; `v_injuries_by_week` and grade.py "on inactives list" skip `window='postgame_dnp'` (DuckDB column `window` = NCB `inactive_window`); docs/NCB-SCHEMA.md: row_key is local-only, natural NCB keys listed; window_merge.py stops (exit 1) when the new build and the published slate have different line formats (triplet vs median), warns when triplet settings differ. |

Proposed gate crons (UTC, disabled): `0/15 12-23 ? * THU,FRI,SAT,SUN,MON *`; `0/15 0 ? * THU,FRI,SAT,SUN,MON,TUE *`;
`0 1 ? * FRI,SAT,SUN,MON,TUE *`; `0/15 22-23 ? * WED *`. Disjoint (tested minute by minute over a week). The WED and THU-hour-0
slots fire every week once enabled (runs skip fast when no game is in the band); they can be limited to W12 if run count matters.

Tests: tests/test_r19_followups.py (window split in all four copies, valid choices, cron coverage of each special game's
60-100 min band, no double-fire, staged-not-deployed, view/grade filters on an in-memory DuckDB, NCB doc, window_merge format check).
