# Round 19 - Nov 13 2026 (ET): five fixes from the Week 10 TNF grade (WAS 24, NYG 21)

Motivation: `week10/GRADE_TNF.md` - 39/48 floors (81.2%). Six Singletary misses came from a stale ESPN Out tag on Cam Skattebo (he
played: 18-78-2) and a post-inactives rebuild that never ran; 8 lines finished above the ceiling (Daniels pass TD / INT / rush att,
Likely 9-127-1, Ekeler receptions, NYG total yards).
Scope: football metrics only. No betting or line data was read anywhere. Guards after every DuckDB write: `NO-MARKET GUARD OK: 46 tables/views,
1396 columns, 0 betting/line fields`; `market_guard.check()` OK. Nothing was retro-frozen; nothing used `--force-late`.
Scripts and outputs: `backtest/r19/` (r19_lib.py, r19_data.py, r19_stale.py, r19_passdef.py, r19_backup.py, *.json, *.csv).

KEEP rule (walk-forward, unchanged): a MODEL change goes live only if it beats control on held-out games not used for tuning
(sets here: TUNE = W2-4, held-out W5-6, W7, W8 [pre-inactives Sunday freeze + TNF], W10 TNF). Otherwise it stays behind a
`model_flags.json` off switch as a shadow check. Process/gate fixes (#1, #2) are not projection changes.

| ID | Change | Type | Result | Decision |
|---|---|---|---|---|
| R19-01 | Post-inactives rebuild gate (`postinactives.py`) | process | dry-run + scratch test builds pass for all Sunday/Monday windows | **LIVE for Sunday** |
| R19-02 | Stale Out tag -> unconfirmed + hold group until inactives; active after release if not listed | gate rule | caught 4/4 ESPN-Out players who played (W9-W10); W10 TNF floors .812 -> .912 | **LIVE** (switch `stale_out_hold`) |
| R19-03 | Opponent pass-defense scaling (QB pass yds/completions, WR/TE rec yds/receptions/rush+rec) | model | fails on held-out sets | **HOLD** (shadow, `r19_shadow.opp_pass_def.enabled=false`) |
| R19-04 | Next-man-up bump when a starter is out | model | worse MAE on fit set and W8 | **HOLD** (shadow, `r19_shadow.next_man_up.enabled=false`) |
| R19-05 | Data gaps: FTN W8-9, post-game inactives W8-10, fetch step in update.py | data | loaded; gaps listed below | **LIVE** (data only) |

## R19-01 post-inactives rebuild gate - LIVE (process)
`/workspace/football/postinactives.py --window early|1pm|late|snf|mnf|tnf|sat [--file manual.csv] [--dry-run] [--test-build] [--no-freeze]`
- Picks the window's not-final games from `order.json` (same ET windows as `inactives_fetch.py`). **Refuses if any window game has kicked off.**
- Builds in a scratch copy `/workspace/football_postinact/<season>w<week>_<window>/` with `order.json` cut to the window games and
  `GAME_COUNT_RELAX=1` (new env switch in `gen.py`, used only there) - TNF-only style, so another game's roster/QB/game-count gate
  (the Nov 12 `GAME LIST FAIL: order.json has 12 games, schedule week 10 has 14`) cannot block a window.
- Steps: practice_log, injury_fresh, stale_qb_check --strict, inactives_fetch (ESPN game roster didNotPlay [+ --file]; fails if a team's
  list is not out), gate, gen, volume, user_stats, TD labels, thresholds, slate, published_sync, verify, window_merge, verify (window teams),
  market-word check -> `week<N>/post_inactives/<window>/`; inactives files copied back; then
  `predict.py --game <id> --model-version <live-sha>_post_inactives --source .../PUBLISHED.json` per game (predict.py also refuses after kickoff); both guards.
- Main slate files (`week10/*.md`, `week10/PUBLISHED.json`) are not touched.
- Fixes found while testing (all live): `window_merge.py` dropped the `triplet` / `lower_probability` / `display_r13` keys, so a merged
  window file froze as **median form with no floors** (predict.py dry-run: "54 lines (median form)" -> "54 lines (triplet form)" after the fix);
  `gen.py` left a 0-byte ESPN summary after a fetch timeout and then crashed on the Surface line (now fetch-then-write, and a missing summary
  prints "surface NOT FOUND"); `thresholds.py` crashed when a hold emptied the Most-rushing-yards / First-TD candidate pool (now a blank line).
- Week 10 dry runs (Fri Nov 13 ~5:49 AM ET, `week10_extras/postinactives_dryrun_20261113.log`): early NE@DET (Sun 9:30 AM), 1pm 7 games,
  late 3 games, snf PIT@CIN, mnf LAC@BAL; ESPN game rosters 404 (lists not posted yet), nothing frozen.
- Scratch test builds with current pre-inactives inputs (`--test-build`: no inactives fetch, nothing copied back, nothing frozen):
  logs `week10_extras/postinactives_testbuild_<window>_20261113.log`. predict.py `--dry-run` on the merged files parses triplet form
  (PIT@CIN 54 lines, MIN@GB 41, HOU@CLE 45).
- Test-build results: early (NE@DET), 1pm (7 games incl. HOU@CLE, MIN@GB), snf (PIT@CIN), mnf (LAC@BAL) **OK**. late (SEA@LV, LA@ARI, SF@DAL)
  stops in gen.py: `GATE FAIL: SEA QB S.Darnold not confirmed by roster gate` - ESPN lists Darnold Out, the Thursday NFL.com report has
  him DNP with no designation yet, so the stale-Out rule holds him until Friday's report or the inactives. The old rule also removed him
  (ESPN Out), so this is the existing QB gate, not a new block; it clears with the Friday report, the inactives, or a dated QB note.
- Sunday schedule (ET): early ~8:00 AM, 1pm ~11:30 AM, late ~2:35 PM, snf ~6:50 PM, mnf Mon ~6:45 PM. If ESPN lags, pass `--file inactives/manual_<w>.csv`.

## R19-02 stale injury tag - LIVE (gate rule, owner-directed)
Rule (gate.py): ESPN live list says **Out** but the NFL.com report for the week has **no Out/Doubtful** designation -> UNCONFIRMED.
Before his team's official inactives: he is held out and his position group on that team (RB/FB; WR/TE; QB -> QB/WR/TE) publishes
blank ("unconfirmed role ... held until official inactives"). After release, if he is not on the list he passes as active (old code kept
removing him because ESPN still said Out - the exact Skattebo failure even after inactives). Switch: `model_flags.json stale_out_hold`
(`enabled`, `hold_group`).

Backtest weeks 6-10 (`r19/r19_stale.py`; played = offense snaps > 0, W10 = any volume, TNF only):
- nflverse final-report Out, skill players: **0 of 97 played** (W6 31, W7 22, W8 16, W9 27, W10 1). Out+Full/Limited practice in that
  report (20 cases) never played either, so that variant is not used.
- ESPN live-list Out (snapshots exist for W8-W10 only): **4 of 11 played** (W8 0/4, W9 2/4 Kaleb Johnson, Jonnu Smith; W10 2/3 Cam Skattebo,
  Treylon Burks). All 4 had the contradiction (NFL.com not Out/Doubtful); 9 flagged in total (precision 4/9, recall 4/4).
- Floor hit on the graded frozen lines (held lines leave the published set until inactives):

| set | control | candidate (held lines removed) | held lines (their floor hits) |
|---|---|---|---|
| W8 TNF live (CAR@GB) | 38/42 .905 | 28/30 .933 | 12 (10) |
| W8 TNF post-inactives | 41/45 .911 | 28/30 .933 | 15 (13) |
| W8 Sunday pre-inactives | 416/515 .808 | 408/507 .805 | 8 (8) |
| W10 TNF live (WAS@NYG) | 39/48 .812 | 31/34 .912 | 14 (8) |
| W7 retro test | 399/490 .814 | 399/490 .814 | 0 (no ESPN snapshot that week) |

W8 Sunday is 0.3 pt lower (8 held lines all hit), so this is not a strict KEEP pass as a model rule; it ships as the owner-directed
gate rule paired with R19-01, which restores every held line at the post-inactives rebuild. `hold_group=false` keeps only the
post-release fix. Current Sunday check (scratch gate, Fri 5:58 AM ET): Josh Jacobs (GB) ESPN Out, NFL.com no designation yet (DNP) ->
GB RBs held (Kaleb Johnson, MarShawn Lloyd) until Friday's report or the inactives.

## R19-03 opponent pass-defense scaling - HOLD (fails KEEP)
`r19/r19_passdef.py`: walk-forward 2026 pbp before the line's week; QB pass yds x (opp pass yds/dropback / league)^g, completions x
(opp cmp/att / league)^g; WR/TE rec yds, receptions, rush+rec x (opp yds or rec per target allowed to that position / league)^g; shrink K
league-average plays. K in {50,150,400}, g in {.5,1,1.5} picked on TUNE by MAE. Ceilings in both arms = live triplet sqrt family.

| cat | K, g (TUNE pick) | W5-6 MAE | W7 MAE | W8 MAE | W10 TNF MAE | held-out ceiling cover | KEEP |
|---|---|---|---|---|---|---|---|
| pass yds | 400, .5 | 59.17 -> 58.32 | 72.17 -> 72.24 | 67.31 -> 68.57 | 49.0 -> 53.1 (n1) | .908 -> .898 | no |
| completions | 400, 1.5 | 4.43 -> 4.36 | 4.71 -> 4.57 | 6.15 -> 6.25 | 2.00 -> 2.34 (n1) | .847 -> .827 | no |
| rec yds | 400, .5 | 24.00 -> 24.03 | 26.19 -> 26.12 | 23.42 -> 23.45 | 29.71 -> 29.76 | .886 -> .886 | no |
| receptions | 400, .5 | 1.74 -> 1.74 | 1.44 -> 1.44 | 1.69 -> 1.70 | 1.29 -> 1.29 | .840 -> .840 | no |
| rush+rec yds | (no TUNE rows; pick not tuned) | - | 30.00 -> 29.92 | 25.81 -> 25.79 | 32.67 -> 32.65 | .756 -> .756 | no (untuned; +0.03 MAE gain) |

Thursday: the opponent factor for the Giants pass defense was below league average, so it would have LOWERED Daniels (pass yds
200 -> 195.9) - the wrong direction; Likely (TE) rec yds 45 -> 45.5. Opponent pass-defense rates through W9 do not explain the
Washington passing ceiling breaks. Shadow: `r19_shadow.py --week N` writes `week<N>_extras/R19_SHADOW.md`; R16-05a/05d stay held.

## R19-04 backup / next-man-up redistribution - HOLD (fails KEEP)
`r19/r19_backup.py`: 54 starter-out events (group share >= .45 over his last 3 games, played one of the last 2, no volume this week),
101 affected lines (75 next-man lines). Next man = best depth-chart rank (depth_charts_daily before game day), fallback prior share.
alpha picked on W2-6 (few events), held-out W7, W8 (W10 TNF had no starter-out event: Skattebo came BACK, which is R19-02's case).
- A (next man x (1+a)): best a = .10 (smallest in grid) and still worse on the fit set: MAE 8.56 -> 8.86. W7 17.10 -> 16.30, W8 9.31 -> 9.54. FAIL.
- B (next man x (1+a), others x (1-a/2)): fit 8.56 -> 8.97; W7 17.10 -> 16.26 (floor .750 -> .900); W8 9.31 -> 9.58 (floor .655 -> .759). FAIL (MAE).
- Next-man residual (actual - live median): TUNE -1.23, W5-6 -3.82, W7 +17.36, W8 +2.60 - no stable direction; the live proportional
  redistribution is not biased enough to fix with a bump.

## R19-05 data gaps - LIVE (data)
- New `football-db/fetch_extra.py` (called by `update.py --week N` before the load): FTN charting refresh (nflverse
  `ftn_charting_2026`, banned columns stripped, refuses fewer rows), post-game ESPN didNotPlay backfill for weeks N-1 and N into
  `football/inactives/postgame_dnp.csv` (loaded as `inactives.window='postgame_dnp'`, grading/backtest data only), participation probe.
- Run Nov 13 5:40 AM ET: FTN 16,070 rows (max W7) -> 23,126 (max W9); DuckDB `ftn_charting` 2026 W7 166 -> 2,287, W8 2,381, W9 2,554.
  Post-game DNP 405 rows (W8 196, W9 192, W10 TNF 17); `inactives` 475 -> 880 rows.
- Snap counts and PFR pass/def: loaded through W9 (W10 not published by nflverse yet). NGS receiving has W10 (5 rows).
- Still missing: nflverse `pbp_participation_2026` (HTTP 404, known); W10 snaps/PFR/FTN (not published yet); official 90-min
  inactives for W9 were never captured pre-game (post-game DNP backfill substitutes for grading); `practice_reports` has no W9 rows
  (practice_log missed that week); W10 Sunday official inactives post Sunday ~90 min before each window.

## Files changed
football: postinactives.py (new), r19_shadow.py (new), gate.py, thresholds.py, gen.py, window_merge.py, config/model_flags.json
(`stale_out_hold`, `r19_shadow`); football-db: fetch_extra.py (new), update.py; backtest/r19/*; code/notte/football-post-inactives-gate (prepared,
not deployed); docs/BROWSERACT-INACTIVES.md (spec only).

## Warehouse / NCB / guards
- DuckDB: `update.py --week 7|8|9 --no-fetch` (5:41 AM ET) after `fetch_extra.py`; guards OK after every write.
- NCB footballdb sync (`--tables inactives,load_log`): 405 inactives rows and 174 load_log rows sent over three applies (the first stopped
  on an NCB read timeout, the second left 10 timeouts, the third sent them); 0 errors remaining (dry run afterwards: 0 to send).
  Logs /tmp/football-ncb-sync-r19-20261113*.log. `practice_reports` is not an NCB table.
