# Changelog (Football IQ)

## Dec 18 2026, ~12:40 PM ET (Claude): P1 fixes: gate removal log, injured-reserve holds, dashboard holds, write-up text, ET times, freeze snapshot
- James's P1 list (items 4 and 5). Branch `claude/p1-week15-gate-writeups`, stacked on the P0 branch (PR #164); draft PR (link in docs/CLAUDE_HANDOFF.md). Not merged; needs James's OK.
- **4a. Every gate removal is logged with its reason.** `gate.py` prints `GATE REMOVALS by reason` and one `GATE REMOVED <team> <name> [<group>]: <reason>` line per player, and writes `gate_removed.csv` and `GATE_LOG.md` into the build folder (Week 14's reasons were never saved). New `football/gate_reasons.py` v1.1 and `tools/gate_audit.py` v1.0.
- **4b. Active starters removed.** Cause: an old "Placed on injured reserve" or "Designated to return from injured reserve" transaction with no later "activated" line in ESPN's feed (Week 14 Jordan Addison; Week 15 Addison, Isiah Pacheco, RJ Harvey). Now resolved when ESPN's roster and nflverse both list the player active, the move is a day or more old, and the injury report does not list him Out/Doubtful/IR. Releases, waivers, trades, suspensions still remove. Flag `ir_return_resolve` (config/model_flags.json).
  - Week 15 shadow build (audit run 50350427429): removals 178 -> 173 of 664; Addison, Pacheco and Harvey pass. The 6 removed players with real usage all have a real reason (Trevor Lawrence and Bucky Irving held as stale ESPN Out until inactives, Jawhar Jordan practice squad, Devin Singletary on KC, David Montgomery IR group, Darius Cooper Out).
- **4c. Doubtful / held players.** 0 published Week 15 lines for players listed Out/Doubtful/IR (gate removes them). The leak was the dashboard export: `dashboard/full_dist.py` showed full numbers and an anytime-TD price for players the published list holds blank. It now leaves them out and lists them under `held`. Week 15: 66 players held, 57 of them had an anytime-TD price the dashboard no longer shows.
- **5a. "Not yet confirmed from the ESPN game-roster starter flag"** no longer prints when the QB note or the stale-QB check confirms the starter (`plain_words.py`).
- **5b. Times.** UTC times print as Eastern (`line_why.py`: "2026-12-17T02:05Z" -> "Dec 16, 2026 9:05 PM ET"); `explain.py` stamps the build in Eastern.
- **5c. Freeze snapshot.** `football-db/predict.py` stores each game's complete published line set, every anytime-TD price for both teams and the WHY / LINE_MATH records in new DuckDB table `predictions_frozen_snapshot`. Blank lines are no longer counted as unread. Week 15 check: 15 games, 1,198 published lines, 260 anytime-TD prices, 731 WHY and 716 LINE_MATH records; 0 published lines the freeze cannot read (Week 14: 0 of 680).
- Write-up math still 0 of 716 failing on the fresh Week 15 build.
- Files: football/{gate,gate_reasons,plain_words,line_why,explain}.py, football/config/model_flags.json, dashboard/full_dist.py, football-db/{pred_lib,predict}.py, tools/gate_audit.py, .github/workflows/football-writeup-audit.yml, tests/test_p1_writeup_text.py, tests/test_p1_gate_dist.py, docs.
- Tests: 539 pass / 18 fail; the same 18 network-only failures as main. 11 new tests pass. gitleaks (workflow secrets-scan): 0 findings.
- Deploy: none. The next `football-publish` and freeze runs after merge use it.
- Open: `predictions_frozen_snapshot` is DuckDB only (not in NCB). Doubtful status that changes after the gate runs is only caught by the next gate run. P2 (team lines on the dashboard, 2026 feeds, unwired metrics) comes in its own PR.

## Dec 18 2026, ~1:30 PM ET (Claude): P0 fixes before Week 15: write-up math, NCB note length, QB notes check
- James asked for three P0 fixes before the Week 15 Sunday slate (Dec 20). Branch `claude/p0-week15-r23-math`, draft PR (link in docs/CLAUDE_HANDOFF.md). Not merged; needs James's OK.
- **1. "Why these numbers" math.** Learned-model (R23) lines now print the real chain: factor baseline, the learned model's number, the 0.5-1.8x guard, then the exact published floor / prediction / ceiling. `thresholds.py` writes `LINE_MATH.json` (team lines, pass TD / INT Poisson lines, rush+rec sums, range detail from `model_range.band_detail`); `explain.py` + `reconcile.py` read it (`reconcile_r23_line`, `reconcile_line_math`). `volume.py` driver text now prints its exact inputs (targets x yds/tgt, rush att x YPC, wind, coverage, circadian, stacked-cut cap) so every step has a number. Numbers did not change; only the write-up text.
  - Before (published Week 15 full build, run 49955507014): 519 of 752 player lines failed the math check (276 "math doesn't add up", 243 "some steps have no number"). Across every Week 15 write-up file: 1,085 of 1,566.
  - After (fresh Week 15 shadow build with this branch, audit run 50345200607): **0 of 705 lines fail; 0 chains miss the published number.**
  - New audit: `tools/writeup_math_count.py` v1.3 + `.github/workflows/football-writeup-audit.yml` v1.3. The fresh shadow build is the gate (fails on any failing line); the old-artifact count is report only, because old builds have no `LINE_MATH.json`.
- **2. NCB `predictions_frozen` write failure** (Dec 14 MNF run 49424181042, `Data too long for column 'note'`). `box/sync_duckdb_to_ncb.py` v2.0 reads every `VARCHAR(N)` limit from `ncb/tables.json` and cuts longer text to N characters (ending in "...") before the hash, and logs each cut (`TRUNC <table> <key> <col>`). The full text stays in DuckDB.
- **3. Stale QB notes.** `stale_qb_check.py` v2.0 checks every STALE / DRIFT flag against ESPN's game-roster starter flag (or depth chart + injury report before rosters post). A real conflict now FAILs with a GitHub error annotation; ESPN down prints UNVERIFIED, never a bare OK. Week 15 fresh build: `OK, 3 STALE/DRIFT flags confirmed by ESPN: JAX Quinn Ewers, NO Spencer Rattler, WAS Jayden Daniels`. `qb_notes_auto.py` v2.0 also writes a note when the projected QB is listed Out / Doubtful / IR on ESPN (found while testing: Week 15 stopped with "GATE FAIL: JAX QB T.Lawrence not confirmed"; now JAX gets Quinn Ewers from ESPN).
- Files: football/{thresholds,model_range,r23_model,explain,reconcile,volume,stale_qb_check,qb_notes_auto,gate}.py, box/sync_duckdb_to_ncb.py, tools/writeup_math_count.py, .github/workflows/football-writeup-audit.yml, tests (test_line_math_writeup, test_reconcile, test_ncb_varchar_fit, test_stale_qb_espn, test_qb_notes_auto), docs.
- Tests: 528 pass / 18 fail; the same 18 fail on main (network-only `test_free_sources` and `test_changed_games` window exit code). `test_market_flags_isolation` also failed on main because docs/SYSTEM_MAP.md (prose) was not on its docs allowlist; added. 29 new or changed tests pass. gitleaks (workflow secrets-scan): 0 findings.
- Deploy: none. The next `football-publish` run after merge uses it.
- Open: P1 (gate removal log, Doubtful players, stale write-up text, ET times, full freeze snapshot) and P2 (team lines on the dashboard, 2026 feeds, unwired metrics) come in separate PRs.

## Dec 16 2026, ~9:30 AM ET (Grok CTO): CTO-114 record for Claude PR #159
- `docs/KNOWLEDGE_TRANSFER.md`: new section "CTO-114" recording PR #159 (`0db97b02`: SYSTEM_MAP + weekly football NCB backup) and James's decision (t1183s4809) to back up the other NCB databases weekly.
- The all-database backup is built in the private repo `xilb51x/box-backup-20261121` (this repo is public). Docs only here; no code, deploy or data change.
- Undo: revert this commit.

## Dec 16 2026, 4:30 AM ET (Claude): full backup + system map for handover
- James: "back all of your new changes and updates and databases ... up to GitHub and update readme, changelog ... so another AI can look up ... what's going on".
- New `docs/SYSTEM_MAP.md`: one page with code areas, every data store and its backup, scheduled jobs, outside sources, the current model state (R23 live, R22 ranges, Quick slips) and open items. README points to it first.
- New `ncb/backup.py` + `.github/workflows/ncb-backup.yml`: weekly (Wed 4:23 AM ET) + manual backup of all 11 NCB football tables to the `ncb-backup` data branch as gzipped JSON + MANIFEST.json; secret-looking columns (`secret_key`, token, password, api_key) are dropped first. First run is dispatched after merge.
- Already in GitHub: `football.duckdb` + betting-db (release `football-state-latest`), the input bundle (`football-inputs-latest`), R21/R23 states (`football-metrics` branch) and grades (`football-results` branch).
- Not backed up here: the other NCB databases on the account (bettingdb, parlaydb, tradingdb, ...) belong to other projects and have no key in this repo (open item for Grok CTO).
- All Claude work from Dec 13-16 is merged on main (PRs #141, #147, #149, #150, #152-#158). No unmerged local changes.
- Tests: `ncb/backup.py` scrub check; gitleaks clean.

## Dec 16 2026, 4:05 AM ET (Claude): R23 learned model is LIVE for rush att, rush yds, receptions, rec yds, rush+rec yds; Quick slips have no leg limit
- James: "B WIRE IT NOW" and "No leg limits on quick slips".
- `football/r23_model.py` (new): same features and model as `backtest/r23`. It refits on every completed REG game, predicts the upcoming week's median per player (players on the team's latest game roster, >=3 games this season, same volume gates as the backtest) and writes `r23_state.json`. `Live` looks up by team + name and fails closed on a wrong week, an ambiguous name or a missing row.
- `.github/workflows/football-r23-refit.yml` (new): Tue/Wed/Thu/Sat/Sun mornings + manual dispatch; pushes `r23_state.json` to the football-metrics data branch (never main). Trial run 49713386051: week 15, 187 players, 472 predictions (e.g. CeeDee Lamb 85.9 rec yds, Amon-Ra St. Brown 6.8 receptions, Chuba Hubbard 21.3 rush att).
- `football/thresholds.py`: for the 5 keep stats the R23 median replaces the volume x metric-layer prediction and the model range scales with it. Ratio guard 0.5-1.8x the old prediction; the old path is kept when there is no row. MEDS tag `R23`; the run log prints applied / no row / refused counts. Flag `football/rules/flags_override.json` `r23.enabled=true` (OFF SWITCH: false). Pass att / completions / pass yds stay on the old path (not better every season).
- Quick slips (`dashboard/web/autoslip.js`): no leg limit. Each tier takes every line in scope that clears it, one strike per line (server max 200 legs; any Kalshi combo cap is reported at send).
- Tests: `tests/test_r23_live.py` (5 new); Python suite 433 pass / 18 fail (same network-only failures as main); `autoslip_test.mjs` 18 checks and all dashboard tests pass. gitleaks clean.
- Merged PR #157 (a35a9fab). Deployed: run 49714063168, DEPLOY_ID 6b220bf624d10b9a8b4c5b71 (rollback 6b21fe05a60c032810b64ab4). Live refit run 49714060509 pushed week 15 r23_state.json (187 players).
- Open: the first week is live without a shadow week (James chose B). Compare week 15 grades for R23 lines vs old (MEDS tag) once graded.

## Dec 16 2026, 3:20 AM ET (Claude): R23 backtest, a learned-combination model beats plain averages (not live yet)
- James: "I don't think we are actually looking at all the data" -> "A. Full send". Step 1: `backtest/r23/r23_bt.py` + `.github/workflows/football-backtest-r23.yml` (run 49705926508). HistGradientBoosting on about 90 pre-game football features (usage/air-yards shares, aDOT, recent and season form, team pace/pass rate/EPA, opponent defense, home, roof, wind, temp), walk-forward, no betting columns.
- Result (2022-2026): MAE 1.6-4.6% better than the best plain average on every stat; it passes the every-season rule for rush att, rush yds, receptions, rec yds and rush+rec yds. The over/under split moves to about 49% (averages: 42-45% on yardage). Full table: `backtest/r23/R23_RESULTS.md`.
- Open: step 2, wire into publish behind a flag (weekly refit, upcoming-week features, shadow week vs live). Routes-run data still has no free source.

## Dec 16 2026, 3:00 AM ET (Claude): Quick slips: one-tap High / Medium / Low / game-script stack slips, Kalshi-listed strikes only
- James: auto-fill slips from our best floor/ceiling calls, split into high / medium / low chance, plus mix-and-match stacks (passing + receiving ceilings, more rush attempts and INTs in bad weather); all games, or only the open game tab; check Kalshi so every slip is takeable.
- New `dashboard/web/autoslip.js` + "Quick slips" box (`index.html`, `style.css`). Buttons: High chance (4 legs, each >= 78% by our model, highest listed strike that clears it), Medium (3 legs near 66%), Low / upside (2 legs, 30-55%, toward the ceiling), Game-script stacks (shootout: both QBs' pass yds + top WR rec yds; lopsided game >= 6 pts: favorite RB rush att, underdog QB pass att + top WR receptions; bad weather from the game write-up's forecast: both RBs' rush att + both QBs' INT 1+).
- Scope: every upcoming (not kicked off) game, max 2 legs per game and 1 per player; with a game chip selected, only that game. Each tap makes a new slip in the queue (nothing is sent).
- Kalshi: every leg is a strike in the listed-strike feed (`/api/kalshi-strikes`, thresholds only, no prices); lines with no market are skipped; if the feed has not loaded nothing is built. Chances are our model's (`legP`, football data only). A stack's shown chance multiplies legs as if independent (stacked legs move together, so the real chance is usually higher).
- Tests: new `dashboard/tests/autoslip_test.mjs` (17 checks); all dashboard `.mjs`/`.mts` tests pass; browser check with the slate + mocked strike feed: all 4 buttons and the single-game scope build slips, no console errors. gitleaks clean.
- Merged PR #155 (1ee67fdd). Deployed: dashboard-site-deploy run 49705752826, DEPLOY_ID 6b21fe05a60c032810b64ab4 (rollback 6b21a03d25e63d2785be61cb); live page serves the Quick slips box.
- Open items: none.

## Dec 16 2026, 2:05 AM ET (Claude): receiving-yards ranges account for how many games we have on a player
- James: "Improve our prediction model for greater accuracy" -> "A. Fix player ranges" -> "A. Rule-safe fix". Graded 2026 weeks showed player ranges too narrow (rec yds floor reached 86.6%, over ceiling 15.9% vs 90% / 10% targets).
- `football/model_range.py`: new `small_n_z(n)` = t(0.90, n-1) x sqrt(1+1/n) (textbook predictive interval for one new game from n games); `normal_band(..., n=, small_n=)` uses it for stats in `SMALL_N_STATS` when n >= 3. Nothing fit to hit rates. `football/thresholds.py`: range records carry `n` from `VPN.pkl`.
- Walk-forward backtest `backtest/r22/r22_bt.py` + `.github/workflows/football-backtest-r22.yml` (Actions run 49696039888; nflverse 2022-2026 REG, each row uses only that player's earlier games this season, no betting columns). Keep rule: lower 10/90 pinball loss on every season.
  - rec yds: loss 10.180 -> 10.004 (-1.7%), floor reached 91.1% -> 95.2%, over ceiling 14.5% -> 11.5%: KEEP (on).
  - rush yds 12.364 -> 12.298 and rush+rec yds 14.293 -> 14.267 better overall but not every season: off. pass att, completions, pass yds, rush att, receptions got worse: off.
- Tests: `tests/test_model_range.py` 11 pass (2 new); full suite 428 pass / 18 fail (same 18 network-only failures as main). gitleaks clean.
- PR #154. Deploy: none needed (the next football-publish run uses it; dashboard code unchanged).
- Open items: none new.

## Dec 15 2026, 3:08 PM ET (Claude): dashboard shows the post-game results check; weekly summary keeps every graded game
- James asked why the system did not check predictions vs what happened. It did: every Week 14 game was graded automatically (NCB `prediction_grades`: all 15 games, MNF PIT@JAX at 11:30 PM ET Mon, right after the final). Two gaps: (1) the dashboard never showed it; (2) `football/results/week14/summary.json` only listed the games of the LAST grade run, so `grade_catchup` saw earlier games as ungraded and kept re-dispatching them (13 Sunday games <-> MNF), and the week report dropped MNF/TNF.
- `tools/football_grade.py`: each run writes `weekNN/games/<game_id>.json` (winner right, margin/total error, floor/prediction/within-range hit with n, graded time). New `merge-status` (run on the football-results branch) sets `graded_game_ids` = every game graded so far and writes `football/results/grades_status.json`.
- `football-grade.yml`: runs `merge-status` before committing results, then pushes the status to Netlify Blobs `football/grades.json` (secret NETLIFY_TOKEN, name only; display only).
- Dashboard: new function `GET /data/grades.json`; header line "Results check: N of M finished games checked vs actual · last <time> · winners · floors reached"; each FINAL game shows "✓ checked vs actual" + a one-line result, or "results check pending". Football metrics only; nothing reads it for projections or picks.
- Tests: `tests/test_grade_merge_status.py` (4) + grade/catchup tests (20 pass); dashboard `.mjs` (11) and `.mts` tests pass; page checked in a browser (no console errors). gitleaks clean.
- Merged PR #152 (a70c1ae9). Deployed: run 49637408731, DEPLOY_ID 6b21a03d25e63d2785be61cb (rollback 6b20a5bcc8a15f7f9175cc20). Week 14 backfill: football-grade run 49637421175, 15 games graded, Blobs football/grades.json pushed. Live page: "Results check: 15 of 15 finished games checked vs actual · winners 10/15 · floors reached 95% of 740 lines", no console errors.

## Dec 14 2026, 8:15 PM ET (Claude, P0): slips built before a republish no longer get refused
- Symptom: James's MNF slip (31 legs, PIT@JAX) was refused: `unknown line_id 2026_14_PIT_JAX|live-1a22c1bc3b02_r5_post_inactives|047 (not on the current slate)`. The 7:45 PM ET post-inactives republish moved the game to `..._r7_post_inactives`, and every published line_id carries the model version, so any slip saved before it was dead.
- Fix: `dashboard/netlify/lib/slips.mjs` `rekeyStaleLegs()` (run first in `validateAgainstSlate`) re-points a leg whose `<game_id>|<model_version>|<nnn>` id is gone to the one current line of the same game with the same team, player and stat. Ambiguous, missing, other-game, game-bet and `|dist|` ids are not touched and are still refused. Model numbers still come from the server-side slate (`applySlateModel`).
- Tests: `dashboard/tests/rekey_stale_legs_test.mjs` (7 checks) + all dashboard `.mjs`/`.mts` tests pass; checked against the live slate (8 r5 PIT@JAX legs -> all r7, valid). gitleaks clean.
- Merged PR #149 (23978cbd). Deployed: dashboard-site-deploy run 49446904762, DEPLOY_ID 6b20a5bcc8a15f7f9175cc20 (rollback target 6b1b3bd57ab62cd7b2f87145); smoke checks green.
- Open item: the page still shows the old ids in a saved slip until it is re-sent (harmless now).

## Dec 14 2026, 4:05 PM ET (Claude): added docs/CLAUDE_HANDOFF.md
- New `docs/CLAUDE_HANDOFF.md`: one CLAUDE-SYNC / CLAUDE-REQ block per finished Claude task, newest first (the log `CLAUDE.md` step 4 refers to). Seeded with PR #141 and this change.
- Files: `docs/CLAUDE_HANDOFF.md` (new), `CHANGELOG.md`, `README.md`. Docs only: no tests needed, no deploy. gitleaks clean.
- Mirrored to NCB `opsshareddb.reports` (`file:football-iq/docs/CLAUDE_HANDOFF.md`).
- Open items: delete unmerged branch `claude/diag-thresholds-hang-1797184286`; manual Kalshi check for slip a3158f7b.

## 2026-12-14 ET — CTO-106: CLAUDE.md deploy-when-possible rule + GROK PROMPT handoff

## 2026-12-14 ET — CTO-106: CLAUDE.md now routes deploys to Grok CTO by default

## 2026-12-14 ET — CTO-106: added CLAUDE.md Claude offload/handoff rules

Newest first. Times are ET. Maintained by the CTO bot.






## Dec 13 2026, 1:10 PM ET (Claude): window publishes no longer hang in the write-up checker (P0)
- Symptom: the Week 14 1 PM window publish (run 49134418613) and every retry stopped after `thresholds.py` started and were killed at the 60-minute job limit. The dashboard kept the Dec 11 slate.
- Cause: `football/explain.py` `_assert_clean` (the no-betting-words check on WHY.json) did `sys.path.insert` + `import no_market_guard` on every node of the payload. In the post-inactives scratch copy there is no sibling `football-db/`, so every import failed and scanned a growing `sys.path`: work grew with nodes squared (1 game 90 s, 3 games 12 min, 9 games over 60 min). Found with a branch-only scratch test build plus `faulthandler` stack dumps (run 49143083086, nothing published).
- Fix: the guard is loaded once per process (FOOTBALL_DB, sibling `football-db/`, `/workspace/football-db`), `sys.path` is untouched, and the walk is iterative. The scratch copy now uses the real guard (stricter) instead of the fallback pattern.
- Tests: `tests/test_explain_assert_clean_perf.py` (guard loaded once, sys.path unchanged, 300k-node payload under 10 s, banned keys refused at any depth). No model or number changes.

## Dec 12 2026, 2:05 PM ET (Claude): trade bot is doorbell-only, the 3-minute cron is gone
- Notte `0446f45f` (renamed `football-trade-bot-v1`, was `-v1-shadow`) runs bot 2.6.2 (`v20261212_185546`, box-data-mirror PR #15).
- New slips start the bot through the doorbell (`slips.mts` -> `lib/trade_bot_kick.mjs`). Verified: kicked runs read and claim the slip within seconds.
- The every-3-minute schedule (~3,360 runs a week) is replaced by 5 after-game settle/status runs a week. UTC crons `45 4 ? * FRI *`, `30 0 ? * MON *`, `0 5 ? * MON *`, `0 5 ? * TUE *`, `0 14 ? * TUE *` = Thu 11:45 PM, Sun 7:30 PM, Sun midnight, Mon midnight, Tue 9 AM ET.
- Settle fix: a leg Kalshi voids (result `scalar`) blocked settlement forever. Slip `d6782e03` (Dec 4) settled on the first tick after the deploy: P&L -$0.50.
- Trade-off: if a doorbell kick fails, the slip waits for the next settle run.
- `trade_bot_kick.mjs`: comments only.

## Dec 11 2026, 5:40 PM ET (Claude, P0): refresh shrank the live slate to 3 games; full publish blocked on Kyle Pitts
- **Regression:** a `football-publish action=refresh` (run 48868002514) pushed an export holding only the 2-3 games it rebuilt, and `push_slate_netlify.py` kept only *frozen* live games missing from the export. The live slate went from 15 games to 3. Fix: `protect()` now carries every same-week live game that is missing from the export (frozen or not), with its live lines. To remove a game on purpose, set `SLATE_DROP_GAMES=<game_id,...>`.
- **Full publish blocked (run 48869435991):** GATE VERIFY PRACTICE RULE found ATL Kyle Pitts (DNP all week, no designation) published. `practice_log.csv` names him "Kyle Pitts"; the ESPN roster name is "Kyle Pitts Sr.", so `gate.py`'s exact `(team, name)` lookup never flagged him PENDING. Fix: `gate.py` matches pending names with the Jr/Sr/II/III/IV/V suffix stripped; `thresholds.py` adds suffix-free variants to its Questionable/pending/stale-hold sets; `verify.py` compares suffix-free names too.
- Tests: `tests/test_pending_name_suffix.py` (4).
- Follow-up (PR #138): the re-run full publish (run 48870989615) still failed. ESPN lists "Kyle Pitts Sr." with a game designation, so the gate correctly flags him Questionable rather than PENDING. But `verify.py`'s ESPN-designation exemption (`_ED`) compared exact names and missed it. `_ED` now matches suffix-free.

## Dec 11 2026, 4:20 PM ET (Claude, P0 follow-up): refresh verify could not import backtest/grading.py on Actions
- Injury refresh run 48864137356 rebuilt LA@SF and NYG@SEA, then `verify.py` failed `ModuleNotFoundError: grading`: verify imports `backtest/grading.py` from `<football>/backtest`, which the inputs bundle ships empty. `football-publish.yml` now overlays git `backtest/grading.py` there and fails loudly if it is missing. Second cause (PR follow-up): `refresh_changed.py` copied `backtest/*.py` behind bash-only `compgen -G`, but its commands run under `/bin/sh` (dash on Actions), so the copy never happened; it now uses a POSIX loop and fails with a clear message when `grading.py` is missing. This also blocked the corrected KC@CIN kickoff from reaching the dashboard via a refresh.

## Dec 11 2026, 3:30 PM ET (Claude, P0 before Week 14 Sunday): kickoff sync, freeze_watch overlay, grade catch-up, NCB inactives
- **KC@CIN kickoff (Week 14):** `slate.json` had Sun 4:25 PM ET; ESPN has 1:00 PM ET. Root cause: `football-publish.yml` overlaid git `football/*.py` only and never copied or applied `football-db/kickoff_overrides.json`, and `box/publish_runner.sh` re-downloads `sched.csv` from nflverse (which lags flex moves) on every full publish. Fix: committed override `2026_14_KC_CIN` 13:00; new `football/kickoff_sync.py` writes every ESPN-vs-schedule kickoff mismatch for the week into `kickoff_overrides.json` on each publish, then `apply_kickoff_overrides.py` rewrites `sched.csv` + duckdb `games`; `publish_runner.sh` re-applies the overrides after `data_refresh.py`. A failed ESPN read prints `::error::KICKOFF SYNC FAIL` (committed overrides still apply).
- **Pre-kickoff changed-game filter crashed 3x** (runs 48676989203, 48681461837, 48683675019, Thu Dec 10 7:02-7:51 PM ET): `FileNotFoundError /workspace/football/freeze_watch.json`. The overlay copied `football/*.py` but not the `freeze_watch.json` that `freeze_watch.py` opens beside itself (the inputs bundle never had it). Fix: the overlay also copies top-level `football/*.json` and `football-db/*.py`, then fails the job with `::error::` if a required config file is missing.
- **football-grade never ran for Week 14 TNF (MIN 10, NE 9):** GitHub delayed or dropped the Fri 3 AM ET cron (recent scheduled runs fired 8-14 h late). Fix: new `grade_catchup` job in `football-weekly.yml` (15-min game-day ticks, Notte backup) runs `football/grade_catchup.py`, which dispatches `football-grade` (week, games, `ncb_sync=apply`) for any ESPN-final game 4-96 h after kickoff that is not in `football-results` `summary.json` `graded_game_ids`, for the current and previous week, unless a grade run is active or started in the last 2 h. Manually dispatched `football-grade week=14 games=MIN@NE ncb_sync=apply` (run 48862888756).
- **NCB `inactives` sync failed silently** (run 48675341551: 1,334 `Unknown column 'row_key'` of 3,817 calls, green run). Port of Notte v1.1: `ncb/tables.json` `inactives` gains `ncb_drop: [row_key]`, `ncb_rename: {window: inactive_window}`, `ncb_natural_key`; `box/sync_duckdb_to_ncb.py` upserts on that natural key. `refreeze_post_inactives.sh` no longer ignores the sync exit code: it prints `FOOTBALL ALERT: NCB sync failed`, and `publish_runner.sh` pushes the slate and then exits red so the alert step fires.
- Tests: `tests/test_kickoff_sync.py`, `tests/test_grade_catchup.py`, `tests/test_sync_duckdb_ncb_inactives.py`. No model change.

## Dec 10 2026, 6:54 PM ET (Football IQ Bot, FIB-35): open sections stay open across background refreshes; accordion; "Keep sections open" toggle
- James 6:49 PM ET: "pop open stuff automatically closes randomly… needs a stay open setting and when another tab is opened it should close all other tabs… check both mobile and desktop".
- Root cause: `renderBoard()` rebuilds the whole board (`board.replaceChildren()`), and the 60 s background pulls call it: `loadStrikes()` on every pull (401 when not signed in for slips), `loadStatus()` / `loadMarketFlags()` when data changes, plus slip changes that redraw the board. Every `<details>` was recreated closed.
- Fix (`dashboard/web/app.js`): each collapsible gets a stable key (game-bets `data-gb`, gb-sec `data-gbsec`, player `data-player`, line `data-line`, market panel `data-mkt`); open keys are captured before the rebuild and restored after, and the scroll position is restored.
- Accordion (default): opening a section closes the other sections at its level (players across the board, game-bets blocks, market panels; stat lines within the same player; spread/total sections within the same game-bets). A parent is never closed by opening its child. Closing a section forgets its open children. Why write-ups are one modal (already one at a time).
- "Keep sections open" checkbox in the controls row (`dashboard/web/index.html`), persisted in localStorage `fiq_keep_sections_open`; ON = several stay open and nothing auto-closes.
- Tests: `dashboard/tests/open_state_test.mjs`; Playwright 390px touch + 1280px: on main a re-render closed open sections (reproduced); with the fix 3 forced re-renders keep them open, accordion works, Keep open keeps 3 players + 2 game-bets open and survives re-render and reload.
- UI only; no model/slate numbers. Undo: revert this PR; redeploy 6b1b2a1ad7eceaa668cc4572.

## Dec 10 2026, 6:25 PM ET (Football IQ Bot, FIB-34): QB volatility tested for game-line widths — not shipped
- James 6:20 PM ET: "add QB volatility, backtest it and deploy if it beats current". New harness `football-db/backtest/game_sd_qb_backtest.py`, report `docs/audit/GAME-SD-QB-BACKTEST.md`. QB features (pre-game only): starter's shrunk points SD in earlier starts (EB, K=8, last 16), backup/first-start (<3 starts), QB change vs last game, starter Questionable/Doubtful; both teams combined.
- Total vs current FIB-33: NLL 4.02651 vs 4.02658 (diff -0.00007, SE 0.00097, t=-0.07, 7/12 seasons better), strike Brier/log loss identical, real 2026 graded NLL 4.09385 vs 4.08835 (worse) → treated as a tie, NOT shipped (judgment call, see report).
- Margin vs flat: NLL 4.00318 vs 4.00193 (worse); winner Brier 0.22497 vs 0.22510; real 2026 winner Brier 0.18944 vs 0.18925 (worse) → NOT shipped.
- Game-line write-ups now say "QB volatility: tested, not used" with these numbers (`football/line_why.py`); `dashboard/game_sd_coef.json` records the result. Widths and probabilities unchanged.
- Undo: revert this PR and republish.

## Dec 10 2026, 6:00 PM ET (Football IQ Bot, FIB-33): per-game total width, every Kalshi strike, spreads for both teams
- Why: every game showed the same 5-row pattern (projection ±2, one league-wide 13.91 width); HOU@WAS (margin 0) had no spread rows.
- Totals: per-game SD = graded flat SD × exp(0.468·ln(total/44) + 0.0141·dome + 0.0804·[wind≥15] − 0.0473·|margin|/7) ÷ 0.9985 (`dashboard/game_bets.py::game_total_sd`, coefficients `dashboard/game_sd_coef.json`). Wind = the model's own pre-kickoff forecast from the newest WHY.json game record; roof from the schedule.
- Walk-forward backtest (`football-db/backtest/game_sd_backtest.py`, report `docs/audit/GAME-SD-BACKTEST.md`, 2,481 test games 2015-2026 + 30 real graded 2026 games): totals per-game beat flat (NLL 4.02658 vs 4.02796; strike Brier 0.21984 vs 0.21989; real 2026 NLL 4.08835 vs 4.09427) → shipped. Margin/winner per-game did NOT beat flat (NLL 4.00220 vs 4.00193; winner Brier 0.22528 vs 0.22510) → margin stays flat 13.5 (reported, not shipped). Pace tested (b=0.002), dropped. QB volatility not wired (flagged in write-ups).
- Strikes: every listed Kalshi KXNFLTOTAL / KXNFLSPREAD strike value (thresholds only, no prices; `dashboard/kalshi_game_strikes.py`, fail-soft) + a model grid (totals round(total)±10; spreads X.5 for both teams within ±10 of the margin). Totals keep whole-number thresholds N (= Over N−0.5) so line_ids and the trade bot's matching are unchanged; labels now read "Over 44.5". Underdog spread rows: team = underdog, over = underdog wins by more than s (Kalshi YES on that team's market).
- Write-ups: per-game step-by-step SD math + worked checks (`football/line_why.py`); export now copies `bets_why` onto the slate (it was built on a copy and dropped). Page: spread / total sections are their own collapsed rows with counts and width (`dashboard/web/app.js`, `style.css`).
- Means, player projections and the live trade bot are unchanged. Undo: revert this PR; redeploy site 6b1b193e43277c898be329db; republish week 14.

## Dec 10 2026, 4:40 PM ET (Football IQ Bot, FIB-32): No boxes for 2+ / 3+ TDs; collapsed players and stat lines; smaller mobile fonts
- Anytime-TD cards now show No boxes for 2+ TDs ("No, under 2 TDs" = 1 − p) and 3+ TDs, styled like the anytime No box, with the same Strong No tag (No side ≥ 65%). Selectable into slips (leg threshold 2/3, side under). `dashboard/web/app.js`, `slips.js`, `dashboard/netlify/lib/draft.mjs` (loader accepts TD threshold 1/2/3 and sets tier td_multi / td_multi_no).
- Why write-up: new section "2+ and 3+ TDs: Yes and No" with the Poisson math (`football/line_why.py`). No projection change.
- Every player and every stat line starts collapsed on every load (`<details>`); the collapsed player row shows name, team and a short summary; tapping a line opens its Yes/No boxes and why button. Mobile fonts shrunk (box titles 14px, labels 10–11px, boxes min-height 44px).
- Undo: revert this PR; redeploy the previous site deploy 6b1b0b18ebe62489ef38af1f.

## Dec 10 2026, 4:05 PM ET (Football IQ Bot, FIB-31): NCB sync job timeout 5 -> 15 minutes
- `.github/workflows/football-publish.yml` and `.github/workflows/football-metrics-r21.yml`: the `ncb_sync` job's `timeout-minutes` goes from 5 to 15. The Dec 10 3:20 PM run 48638148745 lost its NCB sync to the 5-minute cap (a re-run took about 2.7 minutes).
- Undo: revert this PR.

## Dec 10 2026, 3:30 PM ET (Football IQ Bot, FIB-31): site-deploy smoke accepts passcode-gated 401
- `dashboard-site-deploy.yml`: `/api/slips` and `/api/kalshi-strikes` are passcode-gated, so a 401 with `"code":"passcode"` counts as healthy (was marked a failure). New `confirm=SMOKE` runs only the smoke checks (no install, bundle or deploy). The deploy step now prints `ROLLBACK_TARGET <id>` read from the Netlify API before deploying (replaces the hardcoded id).
- Undo: revert this PR.

## Dec 10 2026, 3:50 PM ET (Football IQ Bot, FIB-31): anytime-TD display range (10th/90th)
- Anytime-TD full-distribution lines now carry `td_floor` / `td_ceiling` / `band: p10_p90` / `td_range` (the arithmetic). `td_prob` (the prediction) is unchanged; `floor`/`prediction`/`ceiling` stay null; no projection or grading change.
- Method (`football/td_share.py::p_range`): team points spread = model game-total SD / sqrt 2 (graded SD from the football db, else 13.7); 10th/90th percentile team points go through the model's own team-TD, pass/rush and calibration steps with the player's shares held fixed. Share and pass/rush-mix uncertainty is not recorded by the model and is flagged in the write-up.
- UI: row shows `range X%-Y%`; write-up gets a "How sure is this chance?" section with the real math (`football/line_why.py`, `dashboard/web/app.js`).
- Files: football/td_share.py, football/line_why.py, dashboard/full_dist.py, dashboard/web/app.js, tests/test_td_share.py, dashboard/tests/full_dist_test.py.
- Runs on: GHA football-publish (action=full) builds full_dist.json; dashboard-site-deploy ships app.js.
- Undo: revert this PR (td_prob and grading never depended on it).

## Dec 10 2026: dashboard-site-deploy workflow (GHA manual production site deploy)
- New `.github/workflows/dashboard-site-deploy.yml`: workflow_dispatch, requires `confirm=DEPLOY`. Runs `npm ci --omit=dev`, stamps version, proves `@netlify/blobs` is bundled in each function zip, then one `netlify deploy --prod --no-build` to site `36d4d633-e8b6-411c-a9a6-5f492192dba4` using the Actions secret `NETLIFY_TOKEN`, then smokes `/`, `/version.json`, `/data/slate.json`, `/api/slips`, `/api/kalshi-strikes`, `/api/market-flags`. No box deploys. Rollback target before this deploy: `6b1ae67671dc9573111ea1b3`.

## 2026-12-10 1:40 PM ET: FIB-8 Kalshi strike picker fetches series in parallel (Grok Bot)
- What: `strikesForGames` in `dashboard/netlify/lib/kalshi_strikes.mjs` fetches the 10 stat series with `Promise.all` instead of one after another. Pagination inside one series is still serial (cursor). No change to strikes, cache, or betting data.
- Why: CTO nit 5 in FIB-8 (James approved Dec 10 2026 1:09 PM ET): a cache miss made 10 serial Kalshi calls. PR only, no deploy.
- Files: `dashboard/netlify/lib/kalshi_strikes.mjs`, `dashboard/tests/kalshi_strikes_test.mjs`, `CHANGELOG.md`, `docs/KNOWLEDGE_TRANSFER.md`.
- Tests: `TZ=UTC node dashboard/tests/kalshi_strikes_test.mjs` 97/97. Under a non-UTC TZ one pre-existing test ("a UTC parse of the wall clock is already past kickoff + 4.5h") fails on main too.
- Site id: gameday-report sources already use Tea Daddy `36d4d633-e8b6-411c-a9a6-5f492192dba4` on main (PR #79), so no change here.
## 2026-12-05 4:30 PM ET: Fix G, football-factor layer on every displayed line, info-only for new lines (PR pending)
- What: the r21 refit covers every displayed player (HB label bug fixed: Chase Brown and Samaje Perine had no state row). The full-distribution lines get a factor record and write-up section. Lines outside the fit set show their factors marked "NOT applied".
- Why: James, Dec 5 (Chase Brown rush att "not attached"). Walk-forward on the added rows showed no clear gain (rush att +0.59%, rush yds +0.69%, rush+rec +1.22% MAE; rec yds -0.21%), so numbers do not move.
- Files: backtest/r21/r21_bt.py, football/metric_layer.py, football/thresholds.py, football/explain.py, dashboard/full_dist.py, football/rules/flags_override.json (dist_lines true, dist_apply false), .github/workflows/football-metrics-r21.yml (wide input, Wayback step cap), tests/test_fix_g_factor_layer.py, backtest/FIX_G_FACTOR_LAYER_20261205.md.
- Undo: set metric_layer.dist_lines false (write-ups only), or revert the commit.
## 2026-12-05 PM ET: Game-day automatic starting-QB swap and QB-change rebuild trigger (PR for CTO review, not merged or deployed)
- What: when the official inactives or the ESPN game-roster starter flag change who starts at QB, the post-inactives window now **rewrites the QB itself and rebuilds that whole game** instead of blocking. New `football/notes_lib.py` (hand notes + `notes/week<N>_auto.json`, newer per-team stamp wins), `football/qb_reconfirm.py` (decision table: flag matches -> OK; flag names a different non-inactive QB -> swap; no flag and projected QB inactive -> next healthy QB on the ESPN depth chart that is on the game roster, Questionable stays eligible; fail loudly only for flagged-starter-also-inactive, two flagged starters, no healthy QB, or a needed depth chart that cannot be fetched), `football/changed_games.py` (a changed starting QB is now a window rebuild reason next to inactive-list changes and weather; fingerprint `qb` is stored on window writes), `football/gen.py` + `football/stale_qb_check.py` (read merged notes; `STARTER CHANGED` driver), `football/postinactives.py` (passes `--file` to the re-confirm, copies `week<N>_auto.json` back and to `post_inactives/<window>/QB_AUTO.json`), `football/line_why.py` + `football/explain.py` (every line and game write-up for a game with a swapped QB opens with a `## Starter change` section).
- Why: James, Dec 5 2026 3:16 PM ET: "If a player is inactive and it will drastically change the outcome like a QB then yes this should be re written and evaluated that's obvious." Purdy (SF, questionable, personal) was the live case; the old behavior blocked the SF@NYG rebuild until someone hand-edited `week13.json`.
- Rebuild rule (unchanged principle): a game is re-run only when its official inactive list actually changed, its weather crossed a threshold, the transaction picture changed, or its starting QB changed; identical inputs exit 3 with nothing rebuilt. Kicked-off games stay locked.
- Not changed: no projection formula, no weights, no betting or money-flow data in any path. The hand-written `week<N>.json` is never overwritten by a swap.
- Tests: new `tests/test_qb_auto_swap.py` (Purdy inactive -> Mac Jones; Purdy and Jones inactive -> Rourke; flag names a different QB; conflicting sources; no healthy QB; depth chart down; no-change cases; swap persistence, swap-back, precedence; rebuild triggers; write-up note); `tests/test_qb_reconfirm.py` conflict test rewritten for the swap; `tests/test_r19_review.py` copy-back count 3 -> 5.
- Runs on: GHA `football-publish` window runs (and the Notte backup trigger that dispatches them). Nothing runs on the Grok box.
- Undo: revert the commit. An existing `week<N>_auto.json` is ignored by older code.

## 2026-12-05 3:30 PM ET: Notte backup trigger for football-weekly (CTO)
- What: new Notte function `football-weekly-backup` (`23232003-84bb-4edb-b28e-b2ec33e2a71d`, v20261205_200443) with two schedules (`10/15 12-23 ? * THU,FRI,SAT,SUN,MON *` id `23232003-...`, `10/15 0-1 ? * FRI,SAT,SUN,MON,TUE *` id `ffd3122b-f7dd-4d79-ad27-a155749b60f1`, mode=auto). It dispatches `football-weekly.yml` (`slot=injury|final`, or `slot=window publish_window=<w>`) only when GitHub did not run that Saturday slot or game-day tick. Dedupe in NCB `load_log` `tbl=notte:weekly-backup`.
- Why: Sat Dec 5 2026 GitHub ran none of the daytime football-weekly schedules (10 AM, 2 PM, the */15 ticks) while football-db and football-grade fired. James approved the backup 2:56 PM ET.
- Files: `code/notte/_src/football-weekly-backup.py`, `code/notte/football-weekly-backup/{main.py,VERSION.txt,schedule.json}`, `code/notte/FUNCTION-IDS.json`, `code/notte/README.md`, `tests/test_weekly_backup.py`, `docs/KNOWLEDGE_TRANSFER.md`, `README.md`.
- Tests: offline 6/6 (plus test_weekly_schedule + test_publish_dispatch 19/19); live dry from the box and from Notte (run `696f2e6d-476c-4258-9359-86dadae34423`): Sat 2 PM final -> would dispatch (dropped), 2:45 PM tick -> fired (run 47561950977). No real dispatch was made in testing.
- Runs on: Notte (no box, no new GitHub workflow). No model logic changed.
- Undo: `python3 tools/notte_call.py schedule-del 23232003-84bb-4edb-b28e-b2ec33e2a71d <schedule_id>` for both schedule ids (or re-add them with mode=dry). Do not delete the function.

## 2026-12-05 3:00 PM ET: Deploy record for PR #90
- Production deploy `6b146bb4a07680520003ec65` = main `2df0b28` (one deploy, no retries). Rollback target: `6b145bed1b626ef65a216ad1` (PR #88). Chain behind it: `6b12f2d1d63901b1951435ac`, `6b124546568ea0bbecd0ff7a`, `6b123aaa20ad7954feaac776`.
- Review: reviewed head `b389d81`. Same inputs, main vs PR: 0 numeric differences (outputs byte-identical apart from new write-up fields). Merged slate with write-ups measured at about 3.5 MB (limit 6 MB), growth about 0.2 MB per extra game. pytest 422, why_coverage 137/137, gitleaks 0. `kalshi_strikes_test` 1 of 95 fails the same on main.
- Smoke: `/` 200, `/version.json` 2df0b28, `/data/slate.json` 200, `/api/market-flags` 200, `/api/slips`, `/api/slip-draft`, `/api/kalshi-strikes` 401 without passcode. The slate on the page still has the old write-ups until the next `football-publish` run carries the new ones.

## 2026-12-05 3:00 PM ET: One "Why these numbers" per stat line, with the arithmetic and a math check (PR #90, merged as `2df0b28`, deployed to production)
- What: James said the player-level write-up did not explain a block (Dylan Sampson, Anytime TD: "why and how did we get 87% for a NO TD?") and asked us to explain our math. Every line on the dashboard now has its own "Why these numbers" button (published lines, full-distribution lines, anytime TD, game winner / margin / total). Anytime TD explains Yes, No = 100% - Yes, the Strong No label (No side >= 65%, no Strong Yes exists) and the steps behind the chance (team points, field goals, 6.95 points per TD, pass/rush split, his yardage and red-zone shares, Poisson 1 - e^(-expected TDs)). Yardage and count lines show the model's own chain with each adjustment's number and the running total, then the football-factor multiplier unrounded, rounding, and the 10th/90th range recomputed. A reconciliation check recomputes each chain: lines that do not add up are flagged "math doesn't add up yet", lines with a step that has no number are flagged "some steps missing"; both are listed in `docs/audit/WRITEUP-AUDIT-w13.md`.
- Why: James's questions of Dec 5 2026 (1:46 PM to 1:50 PM ET): one write-up per stat line, 100% coverage, real math, flawed analysis surfaced fast.
- Files: `football/line_why.py`, `football/reconcile.py` (new), `football/explain.py`, `football/user_stats.py` (records `US['etd_why']`, no number changes), `dashboard/full_dist.py` (carries write-ups for full-distribution lines), `dashboard/web/{app.js,style.css}`, `tools/audit_writeups.py`, `tests/{test_reconcile.py,test_line_why.py,fixtures/week_math}`, `dashboard/tests/why_coverage_test.mjs`, `docs/PLAIN-WRITEUPS.md`, `docs/audit/`, KT doc.
- Where it runs: the page change needs a Netlify site deploy that James and the CTO approve (a branch preview exists, production untouched). The rich write-ups (arithmetic chain, TD steps, full-distribution lines) reach the slate with the next scheduled `football-publish` pull or inactives window; until then the page builds a plain fallback for every line from its own numbers and says its step-by-step record is not attached. No manual publish was run. Nothing runs on the Grok box beyond local tests.
- Size: `full_dist.json` grows by about 1.2 MB (a write-up per full-distribution line). The merged slate was 2.4 MB live; expect about 4 to 4.5 MB against the 6 MB function limit. Trim the shared TD paragraph first if it gets close.
- Not changed: no projection, floor, ceiling, TD chance, probability curve, slip or trade-bot path. Model fixes found by the audit are listed in the audit report and are separate PRs.
- Undo: revert the commit. Stored slates keep the old text until the next publish.

## 2026-12-05: Fix A, anytime-TD share model v2 (PR pending; not live until James approves)
- `football/td_share.py` (new) and `football/user_stats.py`: refit TD share weights plus position-aware calibration (walk-forward 2019-2026). Kill switch: `FIQ_TD_SHARE=v1`.
- Backtest: `backtest/FIX_A_TD_SHARE_20261205.md`. Log loss .5049 to .4959 and Brier .1623 to .1609, better in 7 of 7 test seasons. Harness: `backtest/fix_a_20261205/`.
- Week 13 preview page: `dashboard/web/fixes/td-share-v2-w13.html`. Test: `tests/test_td_share.py`.
## 2026-12-05: Fix C, full-distribution lines use the 10th/90th band (PR pending); Fix B backtest (hold)
- `dashboard/full_dist.py`: `band_p10_p90()` widens VOLUME_ALL's 20th/80th band to the 10th/90th that published lines use. Lines carry `band: p10_p90`; predictions are unchanged. Doc: `docs/FIX_C_DIST_BAND.md`.
- Fix B (published floor coverage) walk-forward on graded weeks 8-11: floor coverage .826 to .887 with widening, but only 2 test weeks. HOLD; see `backtest/FIX_B_BAND_20261205.md`.
## 2026-12-05: Fixes D, E, F (PR pending)
- Merged with main after PR #90: `football/reconcile.py` now reads the newly printed factors (rush yds script/lead-cut/circadian x-factors; the 3.3 pull "A -> B"), so the per-line math check shows them as steps. Week-11 rebuild (650 volume rows): "no printed number" gaps on rush yds 59 -> 10, pass yds 16 -> 3; math breaks 4 -> 3 (one rush+rec break fixed by E); no new breaks. When the pull does not line up with the chain (IQ+3.3 stacked cap), it stays an inferred step, never a false break.
- D: every modifier prints its number (rush yds script x0.97/x1.03, pass yds floor-band pull size, weather -5% yards / -1 point, check-down +10%). Text only.
- E: rush+rec median = rush median + rec median, with the band shifted (was rush + 0.85 x rec). Evidence: nflverse RB 2023-25 and graded 2026 weeks 8-11.
- F: USER_STATS.md header relabelled. The cells are legacy conservative numbers, not the dashboard prediction. Doc: `docs/FIX_DEF_20261205.md`.

## 2026-12-05 12:24 PM ET: Default stake on queued slips is $0.50 (extends PR #88, not yet deployed)
- What: new queued slips (created on the page or by the loader) now default to a **$0.50** stake, matching James's usual exact-stake $0.50 combos. The page's stake chips start at $0.50 ($0.50 / $5 / $10 / $25, or type any amount). Other defaults are unchanged (paper, combo, auto "Slip N"). Existing test fixtures that pass an explicit $10 are unchanged. The preview store's three Week 13 paper slips were set to $0.50; the old migrated "Slip 1" and the Sent test slip were cleared from the preview store only.
- Why: follow-up on PR #88 so a new slip is ready to send at James's usual $0.50 without editing the stake first.
- Files: `dashboard/netlify/lib/draft.mjs` (`DEFAULT_STAKE`), `dashboard/web/slips.js`, `dashboard/scripts/load_queued_slip.mjs`, `dashboard/tests/slip_draft_test.mts`, `docs/QUEUED-SLIP.md`, KT doc, CHANGELOG.
- Where it runs: Netlify (Tea Daddy) only after a site deploy that James and the CTO approve; the branch-deploy preview (`queued-slip-preview`) is updated, production untouched.
- Undo: revert the commit. Already-saved slips keep whatever stake they were given.

## 2026-12-05 12:18 PM ET: Multiple queued slips (extends PR #88, not yet deployed)
- What: the Queued slip is now a **list of slips**. Each has a name (auto "Slip 1, 2…", editable), its own legs, Combo/Singles, Paper/Live, stake and note; they are created, renamed, copied and deleted on the page and saved server-side (Blobs `slip-draft/book`, one document, per-slip revisions) so phone and desktop share them. A pick tap goes to the slip marked **Adding here** (also an "Adding picks to" selector above the board); pick buttons show which slips already hold them; a leg can be moved or copied to another slip. The slips panel is compact (about 12-13 px type, one tight row per leg: player/team, stat, line, side, model chance, game and kickoff), each slip folds to a summary row (name, legs, combined model chance, paper/live, status), and legs on finished games, without a model chance, or on an unsure role are flagged and block Send until removed. Send is per slip through the unchanged `/api/slips` (one `slip_id` per slip, per-slip double-submit guard); a sent slip moves to a read-only **Sent** section with its time and the bot's status. The bot loader takes a slip name or id, several slips per spec, `--show` lists all, `--delete NAME`. The old single draft (`current`) is migrated into "Slip 1" and left untouched. Stale saves are merged (this device's own changes replayed on the newer copy) instead of overwritten. Still no prices anywhere, paper by default, previews use `-preview` stores and never kick the bot.
- Why: James, Dec 5 2026 11:57 AM ET: "I want multiple slips queued up so we may need a way to view the slips and data better and easier. Maybe use smaller font."
- Files: `dashboard/web/slips.js` (new), `dashboard/web/{app.js,index.html,style.css}`, `dashboard/netlify/functions/slip_draft.mts`, `dashboard/netlify/lib/draft.mjs`, `dashboard/scripts/load_queued_slip.mjs`, `dashboard/tests/{slip_draft_test.mts,queued_slip_ui.py,game_status_test.mjs,market_flags_test.mts,ui_sweep.py}`, `docs/QUEUED-SLIP.md`, KT doc, READMEs.
- Where it runs: Netlify (Tea Daddy site) only after a site deploy that James and the CTO approve; a branch-deploy preview (`queued-slip-preview`) exists for review, production untouched. No Notte or GitHub Actions change, no new schedule.
- Undo: revert the PR (and restore the previous Netlify deploy if it was deployed). `slip-draft/book` is inert without the new page code; `current` is never modified.

## 2026-12-05 12:15 PM ET: Queued slip on the dashboard (PR, not yet deployed)
- What: the dashboard slip is now a **Queued slip** saved server-side (Netlify Blobs `slip-draft/current`), shared by phone and desktop, and loadable by a bot (`dashboard/scripts/load_queued_slip.mjs`, or `POST /api/slip-draft/load`). He adds/removes legs from any line, then presses Send. Send first takes one `slip_id` from the server (`claim`), so a second tap or a second device re-sends the same slip; the unchanged `/api/slips` intake and instant trade-bot trigger then process it once. After Send the legs clear and the panel shows what was last sent. Previews write to `-preview` stores and never kick the bot.
- Why: James, Dec 5 2026 11:31 AM ET: "Can we queue a slip on the dashboard so I can just remove or add things and submit?"
- Files: `dashboard/netlify/functions/slip_draft.mts`, `dashboard/netlify/lib/draft.mjs`, `dashboard/netlify/lib/env_guard.mjs`, `dashboard/netlify/functions/slips.mts` (preview store names + skip the kick on previews only; production unchanged), `dashboard/netlify/lib/slips.mjs` (export `allSlateLines`), `dashboard/web/{app.js,index.html,style.css}`, `dashboard/scripts/load_queued_slip.mjs`, `dashboard/tests/{slip_draft_test.mts,queued_slip_harness.mts,queued_slip_ui.py}`, `docs/QUEUED-SLIP.md`, docs.
- Where it runs: Netlify (Tea Daddy site) only after a site deploy that James and the CTO approve. No Notte or GitHub Actions change, no new schedule. Nothing runs on the Grok box except the on-demand loader script.
- Undo: revert the PR (and restore the previous Netlify deploy if it was deployed). The `slip-draft` blob is inert without the new page code.

## 2026-12-04 8:15 PM ET: Refresh scratch fix, Saturday pulls, Week 13 windows
- What: (1) `football/refresh_changed.py` now copies `audit_bak/old` into its scratch folder after the tar (same idea as `postinactives.py`), so `slate.py` can read `audit_bak/old/SLATE_SUMMARY.md`. Optional `backtest/*.py` is copied only when those files exist. This is the crash that failed injury-refresh run 47458044120 and would have broken the Wed/Thu/Fri 5:30 PM ET and Saturday refreshes. (2) Saturday injury/roster/news refreshes at 10:00 AM ET and 6:00 PM ET (EST and EDT crons) on `football-weekly.yml`, changed pre-kickoff games only. The existing Saturday 2:00 PM ET final refresh (designations + weather) is unchanged. (3) The weekly schedule now starts at Week 13 of 2026 (was Week 14), so this Saturday (Dec 5) and the Week 13 Sunday/Monday post-inactives windows run on GitHub Actions. Those windows already poll every 15 minutes from about 90 minutes out until kickoff, pull a fresh weather.gov hourly forecast, block and alert if an outdoor forecast is missing, and leave frozen or kicked-off games alone unless official inactives or game-time weather change before kickoff.
- Why: James, Dec 4 2026 8:06–8:07 PM ET: fix the refresh bug, add Saturday data pulls, and make sure the inactives + weather rebuild is on for Week 13, not only Week 14+.
- Files: `football/refresh_changed.py`, `football/weekly_schedule.py`, `.github/workflows/football-weekly.yml`, `tests/test_changed_games.py`, `tests/test_weekly_schedule.py`, docs.
- Where it runs: GitHub Actions `football-weekly.yml` (schedule) → `football-publish.yml`. No Netlify deploy and no Notte schedule change. The Notte `football-publish-dispatch` game-day schedules stay enabled; they still only dispatch when a window is 75–100 minutes from kickoff. GitHub weekly keeps polling until kickoff.
- Undo: revert the PR commit. `START_WEEK` goes back to 14 and the Saturday 10 AM / 6 PM crons go away; Week 13 Sunday/Monday windows would again depend only on the Notte 75–100 minute dispatch.

## 2026-12-04 12:40 PM ET: PR #86 data-gap fixes (CTO review and merge)
- What: (1) one Wayback backfill of the two free football pages (ESPN trench "Through Week N"; Sharp personnel and coverage) inside the football-metrics-r21 refit job, which lets 12 trench/Sharp features clear the 160-row coverage gate; (2) `opp_rush5` from this season's FTN `n_pass_rushers` (walk-forward, shrunk, blended with the 2025 prior; Cover 3 / Cover 4 stay on the prior); (3) `ol_out` for the upcoming week from the current Out/Doubtful report plus ESPN suspensions; (4) a third pre-kickoff rebuild trigger on the `_rN_post_inactives` path (a football suspension / availability move in `transactions.json`). A kicked-off game stays locked.
- Why: James approved the data-gap fixes in Football IQ chat, Dec 4 2026 12:25 PM ET.
- Review: walk-forward only (a snapshot is read only for weeks strictly after its `asof_week`; Sharp week comes from the page's updated date, never the archive capture date), football-only URLs, no hit-rate gate, refit keeps `contents: read` and no secrets, the backfill step has no write token. 352 Python tests pass, gitleaks 0.
- Files: `football/wayback_backfill.py`, `football/free_sources.py`, `football/injury_report.py`, `football/transaction_picture.py`, `football/changed_games.py`, `football/freeze_watch.py`, `football/postinactives.py`, `backtest/r21/r21_bt.py`, `football/metric_layer.py`, `.github/workflows/football-metrics-r21.yml`, tests, docs.
- CTO review fixes on the branch: 1 s spacing between Wayback requests (`MIN_INTERVAL_S`); `tests/test_r19_review.py` guard now allows the optional `transactions.json` copy; `tests/test_market_flags_isolation.py` allowlist now includes `CHANGELOG.md` and `docs/KNOWLEDGE_TRANSFER.md` (the docs-only PR #85 had tripped it on main).
- Where it runs: GitHub Actions only (refit job, then publish/window jobs). No Netlify deploy and no Notte change. Picked up by the next scheduled `football-metrics-r21` refit and the next `football-publish` window run.
- Undo: `git revert -m 1 <merge sha>`; the backfill step is `continue-on-error`, so removing it from the workflow only returns those features to 0.

## 2026-12-04 12:05 PM ET: PR #84 plain-English write-ups (CTO review and deploy)
- What: "Why these numbers" window now reads in plain football words, with a "What's not final yet" section and a published-vs-model margin explanation. The old engineering text is kept as `render_game_tech()` / `render_player_tech()` and sent as `why.tech`, shown behind a collapsed "Technical details" control.
- Why: James asked for plain-English write-ups (approved Dec 4 2026 10:22 AM ET: "Yes, CTO review then deploy").
- Files: `football/explain.py`, `football/plain_words.py`, `dashboard/web/app.js`, `dashboard/web/style.css`, tests and fixtures, `docs/PLAIN-WRITEUPS.md`, `docs/samples/`.
- Review: wording and display only. No change to the trade bot, Kalshi, slip submission, scoring or data. 345 Python tests pass, gitleaks 0, JS tests unchanged (the 1 kalshi_strikes failure is pre-existing on main).
- Where it runs: merge `1172db8`; Netlify production deploy `6b12f2d1d63901b1951435ac` (Tea Daddy). New text appears in the slate after the next `football-publish.yml` run.
- Undo: restore Netlify deploy `6b124546568ea0bbecd0ff7a`; `git revert -m 1 1172db8`.

## 2026-12-03 11:45 PM ET: PR #83 market activity panel (display only)
- What: Linemate prediction-market labels (5 lists) as a "Market activity" panel; `GET /api/market-flags`; Notte function `football-market-flags` (`0e06099c-d3e2-4470-96b6-69d925707814`, v20261204_044524, 3 schedules enabled).
- Files: `code/notte/football-market-flags/`, `dashboard/netlify/functions/market_flags.mts`, `dashboard/netlify/lib/market_flags.mjs`, `dashboard/web/app.js`, `docs/MARKET-FLAGS.md`, isolation tests.
- Where it runs: merge `a0aac0c`; Netlify deploy `6b124546568ea0bbecd0ff7a`; Notte function above.
- Undo: restore deploy `6b123aaa20ad7954feaac776`; delete the 3 Notte schedules (`notte_call.py schedule-del`).
