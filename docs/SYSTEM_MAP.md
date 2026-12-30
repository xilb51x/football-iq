# Football IQ system map (start here)

Written Dec 16 2026, 4:30 AM ET by Claude. This is the one-page map for any AI or person taking over: where every piece lives,
what runs when, and where the data is backed up. Secret **names** only, never values. Details: `docs/KNOWLEDGE_TRANSFER.md`
(runbooks), `CHANGELOG.md` (newest first), `docs/CLAUDE_HANDOFF.md` (Claude -> Grok CTO log), `CLAUDE.md` (Claude's rules).

## 1. Owner rules (short)
- Football data only in projections, backtests and grading. No betting lines or odds. Kalshi is used only for which strikes are listed (execution).
- No hit-rate gates. Floors and ceilings are the model's own 10th / 90th percentiles (`football/model_range.py`).
- Every model change needs a walk-forward backtest on GitHub Actions (no look-ahead) and must beat the current model.
- Never push to `main` directly: branch -> PR -> tests + gitleaks -> merge. Deploy the dashboard only with `dashboard-site-deploy.yml`
  (`confirm=DEPLOY`), one verified deploy, no back-to-back retries.
- Never print or commit secrets.

## 2. Code (repo `xilb51x/football-iq`, branch `main`)
| Area | Where |
|---|---|
| Weekly projection build (publish) | `football/run.sh` -> `gate.py`, `gen.py`, `volume.py`, `user_stats.py`, `thresholds.py`, `slate.py` |
| Floors / ceilings | `football/model_range.py` (rec yds small-sample t correction, R22) |
| Learned model (R23, LIVE Dec 16) | `football/r23_model.py` (rush att, rush yds, receptions, rec yds, rush+rec yds) |
| Metric layer (R21) | `football/metric_layer.py` + `backtest/r21/r21_bt.py` |
| Flags / off switches | `football/rules/flags_override.json` (`r23`, `metric_layer`, `rec_yds_player_floor`) |
| Post-game grading | `tools/football_grade.py` |
| Playoff stakes per team per week (Dec 28 2026) | `football/playoff_stakes.py` 1.0 (locked / clinched / must_win / alive / out, coin-flip simulation of the rest of the season from final scores); the slate export puts it on `games[].stakes`; Quick slips rules in `autoslip.js` 2.2; evidence `backtest/LATE_SEASON_FACTORS_20261228.md` |
| Dashboard page | `dashboard/web/` (`app.js`, `slips.js`, `autoslip.js` = Quick slips, `kalshi_combo.js` = Kalshi combo check) |
| Dashboard server functions | `dashboard/netlify/functions/*.mts` (slate, grades, kalshi_strikes, market_flags, slip_draft, slips, game_status) |
| NoCodeBackend client / sync / backup | `ncb/client.py`, `ncb/sync_stage2_metrics.py`, `box/sync_duckdb_to_ncb.py`, `ncb/backup.py` |
| Backtests | `backtest/r20`, `r21`, `r22` (range t correction), `r23` (learned model). Results are in `backtest/r2x/*RESULTS*.md` |
| Tests | `tests/` (pytest), `dashboard/tests/` (`node *.mjs`, `node --experimental-strip-types *.mts`; skip `queued_slip_harness.mts`, which is a server) |

## 3. Where the data lives (every store, and its backup)
| Store | What | Written by | Backup |
|---|---|---|---|
| NCB `778050_footballdb` | games, game_script, inactives, injuries, load_log, prediction_grades, predictions_frozen, predictions_frozen_lines, coaches, referee_history, source_snapshots | football-db / grade / metrics workflows (secrets `NCB_FOOTBALL_KEY`, `NCB_FOOTBALL_INSTANCE`) | **`ncb-backup` branch**, weekly (Wed 4:23 AM ET) via `.github/workflows/ncb-backup.yml` (`ncb/backup.py`, secret columns dropped) |
| NCB `778050_opsshareddb` | `reports` table: docs mirrored as `file:football-iq/<path>` (Grok CTO keeps it in sync) | Grok CTO | The source docs are in this repo |
| Other NCB DBs on the account | comcdb, appsumo_watch(_1), parlaydb, opscoredb, ciodb, cfodb, bettingdb, coodb, psadb, islamicdb, tradingdb | Other projects | Not backed up from this repo: no keys here. See the open items |
| Release `football-state-latest` | `state.tar.zst` (~424 MB): cloud-owned `football.duckdb`, betting-db, scheduler state | `football-db.yml` (one concurrency group) | It is itself the GitHub backup |
| Release `football-inputs-latest` | `football-inputs.tar.gz` (~650 MB): the publish input bundle | `box/build_inputs_bundle.sh --upload` | GitHub release |
| Release `betting-seed` | `betting-db.tar.gz` | One-time seed | GitHub release |
| Branch `football-metrics` | `metric_state.json` (R21), `r23_state.json` (R23 predictions for the upcoming week), R21 results | `football-metrics-r21.yml`, `football-r23-refit.yml` | Git history |
| Branch `football-results` | `football/results/weekNN/` grades, `games/<id>.json`, `grades_status.json` | `football-grade.yml` | Git history |
| Branch `ncb-backup` | NCB football tables (gzipped JSON) + MANIFEST.json | `ncb-backup.yml` | Git history |
| Netlify Blobs (site `football-iq-dash`) | slate, `football/grades.json`, slip drafts, kalshi-strikes cache | publish / grade workflows (`NETLIFY_TOKEN`), functions | Rebuilt from the workflows above |

## 4. Live site
- Site `football-iq-dash.netlify.app`, Netlify site id `36d4d633-e8b6-411c-a9a6-5f492192dba4`.
- Deploy with `gh api -X POST repos/xilb51x/football-iq/actions/workflows/dashboard-site-deploy.yml/dispatches -f ref=main -f inputs[confirm]=DEPLOY` (secret `NETLIFY_SITE_DEPLOY_TOKEN`).
- Latest deploy: `6b220bf624d10b9a8b4c5b71` (Dec 16, PR #157), rollback `6b21fe05a60c032810b64ab4`.

## 5. Scheduled jobs (GitHub Actions; scheduled runs often start hours late)
| Workflow | When (ET) | Does |
|---|---|---|
| `football-weekly.yml` | Tue 8 AM; Wed-Fri 5:30 PM; Sat 10/2/6; game-day every 15 min | Publish windows, freeze/inactives, grade catch-up |
| `football-publish.yml` | Dispatched by weekly | Builds the slate -> Netlify Blobs + NCB |
| `football-grade.yml` | Daily ~3 AM after game days, plus Tue/Wed retries | Grades predictions vs box scores -> football-results, NCB, Blobs |
| `football-db.yml` | Nightly + game-day windows | DuckDB cycle -> `football-state-latest`, NCB sync |
| `football-metrics-r21.yml` | Tue/Thu/Sun 6 AM | R21 metric-layer refit -> football-metrics |
| `football-r23-refit.yml` | Tue/Wed/Thu/Sat 8:17 AM, Sun 7:17 AM | R23 learned-model refit -> `r23_state.json` |
| `ncb-backup.yml` | Wed 4:23 AM | NCB football tables -> ncb-backup branch |
| `notte-usage-check.yml` | Daily 8:30 AM | Notte usage alert (`NOTTE_API_KEY`) |
| `dashboard-site-deploy.yml` | Manual only | Dashboard deploy |

## 6. Outside data sources (football only)
- nflverse releases: play-by-play, snap counts, players, NGS, FTN, PFR, depth charts.
- nfldata `games.csv`: schedule, roof, temp, wind, referee, QBs.
- weather.gov hourly, with Open-Meteo / met.no for games abroad.
- NFL.com and ESPN injuries.
- ESPN trench win rates and Sharp Football snapshots (via the Wayback Machine).
- Kalshi public API `api.elections.kalshi.com/trade-api/v2`: listed strikes only, no prices into the model.
- Linemate market flags: warning labels only.
- Notte (browser automation).
- Gap: no free routes-run data, and the nflverse 2026 participation file returns 404.

## 7. Current model state (Dec 16 2026)
- **R23 learned model, LIVE:** rush att, rush yds, receptions, rec yds and rush+rec yds come from `r23_state.json` when its week matches `week.json`.
  - Ratio guard: 0.5-1.8x the old prediction.
  - Players with no R23 row keep the old path (volume.py x R21 metric layer).
  - Backtest: MAE 2.2-4.6% better than plain averages on those stats (`backtest/r23/R23_RESULTS.md`).
- **Old path:** pass att, completions, pass yds, TDs, INTs, team points.
- **Ranges:** rec yds use the small-sample t multiplier (R22). The other stats use z = 1.2816.
- **Quick slips (v1.4):** High / Medium / Low / stacks, Kalshi-listed strikes only (including 1+/2+/3+ `anytime TD` Yes & No from `KXNFLTD`); best of Yes or No per line; at most one leg per player per stat category (multiple categories per player allowed, no 3-per-game or combined-chance cutoff); `kalshi_combo.js` v1.1 drops legs Kalshi refuses (duplicated_legs / conflicting_leg_outcomes / same-player-same-category) and blocks Send on such combos.
- **Write-up math (Dec 18 2026, P0 PR):** every published line's "Why these numbers" chain ends at its published number. `thresholds.py` writes `LINE_MATH.json`; `explain.py` / `reconcile.py` read it. Audit: `tools/writeup_math_count.py` + `football-writeup-audit.yml` (fresh Week 15 build: 0 of 705 fail).
- **QB check (Dec 18 2026):** `stale_qb_check.py` v2.0 checks STALE / DRIFT flags against ESPN; a real conflict fails the run. `qb_notes_auto.py` v2.0 fills a note when the projected QB is Out / Doubtful / IR.
- **Roster gate (Dec 18 2026, P1 PR):** `gate.py` prints one `GATE REMOVED team name [reason group]` line per removed player and writes `gate_removed.csv` + `GATE_LOG.md` into `<build>/audit/` (moved Dec 18 2026; a root copy fails verify.py) of the build folder (`gate_reasons.py` v1.1). An injured-reserve move a day or more old no longer removes a player that ESPN and nflverse both list active (flag `ir_return_resolve`). Audit: `tools/gate_audit.py`.
- **Dashboard holds (Dec 18 2026, P1 PR):** `dashboard/full_dist.py` gives no projection and no anytime-TD price to players the published build held (Questionable, Doubtful, Out, no practice, unconfirmed role); they are listed under `held`.
- **Freeze snapshot (Dec 18 2026, P1 PR):** `football-db/predict.py` stores each game's full published line set, every anytime-TD price and the WHY / LINE_MATH records in DuckDB table `predictions_frozen_snapshot` (not synced to NCB yet).
- **NCB sync (Dec 18 2026):** `box/sync_duckdb_to_ncb.py` v2.0 cuts text to each column's VARCHAR limit and logs the cut.

- **Game script (Dec 29 2026, autoslip 2.4):** `scriptSide(game, team, stat)` = the side the script calls for (favorite 6+: QB pass att No; underdog 6+: rush att / rush yds No; underdog 3+: QB pass att Yes); `scriptKeep` drops the other side and every pass TD Yes. `autoEdge` builds the "Script edge" Quick slips (2 legs from different games, strike = lowest listed above the projection, up to 10 slips). Test `dashboard/tests/game_script_test.mjs`.
- **Slip caps (Dec 29 2026, autoslip 2.3):** High chance slips at most 4 legs (`AUTO_MAX_LEGS`); one exact leg on at most 2 slips (`AUTO_LEG_REUSE`, counted by `autoUsedLegs` over sent-not-refused and open Quick slips; a re-pick counts sent slips only). Test `dashboard/tests/slip_caps_test.mjs`.
- **Playoff stakes (Dec 28 2026, autoslip 2.2, export 2026.12.28-stakes1, app.js 1.6):** Quick slips leave out every leg on a team whose playoff seed is settled ("locked"), Yes (over) legs on clinched teams in week 18, and No (under) legs at 55%+ on must-win teams; eliminated teams have no rule. No projection change (a stakes multiplier on the center failed the keep rule on 2026 weeks 5-16). Off: `FIQ_PLAYOFF_STAKES=0` in the export.

## 8. Open items
1. Confirm the week 15 TNF publish log shows `R23 learned model: ON` with its applied / no-row / refused counts.
2. After week 15 grades: compare R23 lines (MEDS tag `R23`) vs the old path. Turn R23 off if it is worse.
3. Scheduled refits start 11-17 h late. A refit that misses a week turns that layer off for the week (fail-safe, but it loses the gain).
4. Other NCB databases (bettingdb, parlaydb, ...) need their own keys to be backed up; that is a Grok CTO decision.
5. Slip a3158f7b needs a manual Kalshi check.
6. No free routes-run data source exists yet. Any paid source needs James's OK.
7. P2 (Dec 18 2026, its own PR): team lines and game props in slate.json and on the dashboard; `tools/feed_check.py` for 2026 feeds; registry feed labels. Open: 2026 participation is prior-only until nflverse publishes it after the season; half/quarter leader props are not modeled; the R21 backtest shows the factor layer above its trailing-average stand-in on pass att, completions, pass yds, rush att and rush yds (runs 50352946842 / 50352959872). P1 (gate log, Doubtful holds, write-up text, ET times, freeze snapshot) is in its PR.
9. Late-season candidates from `backtest/LATE_SEASON_FACTORS_20261228.md`, each needs its own walk-forward test before any model change: backup-QB passing (0.88x of center 2022-2025, not repeated in 2026), wind 15+ passing (0.91x), interim-coach rushing (1.20x).
8. `predictions_frozen_snapshot` lives in DuckDB only; add it to `ncb/tables.json` + the NCB sync if James wants it mirrored.
- **Live refresh (Dec 20 2026):** the page polls `/data/slate.json?meta=1` every 2 min and reloads on a new slate; open Quick slips it built are re-picked (autoslip v1.7).
- **Freshness (Dec 20 2026, freshness.js v1.0):** header "Projections updated … · checked …" with a red stale flag; per-game update time and badge; slip card shows leg projection time and Quick slip pick time. Stale = game ≤75 min to kickoff without its after-inactives update, or no good check for 6 min. Display only.
