# Football IQ — knowledge transfer

> **Start with `docs/SYSTEM_MAP.md`** (Dec 16 2026): the one-page map of code, data stores, backups, jobs and open items.

Operator document for a reader with no prior chat. Paths, workflow names, flags, and commands below were taken from this repo. Do not invent a second copy of a number that this file does not cite.

Companion docs (deeper, sometimes older): `knowledge/RULES.md`, `docs/ARCHITECTURE.md`, `docs/NCB-SCHEMA.md`, `docs/STAGE3-FREE-SOURCES.md`, `dashboard/README.md`, `code/notte/README.md`, `STATUS.md`. Where those disagree with the code, the code wins. Known stale spots are called out below (`docs/NCB-SCHEMA.md` still says the metric layer is 43 features; the gameday Notte function still has the previous Netlify site id).

## 1. Executive overview and architecture

| Piece | Where it actually lives |
|---|---|
| Repo | `xilb51x/football-iq` (private). Git holds code, config, docs, backtest reports. It does not hold `*.duckdb`, `*.pkl`, or `.env`. |
| Live board | Netlify project whose Blobs client is `dashboard/football-deploy-box/blobs.mjs`. Canonical primary: Tea Daddy site ID `36d4d633-e8b6-411c-a9a6-5f492192dba4` (`process.env.NETLIFY_SITE_ID` override). Operator URL: `https://football-iq-dash.netlify.app`. |
| Weekly numbers | Netlify Blobs store `football`, keys `slate.json` and `full_dist.json`. Written by GitHub Actions. The site is **not** redeployed for a new slate. |
| Build stamp | `netlify.toml` build command is `node scripts/stamp-version.mjs` (base `dashboard`, publish `web`). It writes `dashboard/web/version.json` from `COMMIT_REF` / `CACHED_COMMIT_REF`, else `git rev-parse HEAD`, else `{commit:"dev", source:"dev"}`. |
| Warehouse | DuckDB at `/workspace/football-db/football.duckdb` on the runner (from the inputs bundle). Not in git. Rebuild path: `football-db/update.py`. |
| Operational DB | NoCodeBackend instance id `778050_footballdb` (the string the Stage 2 tests and `docs/NCB-SCHEMA.md` use). **Not** `778050_tradingdb`. |
| Model inputs | Private GitHub release `football-inputs-latest`, asset `football-inputs.tar.gz`, built by `box/build_inputs_bundle.sh --upload`. |
| Fitted weights | Data branch `football-metrics` (never merged to `main`). Written only by `.github/workflows/football-metrics-r21.yml`. |
| Graded results | Data branch `football-results`. Written by `.github/workflows/football-grade.yml`. |

```
nflverse / ESPN / weather.gov / Sharp / Sleeper / SportsDataVerse
        |  (market columns stripped; fail-soft)
        v
football/run.sh
  week_check -> refresh/order/data_refresh/wx -> injury_fresh
  -> stale_qb_check --strict -> gate -> gen -> volume -> user_stats
  -> thresholds (reads metric_state.json) -> slate -> published_sync -> verify
        |
        v
football/weekN/PUBLISHED.json + WHY.json + METRICS_APPLIED.json
        |
        +--> football-db/predict.py freeze (new version *_post_inactives; never --force-late)
        +--> dashboard/export_slate.py -> Blobs football/slate.json
        +--> dashboard/football-deploy-box/publish_full_dist_blob.py -> Blobs football/full_dist.json
        +--> ncb/ (load_log gh:publish-done; Stage 2 snapshots)

Notte football-publish-dispatch  --workflow_dispatch-->  football-publish.yml
Notte football-gameday-report    --reads Blobs + ESPN--> Pushover + GitHub issue (no model run)
football-metrics-r21.yml         --refit--> football-metrics branch + NCB Stage 2
football-grade.yml               --after games--> football-results + NCB prediction_grades
```

**Runtime rule.** Recurring jobs, live NCB writes, and live slate pushes run in GitHub Actions or Notte. They do not run on the Grok / local box. Headers on `football-metrics-r21.yml`, `football-grade.yml`, and `football-db.yml` say this outright (`knowledge/RULES.md` rule 5). A local `./run.sh` or `sync_stage2_metrics.py` without `--apply` is a dry read. Do not point a laptop at the live NCB instance or at Netlify Blobs.

**Football vs betting.** This repo owns football projections, grading, and the dashboard's football numbers. Parlay Bot / the trade bot (repo `xilb51x/trading-system`, Notte `football-trade-bot`) owns slips, prices, and order placement. The dashboard may ask Kalshi for **listed strikes** only after a person builds a slip (`GET /api/kalshi-strikes`, `dashboard/netlify/lib/kalshi_strikes.mjs`). That feed is execution data. It must not enter `football/`, backtests, grading, or `slate.json` (`dashboard/README.md`, `knowledge/RULES.md` #1 and #7).

### Dashboard access (do not collapse these)

`dashboard/README.md` and `dashboard/netlify/lib/auth.mjs`:

- `GET /data/slate.json` and `GET /data/game-status.json` are football numbers / status only. They are not passcode-gated.
- `POST /api/slips` and `GET /api/slips` (My bets) need header `X-Slip-Passcode` equal to the Netlify env secret `SLIP_PASSCODE` (12+ characters, functions scope, never committed).
- `GET /api/slips/:id` needs `SITE_PROTECTION=private` or a Netlify Identity user in `ALLOWED_USER_IDS`.
- `SITE_PROTECTION=private` alone does not open POST or the list.

### NCB tables (11)

Defined in `ncb/tables.json` and `docs/NCB-SCHEMA.md`. NCB has no auto-create API.

| Table | Upsert key | Writer |
|---|---|---|
| `games` | `game_id` | `box/sync_duckdb_to_ncb.py`; Notte nightly writes final scores |
| `game_script` | `row_key` | box sync |
| `inactives` | `row_key` | box sync; Notte sunday-inactives (column `inactive_window`, not `window`) |
| `injuries` | `row_key` | box sync |
| `load_log` | `row_key` | everyone: `gh:publish-done`, `gh:grade-done`, `notte:publish-dispatch`, `report:gameday`, … |
| `prediction_grades` | `grade_id` | `football-db/grade.py` / `tools/football_grade.py` |
| `predictions_frozen` | `pred_id` | `football-db/predict.py` via the publish runner |
| `predictions_frozen_lines` | `line_id` | same |
| `coaches` | `row_key` | `ncb/sync_stage2_metrics.py` from `football/data/coaches_2026.csv` |
| `referee_history` | `row_key` | same, from `football/data/referee_history.csv` |
| `source_snapshots` | `row_key` | same: chunked `metric_state`, `referee_priors`, `free_sources`, `why`, `metrics_applied`, optional `referee_assignments` |

`row_key` is the single-column upsert key added because DuckDB keys are composite. NCB also adds its own `id`. Do not send columns named `game_id` / `pred_id` / `line_id` on the Stage 2 tables (NCB Quick Create turns those names into bigint FKs) and do not use a column named `window` (reserved; the sync uses `publish_window`).

## 2. Non-negotiable owner rules

Full text: `knowledge/RULES.md`. Short form: `football/rules/rulebook.md`.

### Football-only data

Never ingest, store, test, cite, or display spreads, totals, odds, moneylines, DraftKings, FanDuel, Linemate, or Kalshi fields in projections, backtests, survivor picks, reviews, or dashboard football output. Bet slips and P&L are betting data too (Nov 17 2026). Reviews grade frozen projections against box scores only.

Automated checks (run them; do not re-implement a looser one):

| Check | What it flags |
|---|---|
| `football/market_guard.py` | Drops `MARKET_COLS` (`spread_line`, `total_line`, `vegas_*`, moneylines, over/under odds, …) and ESPN keys `pickcenter`, `odds`, `againstTheSpread`. `check()` exits if any remain in sched/pbp/pickles/ESPN JSON. |
| `football-db/no_market_guard.py` `banned()` | Exact set `DROP_EXACT` **or** `DROP_RE` (spread, moneyline, odds, vegas, implied, total_line, over/under, pickcenter, ATS, handle, sportsbook, draftkings, fanduel, linemate, opening/closing line, …). Also flags table names matching odds/linemate/betting/sportsbook/market_lines/props. Allows `total`, `result`, `wp`, `yardline_100`, `offense_line` (those are football results, not lines). Exit 0 clean, 1 banned, 2 DB missing. |
| `football/feed_features.py` `BAN` and `football/metric_layer.py` `BAN` | `spread\|total_line\|odds\|moneyline\|vegas\|_line$\|over_under\|implied\|kalshi\|book` (case-insensitive). Asserted on every loaded frame. |
| `football/free_sources.py` | URL allowlist `ALLOWED` (https + exact host/path). Extra regex `_EXTRA_BAN`. Sharp HTML drops columns whose header matches whole-word `\b(?:betting\|odds\|lines?)\b` (`_SHARP_MARKET_HEADER` / `_drop_market_columns`). Sleeper players are whitelist-parsed; `kalshi_id` and `oddsjam_id` are dropped and listed in `rejected_fields`. |
| `ncb/sync_stage2_metrics.py` | `banned_keys_in` plus `KALSHI_KEY_RE` = `kalshi\|sportsbook\|bookmak\|(?<![a-z])book(?![a-z])`. The `book` alternative is whole-word so `facebook` / `notebook` do not trip. Any hit aborts the sync. |
| `tools/repo_market_scan.py` | Before every push. CSV/JSON keys via `banned()`, plus a text token regex (includes `\b(over\|under\|o\|u) ?\d{2}\.5\b`, `\bO/U\b`, `\bATS\b`). Exit 0 = clean. Files that *state* the rule are on `ALLOW`, including this document. The scan already exits 1 on `main` for other files that are not on that list. |
| `box/sync_duckdb_to_ncb.py` | Aborts if any synced column is `banned()`. |
| `dashboard/export_slate.py` | Refuses the slate if any key is `banned()`. |
| `tools/secret_scan.py` | Fails on token-shaped strings (`ghp_`/`gho_`/`github_pat_`, `nfp_`, PEM, AWS, Slack, `sk-`). `--git` scans tracked files. The bundle script runs `--values-only` against `/workspace/.secrets` and prints the **file name**, never the value. |

### No hit-rate targets or gates

James, Nov 30 2026 (`knowledge/RULES.md` #3): floors and ceilings are the model's own range. Nothing is gated, dropped, or rewritten because a category's historical hit rate is low or high.

Live path (`football/model_range.py`, consumed by `football/thresholds.py`):

- `FLOOR_Q = 0.10`, `CEIL_Q = 0.90`, `METHOD = "model_range_p10_p90"`.
- Volume stats: read `volume.py`'s 20th/50th/80th band as a normal (`Z_BAND = 0.84`) and extend to the 10th/90th (`Z_FLOOR` / `Z_CEIL`).
- Small-sample correction (R22, Dec 16 2026): for stats in `SMALL_N_STATS` (only `rec yds` today) with n >= 3 games behind the SD, the multiplier is the textbook predictive `t(0.90, n-1) x sqrt(1 + 1/n)` instead of 1.2816 (n = `VPN.pkl`, passed as `n` in the range record by `thresholds.py`). Fixed by the game count, not fit to hit rates. Chosen by `backtest/r22/r22_bt.py` (workflow `football-backtest-r22.yml`, run 49696039888): only rec yds lowered the 10/90 pinball loss on every season 2022-2026. Add a stat only through a new walk-forward backtest that passes the same rule.
- Team points: drive-level Monte Carlo 10th/90th.
- Pass TDs, INTs, team FGs, team sacks: Poisson. Floor = largest `n` with `P(X >= n) >= 0.90`.
- A missing distribution publishes a blank `"no model range"`. It does not guess.
- A floor of `0` is a real floor. The old `count_floor_1` / `drop_zero_floor` rules are retired (`model_range.floor_fix` comment; `explain.floor_ceiling_record` ignores them).
- `football/config/model_flags.json` still contains `publish_conservative.tau` / `k` from the hit-rate era. Those keys are a retired record. Do not wire them back into published floors.
- `explain.hit_rate()` may attach graded history with `info_only: true`. It must not move a number. `knowledge/RULES.md` still allows showing hit rates for information only.

### Transparency and UI

| Rule | Code |
|---|---|
| Per-line "Why these numbers" under each player | `football/explain.py` writes `WHY.json` (templates, no LLM). `dashboard/web/app.js` renders a button per player and one on the game header. One write-up per player-stat, plus a game tab. |
| Game tab: "Metrics actively used" plus only genuine gaps | `explain.ACTIVE_METRIC_GROUPS` / `render_active_metrics()`. `GENUINE_GAPS` is only (1) true 2026 play-by-play personnel/coverage shells (nflverse `pbp_participation` still 404; Sharp is a team-rate stand-in) and (2) PFF grades (paid; ESPN trench win rates are the free stand-in). Wired R21 metrics must never be labeled "not sourced". A referee crew is a per-game gap only when that game's crew is unknown. |
| Plain-football write-ups, "What's not final yet" (PR #84, Dec 4 2026) | `football/plain_words.py` (wording, leak check) + `football/explain.py` (`render_game()` / `render_player()` are plain; the old text is `render_game_tech()` / `render_player_tech()`, stored as `why.tech`). `dashboard/web/app.js` `renderWhyText()` draws `## ` headings, `- ` bullets and `> ` small print with `textContent` only, and `why.tech` sits behind a collapsed "Technical details" control. Wording and display only: no number, scoring rule, slip, Kalshi or trade-bot path changed. Sample: `docs/samples/why-plain-dal-at-sea-w13.md`; spec: `docs/PLAIN-WRITEUPS.md`. The new text reaches the live slate only on the next `football-publish.yml` run (write-ups come from `WHY.json` -> Blobs); the dashboard deploy alone changes the rendering, not the stored text. |
| Per-line write-ups with arithmetic + math check (Dec 5 2026) | `football/line_why.py` (TD / stat / game-bet write-ups), `football/reconcile.py` (recomputes each chain; breaks = "math doesn't add up yet", gaps = "some steps missing"), `football/explain.py` (published lines + `attach_to_slate` fallback + `bets_why`), `football/user_stats.py` (records `US['etd_why']`, recording only), `dashboard/full_dist.py` (write-up per full-distribution line, inside `full_dist.json`), `dashboard/web/app.js` (`whyFor`, `whyButton`, JS fallback so every line has one). `bets_why` keys are `winner`/`margin`/`total` because the slate guard bans a `spread` key. Audit: `tools/audit_writeups.py`, report `docs/audit/WRITEUP-AUDIT-w13.md`. Tests: `tests/test_reconcile.py`, `tests/test_line_why.py`, `dashboard/tests/why_coverage_test.mjs`. Spec: `docs/PLAIN-WRITEUPS.md`. Gotchas: the TD steps and chains appear only after the next publish (older builds show the plain fallback); `kalshi_strikes_test.mjs` 1 of 95 fails on main too. |
| Large Over/Under tap targets | `dashboard/web/style.css`: phone-first, `.pick` min-height 64px, `.ou-row` two equal columns. Over N means N or more; Under N means fewer than N. |
| Games stay up with a `LIVE` badge until final | `dashboard/web/app.js` (`t168` / `t173`). Status from `GET /data/game-status.json` (`dashboard/netlify/functions/game_status.mts` → ESPN scoreboard, status fields only). `state=="in"` → badge `LIVE`. Hide only when `final`. If the status fetch fails, "over" falls back to kickoff + 4.5 h. Adding legs stays open until final (`slips.mjs` uses kickoff time for send-safety, not the badge). |
| Drop longest rec/rush/comp and PPR | `football/config/output_flags.json` `"publish_longest_ppr": false`. `football/pub_lib.py` drops `Long rush`, `Long rec`, `PPR pts`. `backtest/grading.py` `DROPPED_CATS` excludes them unless `include_dropped=True`. `football/verify.py` fails the build if a dropped line reappears. |
| Quarter / half leader cut | `football/thresholds.py` `_lead0` / `_lead`: if `abs(projected margin) < 0.05` the line is `even (projected margin …)`, otherwise a named leader. |
| Capped coast-to-coast travel | `football/gen.py`: `CIRC_PTS = -1.5` for an East-Coast team on a 3-time-zone westward trip with kickoff 8 PM ET or later; other travel flags are `-1` each; `tvval()` caps the sum at `-3.0`. Player efficiency uses `CIRC_EFF = 0.93` (`volume.py`). The points hit is applied to 2nd-half drives in the quarter sim (`thresholds.py`). |

### Game-day safety gates

- **Weather.** `football/wx_fresh.py` (called from `gate.py`). Outdoor and retractable-roof games need a successful hourly row in `wx.json` (weather.gov, or Open-Meteo for an overridden venue abroad). Domes/closed roofs are exempt. Neutral site with no override is exempt. A failed or missing pull always fails the gate. "Kickoff hour not in the forecast yet" and "pull older than 6 hours" (`STALE_H = 6`) fail the build once inside 6 hours of kickoff, so a Wednesday pull cannot be reused at the post-inactives rebuild. The gameday Notte job does **not** pull weather; a failed gate means the window never gets a `*_post_inactives` freeze, and alert (a) fires.
- **QB identity.** `football/qb_notes_auto.py` runs immediately before `football/stale_qb_check.py --strict` (inside `football/run.sh`, `football/postinactives.py`, and `football-publish.yml` `action=verify`). It writes an ESPN depth-chart starter for any team whose note is missing, undated, or older than `QB_NOTE_MAX_AGE_H` (default 48). A fresh dated manual entry is left unchanged. The strict gate still exits 1 if that fill did not happen. Game-day `qb_reconfirm.py` still fails the window when the ESPN game-roster starter flag conflicts with the projected QB. Details are in section 5.
- **Pushover timing.** `code/notte/_src/football-gameday-report.py`: the only report is the post-inactives report, sent once every game in the window has a same-day `*_post_inactives` freeze (~60–75 min before kickoff). There is no 3-hours-before report (James, Nov 22 2026). Alert if a window is still not frozen `DEADLINE_MIN = 40` minutes before first kickoff, or if a `football-publish` run failed in the last 4 hours. Delivery: Pushover summary + a GitHub issue titled `Football IQ report` / `FOOTBALL ALERT`. Deduped by NCB `load_log` `tbl=report:gameday`. Run inputs (names only): `pushover_user`, `pushover_token`, `gh_token`, `ncb_api_key`, `ncb_instance`, `netlify_token`.

- **Dropped GitHub schedules (Dec 5 2026).** Notte `football-weekly-backup` (`23232003-84bb-4edb-b28e-b2ec33e2a71d`) checks at :10/:25/:40/:55 on Thu-Mon. For a Saturday 10 AM / 2 PM / 6 PM ET slot (checked 20-60 min after) or a game-day 15-min tick with a window due (checked 8-20 min after), if no `football-weekly` run (schedule or workflow_dispatch) exists from the slot on (for fixed slots: one whose `publish` job did not skip), it dispatches `football-weekly.yml` once (`slot=final|injury`, or `slot=window publish_window=<w>`). Dedupe: NCB `load_log` `tbl=notte:weekly-backup`. Overlap: football-publish concurrency group. Disable: delete its two schedules (`code/notte/football-weekly-backup/schedule.json`). Details: `code/notte/README.md`.

### Governance and security

- Do not merge to `main`. Do not run a Netlify production deploy. Both need explicit approval from James and a CTO review. Scheduled workflows (`football-metrics-r21`, `football-grade`, `football-db`, `notte-usage-check`) only fire from the default branch, so a merge **is** a production schedule change.
- Disable jobs; do not delete them (`STATUS.md`: box jobs were set `enabled: false`, never deleted). Same for branches: leave them in place.
- Never commit or print a secret value. Names and homes only:

| Name | Home |
|---|---|
| `NETLIFY_TOKEN` | GitHub Actions secret. Live publish writes it to a 0600 file `NETLIFY_TOKEN_FILE` and unsets the env var. `blobs.mjs` reads the file (default path on a box: `/workspace/.secrets/netlify_teadaddy_token`). |
| `NCB_FOOTBALL_KEY`, `NCB_FOOTBALL_INSTANCE` | GitHub Actions secrets. Workflows map them to `NOCODEBACKEND_API_KEY` and `NCB_INSTANCE`, then unset them. `ncb/client.py` refuses to start if they are missing and never prints them. `mark_publish_done.py` exits if `NCB_INSTANCE` does not contain `football`. |
| `NOTTE_API_KEY` | GitHub Actions secret for `notte-usage-check.yml` only. |
| `SLIP_PASSCODE`, `SITE_PROTECTION`, `ALLOWED_USER_IDS` | Netlify site env (functions). |
| `gh_token`, `ncb_api_key`, `ncb_instance`, `netlify_token`, `pushover_user`, `pushover_token` | Notte schedule variables (`code/notte/*/schedule.json` lists names). Notte functions cannot use `os.environ`. |
| `FOOTBALL_PUBLISH_ENABLED`, `FOOTBALL_PUBLISH_LIVE`, `FOOTBALL_DB_LIVE` | GitHub Actions **repository variables** (not secrets). Live slate push requires both publish flags `true`. |
| `QB_NOTE_MAX_AGE_H`, `FDB`, `FOOTBALL_ROOT`, `DRY`, `NO_PUSH`, `SHADOW` | Process env. Not credentials. |

Repo variables and the Notte function ids are in `code/notte/FUNCTION-IDS.json` (publish-dispatch `cbc81180-0fa8-4ea8-a06d-8ab88e5f626e`; gameday-report `4f910a90-18d0-442a-9fea-942a7b62b102`). `code/notte/README.md` says the four original functions' git `schedule.json` files are `"state": "disabled"` until James approves; FUNCTION-IDS records which schedules were later turned on in Notte. Edit `_src/*.py`, then `python3 code/notte/_shared/build.py` (`--check` fails if a `main.py` uses `import os` / `subprocess` / `lambda`).

## 3. Model and data pipeline (R21)

Live adjustment is `football/metric_layer.py`. The fit is `backtest/r21/r21_bt.py`, GitHub Actions only. Publish reads `metric_state.json`; the publish path does not fetch feeds. Callers wrap the layer in try/except (fail-soft, multiplier 1.0 if `VPC.pkl` or the state file is missing).

```
mult = 1 + clip(sum_j s_j * b_j * (x_j - mu_j) / sd_j, -cap, +cap)
```

- Ridge on the ratio residual `actual/prediction - 1`, refit each week on earlier weeks only. `LAM = 0.05 * n` in `backtest/r21/r21_bt.py`.
- `s_j = 1`, or `SHRINK = 0.25` when that feature's own out-of-sample ablation on earlier weeks hurt. Nothing is dropped from the fit.
- Layer cap `CAP = 0.10`. Shared with `volume.py` rule 11.4: `SHARED_CAP = 0.25` of the unmodified median. Volume stats with no volume-ratio lookup are pinned at multiplier 1.0.
- Features in `OVERLAP` (`pace`, `proe`, `state_split`, `wind_split`, `precip`, `opp_pressure`, `line_health`, `ol_out`) are fit as controls and do not move a player line. `TEAM_OVERLAP` (`opp_pts`, `matchup`, `explosive`) are controls on team points only.

### Fitted feature count

`FEATS` is built from `METRICS[*]["feats"]`. **77 names, all unique.** Two groups have an empty `feats` list and are not fitted: `player_bands` (backtest comparison only) and `sleeper_context` (shown, never applied).

Older notes say 43 or 69. Both are subsets of the current 77:

- 43 = the pre-Stage-3 names (what `docs/NCB-SCHEMA.md` still says).
- 69 = those 43 plus Stage 3 except the 8 Sharp-only columns.
- 77 = 69 + `SHARP_ONLY_FEATS` (`pers13`, `pers22`, `pers_2te`, `pers_2rb`, `pers_3wr`, `opp_zone`, `opp_mid_closed`, `opp_mid_open`).

| Group id | Features |
|---|---|
| `depth_chart_ol_out` | `ol_out` (control) |
| `line_health` | `line_health` (control) |
| `career_weather_split` | `wind_split` (control) |
| `explosive` | `explosive` (control on team points) |
| `game_state_split` | `state_split` (control) |
| `unit_matchup` | `matchup` (control on team points) |
| `redzone_share` | `rz_share` |
| `referee_crew` | `ref_pen`, `ref_plays` |
| `seconds_per_play` | `pace` (control) |
| `ol_continuity` | `ol_cont` |
| `st_penalties` | `st_pen` |
| `proe` | `proe` (control) |
| `opp_defense` | `opp_pass`, `opp_run` |
| `opp_points_allowed` | `opp_pts` |
| `play_caller_tenure` | `hc_ten`, `opp_hc_ten` |
| `personnel` | `personnel`, `ftn_box`, `ftn_back`, `shotgun`, `no_huddle` |
| `ngs_pressure_coverage` | `opp_pressure` (control), `opp_cov`, `qb_ttt`, `qb_agg`, `qb_cpoe`, `qb_acay` |
| `h2h` | `h2h` |
| `situational` | `letdown`, `lookahead`, `revenge`, `hotseat` |
| `stadium_kicker` | `kick_stadium` |
| `qb_chemistry` | `chem` |
| `ftn_charting` | `ftn_pa`, `ftn_rpo`, `ftn_screen`, `ftn_intw` |
| `blitz_38` | `opp_blitz` |
| `rush_epa_39` | `rush_epa` |
| `weather_precip` | `precip` (control) |
| `ngs_rush_rec` | `ngs_ryoe`, `ngs_box8`, `ngs_ttlos`, `ngs_sep`, `ngs_cush`, `ngs_yacoe`, `ngs_aysh` |
| `espn_trench_win_rates` | `ol_pbwr`, `ol_rbwr`, `opp_dl_prwr`, `opp_dl_rswr` |
| `sdv_defense_situational` | `opp_havoc`, `opp_blitz_ngs`, `opp_qbsep`, `opp_front34`, `sit_third`, `sit_rz`, `pu_3d_oe`, `pu_rz_td` |
| `participation_priors` | `pers11`, `pers12`, `pers21`, `opp_man`, `opp_cov3`, `opp_cov4`, `opp_rush5`, plus the 8 Sharp-only names above |

### Sources and what is live vs prior

| Source | Module | Walk-forward rule | If it fails |
|---|---|---|---|
| nflverse PBP, `games.csv` (referee, coaches, stadium, QB ids), snap counts, players, injuries | `football/feed_features.py`, `football-db/fetch_nflverse.py` | Rows with `gkey` strictly before the game. Schedule, referee assignment, starting QB, inactive OL, and weather are pre-kickoff inputs. | Empty frame / neutral 0. Other features stay. |
| NGS passing / rushing / receiving | `feed_features.ngs_features_asof`, `free_sources.load_ngs_extra`. URLs under `https://github.com/nflverse/nflverse-data/releases/download`. | Weeks before the target week. `week==0` aggregate rows dropped. | 0 for a player with no earlier row. |
| FTN charting | `feed_features.py` (`n_blitzers` clipped 0..11) | Earlier games only. | Stays at the walk-forward prior. A Sunday lag does not zero the other features. |
| PFR advstats | `feed_features.py` | Same. | Falls through to the PBP proxy (pressure, blitz). |
| Depth charts | nflverse `depth_charts`; OL = named LT/LG/C/RG/RT | Latest snapshot strictly before kickoff. | Snap-count top-5 fallback. |
| ESPN trench win rates | `free_sources.ESPN_TRENCH_URL` (one story URL) | Latest "Through Week N" with N < game week. | Last-good snapshot. Held at 0 until `coverage_gate` passes. |
| SportsDataVerse MIT release assets | Direct `github.com/.../releases/download/...` URLs only. No `api.github.com` listing. | Earlier games; depth-chart front from the latest pre-kickoff snapshot. `espn_nfl_team_tendencies` is context, not a fitted feature. | 0 on schema or HTTP failure. |
| 2025 `pbp_participation` priors | `free_sources.build_participation_priors` | **Previous season only.** 2026 true PBP participation is 404 until after the season. | 0, then live proxies (snap WR/TE/RB, FTN box, NGS 8+ box, depth-chart front). |
| Sharp Football 2026 personnel and coverage | `SHARP_PERSONNEL_URL`, `SHARP_COVERAGE_URL`. Those two paths only. | Active season only. Snapshot stamped `asof_week = upcoming_week - 1` and readable only when `asof_week < game week` in 2026. 11/12/21 and man blend ahead of the 2025 prior `(n * sharp + 6 * prior) / (n + 6)`. Cover 3, Cover 4, and 5+ rushers stay on the prior (Sharp does not publish them). 2025 and earlier never see Sharp. | Markup change raises `SchemaError`; last-good snapshot, else the 2025 prior. Sharp-only columns stay 0 with no earlier snapshot. |
| Sleeper public API | `api.sleeper.app/v1/players/nfl` (once per run) and `api.sleeper.com/projections/nfl/{season}/{week}` | Context only. | Omitted. Same-week last-good injuries may be reused with `stale=True`. Never fitted. |
| Coaches | `football/data/coaches_2026.csv` via `tools/refresh_coaches_2026.py` | `hc_ten` = this team's offensive play-caller tenure; `opp_hc_ten` = opponent's defensive play-caller. | `games.csv` head-coach tenure. |
| Referee crews | `football/referee_assignments.py` + `football/data/referee_history.csv` | Prior games only, shrink k=8. nflverse officials when populated, else Football Zebras, else ESPN game-summary officials. | Fail-closed to 0 when the crew is unknown. |

### Alignment, leakage, and fail-soft

- Backtest and live use the same helpers: a game never reads its own row or a later week. League means are earlier-weeks-only. Week 1 or missing history is 0.0, never a full-sample mean.
- `coverage_gate`: team features need `TEAM_MIN_ROWS = 160` (five league weeks × 32) and coverage ≥ 0.5 inside the feed's own active window (from the first week the feed has data, so 2021–2025 rows do not dilute a 2026-only feed). Player features (`ngs_*`, `pu_*`) need `MIN_ROWS = 200` and count only rows with a real earlier history (`min_cov = 0`). A feature that fails is set to 0 on every row (ridge sees sd = 0).
- `Fetcher`: allowlisted HTTPS, 1s min interval per host, `timeout=90`, `retries=2`, `max_bytes=150_000_000` (body read in chunks and abandoned past the cap), run-wide `deadline_s=600`, `host_fail_limit=3` consecutive hard failures (network / 5xx / empty body). A 404/403/410 is an absent file and does not trip the host. After the deadline or a trip, later `get()` raises immediately and features stay neutral or last-good.
- Last-good: `football-metrics` branch file `free_sources_snapshot.json`, checked out to `_lastgood` at the start of the refit (`continue-on-error: true` so the first run still works). NCB `source_snapshots` `dataset=free_sources` is the other copy.
- ESPN trench features stay inert until about five completed league weeks of snapshots exist after the first one (`docs/STAGE3-FREE-SOURCES.md`: first snapshot week 12 → data rows from week 13 → self-enable around week 17). Until then they are honestly 0, not a silent prior.

Tests that lock this: `tests/test_metric_layer.py`, `tests/test_free_sources.py`, `tests/test_explain.py`, `tests/test_feed_features.py`, `tests/test_sync_stage2_metrics.py`, `tests/test_wx_fresh.py`, `tests/test_qb_reconfirm.py`. The R21 workflow runs the first three before the fit.

## 4. Directory and file map

| Path | Entry points |
|---|---|
| `football/` | `run.sh` (the publish pipeline). `gate.py`, `gen.py`, `volume.py`, `user_stats.py`, `thresholds.py`, `slate.py`, `published_sync.py`, `verify.py`. Gates: `qb_notes_auto.py`, `stale_qb_check.py`, `qb_reconfirm.py`, `injury_fresh.py`, `wx_fresh.py`, `wx.py`. Windows: `postinactives.py`. Model: `metric_layer.py`, `model_range.py`, `feed_features.py`, `free_sources.py`, `explain.py`. Config: `config/model_flags.json`, `config/output_flags.json`. Notes: `notes/week<N>.json`. Data: `data/coaches_2026.csv`, `data/referee_history.csv`. |
| `football-db/` | `update.py`, `fetch_nflverse.py`, `predict.py`, `grade.py`, `game_script.py`, `review.py`, `no_market_guard.py`, `floor_hitrate.py`. Query CLI `fdb`. |
| `dashboard/` | `export_slate.py`, `full_dist.py`, `web/` (static page), `scripts/stamp-version.mjs`, `netlify/functions/` (`slate`, `slips`, `kalshi_strikes`, `game_status`), `football-deploy-box/` (`blobs.mjs`, `push_slate_netlify.py`, `publish_full_dist_blob.py`). |
| `ncb/` | `tables.json`, `client.py`, `sync_stage2_metrics.py`, `mark_publish_done.py`. |
| `box/` | `publish_runner.sh`, `build_inputs_bundle.sh`, `refreeze_post_inactives.sh`, `sync_duckdb_to_ncb.py`, `window_frozen_live.py`, `nightly_fallback.sh`. |
| `backtest/` | `grading.py` (James rule). `r21/r21_bt.py` (the live fit). Historical `IMPROVE_ROUND*` reports. |
| `tools/` | `football_grade.py`, `repo_market_scan.py`, `secret_scan.py`, `refresh_coaches_2026.py`. |
| `code/notte/` | `_src/` is the editable source. `main.py` is generated. Dispatch: `_src/football-publish-dispatch.py`. Reports: `_src/football-gameday-report.py`. |
| `.github/workflows/` | See the table in section 5. There is no workflow file named `ci.yml`. Tests run inside `football-metrics-r21.yml` and `football-grade.yml`. |
| `ops/box-scheduler/` | Reference copies of retired box jobs. Not the live scheduler. |
| `knowledge/` | `RULES.md` and the longer rulebooks. |
| `docs/` | This file plus architecture, schema, Stage 3, routines. |

## 5. Operational runbooks

Workflows (all under `.github/workflows/`):

| File | Trigger | What it is allowed to write |
|---|---|---|
| `football-publish.yml` | `workflow_dispatch` only. Notte `football-publish-dispatch` and `football-weekly.yml` call it. Runs only if `FOOTBALL_PUBLISH_ENABLED=true`. | Live (`FOOTBALL_PUBLISH_LIVE=true`): Blobs + NCB freezes. Shadow: artifact only. Never deploys the site. |
| `football-weekly.yml` | Cron (UTC, EST and EDT pairs) plus `workflow_dispatch`. Decider is `football/weekly_schedule.py`. Starts Week 13 of 2026 (earlier weeks skip, they do not fail). | Never writes by itself. It dispatches `football-publish.yml` (`action=full`, `refresh`, or `window`). |
| `self-heal.yml` | `workflow_run` on failed football-weekly/-publish/-db/-grade/-postgame/-backfill/-r23-refit/-metrics-r21, ncb-backup, dashboard-site-deploy; or `workflow_dispatch run_id dry`. (Dec 31 2026) | `tools/self_heal.py` pushes a `TO: auto` `ROLE: dev` inbox task to claude-grok-bridge main (secret `BRIDGE_TOKEN`; fallback relay ring with `RELAY_KEY`); the relay rings the dev AI with the most usage left. One open task per workflow per ET day. Catch-up: every `football-weekly` tick runs the full build when the live slate (`/data/slate.json?meta=1`) is behind (weekly_schedule 1.2+). |
| `football-metrics-r21.yml` | Cron 11:00 UTC Tue/Thu/Sun (06:00 ET in EST) and `workflow_dispatch`. No `push` trigger. | `publish` job (main only) pushes `metric_state.json`, `R21_RESULTS.md`, `r21_results.json`, `free_sources_snapshot.json` to `football-metrics`. |
| `football-grade.yml` | Cron 08:00 UTC Fri/Sat/Sun/Mon/Tue and 15:00 UTC Tue/Wed, plus `workflow_dispatch`, plus pushes to `dryrun/football-grade` limited to grader paths. | `football-results` branch, NCB `prediction_grades`, `load_log`. Reads the state release; does not save DuckDB back. |
| `football-db.yml` | Many crons. Live only if `FOOTBALL_DB_LIVE=true`. | State release + optional Netlify push. One concurrency group, one DuckDB writer. |
| `football-backtest-r20.yml` | Branch `backtest/r20` or dispatch. | Artifact only. |
| `football-floor-dryrun.yml` | Branch `dryrun/r20-floor`. | Artifact only. No slate, no secrets. |
| `notte-usage-check.yml` | Daily 13:30 UTC. | GitHub issue if usage > 2× `ops/notte_usage_estimates.json`. |

### Weekly publish lifecycle

Two schedulers dispatch `football-publish.yml`. GitHub Actions `football-weekly.yml` is the one that covers mid-week injury refreshes, Saturday pulls, and post-inactives polling until kickoff.

GitHub `football-weekly.yml` (`football/weekly_schedule.py`), from Week 13 of 2026:

1. **Tuesday 8:00 AM ET:** `action=full` preliminary slate for the new week.
2. **Wednesday / Thursday / Friday 5:30 PM ET:** `action=refresh`, `refresh_kind=injury`. Changed pre-kickoff games only.
3. **Saturday 10:00 AM ET and 6:00 PM ET:** `action=refresh`, `refresh_kind=injury` (injury, roster, and news). Changed pre-kickoff games only.
4. **Saturday 2:00 PM ET:** `action=refresh`, `refresh_kind=final` (Friday designations plus weather). Changed pre-kickoff games only.
5. **Thu / Fri / Sat / Sun / Mon, every 15 minutes:** when a not-final window's first kickoff is inside 100 minutes and still ahead, `action=window` with `changed_only=1`. The watch starts about 90 minutes out and **keeps running until kickoff**. Each window run pulls official inactives and a fresh weather.gov hourly game-time forecast (`wx.py` / `wx_fresh.py`). A missing outdoor forecast blocks the run and alerts. A game that has kicked off is never rebuilt. A frozen game is left alone unless official inactives or material game-time weather change before kickoff.

`refresh_changed.py` builds those mid-week and Saturday refreshes in a scratch copy. The scratch tar excludes `audit_bak`, so the script copies `audit_bak/old` in afterward (same as `postinactives.py`). `slate.py` needs `audit_bak/old/SLATE_SUMMARY.md`. Missing that file is what failed run 47458044120.

Notte `football-publish-dispatch` (`decide()` in `code/notte/_src/football-publish-dispatch.py`), schedules enabled:

1. **Wednesday 21:00–21:59 ET** (or `action=full`): dispatch `football-publish.yml` with `action=full`, `season`, `week`. Pre-inactives lines for every game that is not final.
2. **Game days, every 15 min (Thu/Sun/Mon, plus the UTC evening spill onto Fri/Mon/Tue):** first not-final window whose kickoff is **75–100 minutes out** → `action=window`, `publish_window` one of `thu_early`, `thu_late`, `tnf`, `fri`, `sat`, `early`, `1pm`, `late`, `snf`, `mnf`. It does not keep dispatching after that 75–100 minute window. It has no Saturday injury refreshes.
3. **Watchdog:** Thursday 12:00 ET onward, if NCB `load_log` has no `gh:publish-done` row for `{season}w{week}`, `alert=slate_missing`.
4. Dedup key: `load_log` `tbl=notte:publish-dispatch`, `request_key={season}w{week}:{action}[:{window}:{YYYYMMDD}]`.

Inside `football-publish.yml` (inputs validated before any `run:` script sees them):

- Download `football-inputs-latest` / `football-inputs.tar.gz` into `/workspace`.
- Overlay every git-tracked `football/*.py` and `football/*.sh` (and `football/rules/`) onto the bundle. Git is the source of truth for code. The bundle is the source of truth for pickles and DuckDB.
- If `football/notes/week${IN_WEEK}.json` exists in git, copy it over the bundle notes.
- `action=window`: `box/publish_runner.sh` is retried **6 times, 4 minutes apart** (~T-65). Exit 2 is permanent (no retry). A window already `*_post_inactives` frozen on the live slate is skipped (`box/window_frozen_live.py`).
- `action=full`: after the slate push, re-export `full_dist.json` and upload it (3 tries, 15s/30s backoff). Shadow runs pass `--no-upload` and have no Netlify token.
- `action=full_dist`: does not rebuild and does not download the inputs bundle. It re-uploads a previous run's artifact only when `full_dist.meta.json` matches (`live`, `run_id`, `slate_sha256`, `generated_at`).
- `action=verify`: `qb_notes_auto.py`, then `stale_qb_check.py --strict`, optional `DRY=1` window, export, `no_market_guard.py`. The auto note file stays on the runner. Nothing is pushed.
- `action=push`: export + Blobs push only.
- On success, `ncb/mark_publish_done.py` writes `load_log` `tbl=gh:publish-done`. Full-dist is a **separate** mark (`{season}w{week}:full_dist`) so a blob failure does not make Notte re-dispatch the whole publish.
- Stage 2 NCB sync is its own job, `continue-on-error` style isolation: it does not hold the `football-publish` concurrency lock (see the workflow header and the `ncb_sync` job).

Manual dispatch (repo variable must already be enabled; this does not merge or deploy):

```
gh workflow run football-publish.yml -R xilb51x/football-iq --ref main \
  -f action=full -f season=2026 -f week=12
gh workflow run football-publish.yml -R xilb51x/football-iq --ref main \
  -f action=window -f publish_window=snf -f season=2026 -f week=12
```

Use the real week. Do not pass `--force-late`. Frozen rows are never overwritten; a post-inactives freeze may replace a pre-inactives freeze of the same game only (`dashboard/football-deploy-box/push_slate_netlify.py`).

### QB notes and `stale_qb_check --strict`

`action=full` and `action=window` do not need a hand-written `football/notes/week<N>.json` merged to `main` before they can publish. `qb_notes_auto.py` runs first, on the runner only (it is not committed). It asks the stale-QB gate who would FAIL, then for those teams only pulls the live ESPN team depth chart and the ESPN injury report. The first QB who is not Out, Doubtful, or Injured Reserve becomes the note: `[short, full, dated source, is_new_starter]`, with `"returning"` when that QB led the team's last two games in attempts. The source line carries the pull date. That team gets a new `QB_CHECKED` timestamp. `checked_iso` on the file is not moved.

The workflow still copies `football/notes/week${IN_WEEK}.json` from git when the file is there. An entry with a dated source and a timestamp newer than `QB_NOTE_MAX_AGE_H` (default 48, per team `QB_CHECKED` or else the file `checked_iso`) is a manual override and is not replaced. Use that when a beat writer has a starter the depth chart does not list yet. Tracked examples: `football/notes/week7.json`, `week8.json`, `week11.json`, `week12.json`, `week13.json`.

The auto step fails the job, and does not write a partial file, if the ESPN team list, the injury report, or a needed team's depth chart cannot be fetched, or if every QB on that chart is unavailable. When nobody is missing or stale, it does not call those feeds.

After the auto step, a window run calls `qb_reconfirm.py`, which now **swaps the starting QB itself** instead of blocking (James, Dec 5 2026 3:16 PM ET: "If a player is inactive and it will drastically change the outcome like a QB then yes this should be re written and evaluated"). Per team, from the ESPN game roster (starter flag + `didNotPlay`, the official inactive list) and the optional manual `--file` inactives CSV:

| ESPN roster says | Result |
|---|---|
| starter flag = the QB the note names | OK, source line and `QB_CHECKED` refreshed |
| starter flag = a different QB who is not inactive | **auto swap** to the flagged QB |
| no starter flag, the note's QB is on the inactive list | **auto swap** to the next QB on the ESPN depth chart who is not inactive and is on the game roster (Questionable stays eligible; Out, Doubtful, IR do not) |
| no starter flag, note's QB not inactive, or roster not posted | no change |
| flagged starter is also on the inactive list, more than one flagged starter, no healthy QB resolves, or the depth chart is needed and cannot be fetched | **FAIL loudly** (window blocked, `football-publish` failure alert, nothing frozen) |

A swap is written to `football/notes/week<N>_auto.json` (entry, per-team `QB_CHECKED`, and a `QB_AUTO` record with from/to QB, reason, sources, time, skipped QBs). The hand-written `week<N>.json` is never overwritten by a swap. `football/notes_lib.py` merges the two files; per team the newer stamp wins, so a hand edit made after a swap wins. `gen.py`, `stale_qb_check.py` and `changed_games.py` read the merged notes, so the game is rebuilt through the existing 4.4 backup/new-starter logic (a QB who is the team's season-most passer is marked `returning` and gets the normal QB path). The note's source line begins `STARTER CHANGED from X to Y (automatic ...)` and `gen.py` adds a `STARTER CHANGED` driver. Write-ups (`line_why.with_starter_note`, used by `explain.render_player/render_game`, `render_stat`, `render_td`, game bets) open with a `## Starter change` section for every line in that game (own team: who starts and why; opponent: the other side's QB changed). `postinactives.py` copies `week<N>_auto.json` back next to the hand notes and to `post_inactives/<window>/QB_AUTO.json`.

**Rebuild triggers (re-run a game only when something actually changed).** `changed_games.py filter-window` rebuilds a game when its official inactive list differs from the last freeze (any name added or removed, any position, not just QBs), when its game-time weather crosses a freeze-watch threshold, when the transaction picture changed, **or when the starting QB the merged notes name differs from the QB the last build used** (fingerprint `qb`, now also stored on window writes). Identical lists and QBs exit 3 with nothing rebuilt or pushed. A game that has kicked off stays locked.

Sunday if Purdy is inactive: the ~11:30 AM window run (Notte backup dispatches ~11:40 AM if GitHub drops it) sees Purdy on the SF `didNotPlay` list, resolves Mac Jones (Rourke if Jones is also inactive), writes `week13_auto.json`, the filter rebuilds SF@NYG with reason `starting QB SF Brock Purdy -> Mac Jones`, and the freeze note records that reason. Each 15-minute re-run re-derives the same answer from ESPN and exits unchanged. If ESPN flips (Purdy cleared), it swaps back.

**ESPN check of STALE / DRIFT flags (Dec 18 2026, `stale_qb_check.py` v2.0).** A STALE or DRIFT flag is no longer printed as OK. Each flagged team is checked against ESPN's game-roster starter flag (from `order.json` event ids), or the ESPN depth chart + injury report before rosters post. Same QB = confirmed; a different QB = FAIL with an `::error title=QB starter conflict` annotation; ESPN unreachable = UNVERIFIED with a warning. `QB_ESPN_RECONCILE=0` skips the check. `qb_notes_auto.py` v2.0 also fills a note for a team whose projected QB is Out / Doubtful / IR on the ESPN injury report (Week 15: JAX, Trevor Lawrence Out, Quinn Ewers from the depth chart).

**Write-up math audit (Dec 18 2026).** `tools/writeup_math_count.py --why WHY.json --chain-end` counts lines whose "Why these numbers" chain does not add up, has a step with no number, or does not end at the published number. `football-writeup-audit.yml` runs it on every PR that touches the model or write-up code, on a fresh shadow Week build (the gate) and on the last published artifacts (report only).

**Gate log location (Dec 18 2026).** The build copy of `GATE_LOG.md` and `gate_removed.csv` live in `<build>/audit/`, not the build root: `verify.py` treats every root `.md` as user-facing and fails the publish on gate-log text. `run.sh` copies build subfolders into the week folder with `copytree`; any new build subfolder needs that path, not `shutil.copy`.

**Roster gate log and IR moves (Dec 18 2026, P1).** Every player the gate removes now prints as `GATE REMOVED <team> <name> [<reason group>]: <reason>` in the run log and goes to `gate_removed.csv`; `GATE_LOG.md` ships in the build folder too. Week 14 dropped Jordan Addison because ESPN's transaction feed still showed "Placed on injured reserve" with no later "activated" line. Now an injured-reserve move (placed on, or designated to return from, IR) dated a day or more before the roster pull is resolved when ESPN's roster and nflverse both list the player active and the injury report does not list him Out, Doubtful or IR. Releases, waivers, trades and suspensions still remove. Off switch: `config/model_flags.json` `ir_return_resolve.enabled=false`. Week 15 shadow build: Addison, Isiah Pacheco and RJ Harvey now pass; removals 178 -> 173 of 664.

**Dashboard holds (Dec 18 2026, P1).** The published list already blanks Questionable players (and no-practice or unconfirmed-role players) until inactives, but the dashboard's full-distribution export showed them with full numbers and an anytime-TD price. `dashboard/full_dist.py` now reads those holds from the same build's `PUBLISHED.json` and leaves the player out, listing him under `held` with the reason. Out and Doubtful players never reach the export because the gate removes them.

**Freeze snapshot (Dec 18 2026, P1).** At freeze, `football-db/predict.py` also stores the game's complete published line set (blank lines and anytime-TD picks included), every anytime-TD price the dashboard can show for both teams (US.pkl), and the game's WHY and LINE_MATH records, in DuckDB table `predictions_frozen_snapshot`. Blank lines are no longer reported as unread; with them excluded the freeze reads every published line (Week 14 and 15 artifacts: 0 unread).

**Team lines on the dashboard (Dec 18 2026, P2).** `dashboard/export_slate.py` puts each game's team lines (points, FGs, sacks, total yards) in `games[].team_lines` with floor / prediction / ceiling and a write-up, and the build's yes/no game props in `games[].game_props`. Frozen games read `predictions_frozen_lines` rows with no player and `predictions_frozen.game_props_json` for the same model version. The write-up is the WHY.json record with the same team, stat and numbers; if there is none, or it has internal words (`plain_words.find_leaks`), a plain write-up from the line's own numbers is used. The dashboard shows them in a "Team lines and game props" box (display only).

**2026 feeds and the metric registry (Dec 18 2026, P2).** `python3 tools/feed_check.py --season 2026 [--json FEEDS.json]` prints every nflverse feed the model reads with its HTTP status and newest week (no `--week`: the newest play-by-play week is the reference). The R21 refit stores its result in `metric_state.json` (`feeds`), and `metric_layer.py` v1.1 labels each metric record available / stale / unavailable / prior only; numbers do not change. Only 2026 play-by-play participation is missing (published after the season). The 7 control-only metrics and 3 team-points-only metrics are not "unwired": they are fit as controls so the volume and team-points rules that already use them are not counted twice (PR #56); the registry's `carried_by` names that rule. The refit workflow's `apply_overlap=1` input runs the backtest with them applied (no publish). Dec 18 result: 0.1 to 1.2% lower error on 9 of 11 stats, worse on rush+rec yds and team points; not shipped, because the backtest stand-in does not run the volume rules that already apply them live.

**Factor-layer multiplier (Dec 18 2026).** `metric_layer.py` records carry `mult` (4 decimals, for display) and `mult_raw` (exact). Anything that recomputes a floor or ceiling from a layer record (`thresholds.py`, `reconcile.py`) must use `mult_raw`; the rounded one flipped Shedeur Sanders' Week 15 floor from 165 to 160. `tools/writeup_math_count.py --dump-fails N` prints the numbers behind any failing write-up.

**NCB text limits (Dec 18 2026).** `box/sync_duckdb_to_ncb.py` v2.0 cuts any text longer than the column's `VARCHAR(N)` in `ncb/tables.json` and logs `TRUNC <table> <key> <col>`. Full text stays in DuckDB.

Manual note shape, when you do commit one:

```json
{
  "_note": "who checked, when, and that window re-runs still re-confirm against official inactives",
  "checked_iso": "2026-11-29T18:39:43-05:00",
  "checked_by": "who, clock, and the dated sources used",
  "ROOF": {},
  "QB": {
    "ARI": ["J.Johnson", "Josh Johnson", "Dated sentence with a real source and a calendar date.", true]
  }
}
```

- Key = team abbr. Value = `[short_name, full_name, dated_source_text, is_new_starter]` and an optional 5th role string (`"returning"` on week 12).
- `short_name` must be the `gen.py` passer key (the `[0]` element is what the gate compares to last-2-games attempts).
- `dated_source_text` must match `(Jan|…|Dec) <day>` or `YYYY-MM-DD`. A note with no date is a FAIL.
- `checked_iso` must be an ISO timestamp newer than 48 hours (`QB_NOTE_MAX_AGE_H`) at run time. Optional `QB_CHECKED` object overrides the file timestamp per team (`stale_qb_check.note_checked_iso`).
- Cite official inactives, the team site, NFL.com, or ESPN. Do not cite a betting line.

Commit a manual note only when it must override the depth chart. Publish does not wait on that PR. Re-dispatch `football-publish.yml` after a feed outage clears, or after a roster-starter conflict is resolved in the note. Never `--force-late`.

If official inactives are simply not posted yet, the window retries 6×4 min. Last resort is a hand file `inactives/manual_<window>.csv` and `postinactives.py --window <w> --file inactives/manual_<w>.csv` (`code/notte/_src/football-gameday-report.py` `FIXES`).

### Model refit and NCB sync

```
gh workflow run football-metrics-r21.yml -R xilb51x/football-iq --ref main \
  -f commit=true -f years=2021-2026
```

- `commit=false` (the default) runs the fit and uploads the `r21-metrics` artifact only.
- `commit=true` **or** the cron, and only on `main`: job `publish` pushes the four files to `refs/heads/football-metrics`. Job `refit` has `contents: read` and `persist-credentials: false`.
- Job `ncb_sync` needs `publish`, `continue-on-error: true`, and calls:

```
python3 ncb/sync_stage2_metrics.py --apply \
  --metric-state /tmp/r21/metric_state.json \
  --coaches football/data/coaches_2026.csv \
  --referee-history football/data/referee_history.csv \
  --free-sources-snapshot /tmp/r21/free_sources_snapshot.json
```

Local / default is a dry run (no network) unless `--apply`. `--dry-run` wins over `--apply`. The script:

- Refuses an instance id that does not contain `football`.
- Upserts on `row_key`.
- Splits JSON into `CHUNK = 50000` character pieces (`chunk_i` / `chunk_n`) because NCB text is ~64 KB. After a shrink it deletes leftover higher-index chunks.
- Opens a circuit after `DEFAULT_MAX_CONSECUTIVE_FAILURES = 3` consecutive HTTP/network failures on a table.
- If `coaches` / `referee_history` / `source_snapshots` are not created in the dashboard yet, it logs that and skips the dataset (exit 0). Row-level errors still exit 1.
- Runs `banned()` and `kalshi_keys_in` on every payload.

Do not run `--apply` from a laptop.

### Dashboard code deploy vs data push

| You changed | What to do |
|---|---|
| Projections, inactives, weather, QB notes | Dispatch `football-publish.yml`. It writes Blobs. No Netlify deploy. |
| `full_dist.json` failed to upload but the publish artifact is good | Dispatch `action=full_dist` with that `run_id`. |
| `dashboard/web/*`, `dashboard/netlify/**`, `netlify.toml`, `stamp-version.mjs` | A Netlify **site** deploy is required, and only after James + CTO approval. The build runs `node scripts/stamp-version.mjs`, which stamps `web/version.json` with the 7-char SHA (`source: "netlify"` when `COMMIT_REF` is set). |
| `football/*.py` used by the model | The next publish overlays git onto the bundle. A site deploy does nothing for those files. Ship the code by the approved merge path, then dispatch publish. Do not rely on the tarball, which can be days older (see section 6). |

### Queued slips (Dec 5 2026, PR #88, not deployed to prod)
Full doc: `docs/QUEUED-SLIP.md`. A LIST of draft slips in ONE Blobs document `slip-draft/book` (`-preview` suffix on previews; each slip has its own `rev`, name, legs, mode, paper, stake, status open|submitting|sent), served by `/api/slip-draft` (`dashboard/netlify/functions/slip_draft.mts`, state machine `dashboard/netlify/lib/draft.mjs`). The v1 single draft (`slip-draft/current`) is migrated in memory to "Slip 1" and left untouched. The page's slips client is `dashboard/web/slips.js` (loaded before `app.js`; `app.js` keeps the board and calls `activeSlip()`, `pickChips()`, `renderSlip()`): active-slip picker, compact cards, move/copy, flags (LIVE/FINAL/role unsure/not on slate/no model chance; the page has no injury data), per-slip Send, Sent section. Stale saves are rebased (this device's own leg/field changes replayed on the newer server copy). Send per slip = `claim` (one `slip_id` per slip) -> unchanged `POST /api/slips` -> `done` (slip becomes read-only "sent") or `release`; the guard is the claimed id plus the intake's 5-minute content dedupe. A bot loads slips by name with `dashboard/scripts/load_queued_slip.mjs spec.json` (one slip or `{slips:[...]}`; Blobs direct with the Netlify token file name `/workspace/.secrets/netlify_teadaddy_token`, read at run time) or `POST /api/slip-draft/load`; it never sends and never kicks the bot. Preview safety: `dashboard/netlify/lib/env_guard.mjs`. Tests: `slip_draft_test.mts`, `queued_slip_harness.mts` + `queued_slip_ui.py`, `game_status_test.mjs`. Gotchas: new slips default to a $0.50 stake (James's usual exact-stake combos; page and loader); no prices on the page by design; a claim older than 3 minutes is abandoned; slips are per-week (a slip from another week cannot be sent: copy its legs); limits 40 open / 200 legs / 60 sent kept; local Blobs servers have no etags so concurrency is proven on the real preview; the loader/harness need a fresh blobs dir per test run.
- **Slip tab UX v1.3 (PR #178, merged and deployed Dec 20 2026 after James said go).** Queued slip rows: the PAPER/LIVE tag is a tap toggle, and "Add here" is replaced by a quick `Submit $X` / `Submit LIVE $X` that runs the same `submit(id)` checks and LIVE confirm. An expanded slip shows Rename / Duplicate / Copy into... / Merge into... / Delete plus mode, paper-live and stake ABOVE the legs. Copy into... and Merge into... use the atomic `POST /api/slip-draft/merge` (`opMerge` in `netlify/lib/draft.mjs`; one conditional book write, keeps the target leg on a clash, keeps target mode/stake, 200-leg cap). Collapsed names wrap to 2 lines at <= 420 px. Tests: `dashboard/tests/slip_draft_test.mts` (94), `dashboard/tests/slip_ux_ui.py` (360 px, 32). Doc: `docs/QUEUED-SLIP.md`.

### Post-week grading and root cause

`tools/football_grade.py` via `football-grade.yml`. Only FINAL games. Backstop (Dec 11 2026): `football-weekly.yml` `grade_catchup` dispatches it for any final game still ungraded 4-96 h after kickoff, because GitHub delays/drops cron runs. A projection timestamped at or after kickoff is never used. One version per game: `*_post_inactives` preferred, else the latest pre-kickoff source.

Numeric rule is `backtest/grading.py` `DEFAULT_RULE='james'` (Oct 23 2026):

- Every numeric player/team stat: **HIT if actual >= projected, MISS if actual < projected.** No tolerance. This includes sacks, turnovers, and other lower-is-better counts. Do not flip them.
- Margin: model's favoured side won by at least the projected margin (`GRADE_MT=direction`). Total: actual >= projected. `GRADE_MT=tol7` is the old ±7 and is not the default.
- Yes/no and picks (winner, anytime TD, leaders, HT/FT, …): right/wrong.
- Longest and PPR: not counted.

Wide miss (`tools/football_grade.py`): actual below the floor by ≥ 35% of the floor (`WIDE_SHORT = 0.35`), or above the ceiling by ≥ 50% of the ceiling (`WIDE_CEIL = 0.50`). Anytime TD is not a wide miss. DNP is `missed_inactive`, not a wide miss.

`root_cause_tags` returns a subset of `TAG_ORDER`: `missed_inactive`, `stale_role`, `game_script`, `volume`, `efficiency`, `weather`, `turnovers`, `randomness`. Volume stats always get `volume`. A non-volume line gets `volume` when its companion volume actual is under 80% of that companion's prediction, otherwise `efficiency`. `randomness` is used only when nothing else fired.

Output on `football-results`: `football/results/weekNN/{REPORT.md,summary.json,grades_games.csv,grades_lines.csv,sources.json}`. A failed run writes `load_log` `tbl=gh:grade-alert` and a red Actions run. Dispatch with `week`, `games` (`CHI@DET`), `ncb_sync` (`apply|dry|off`), `commit_results`.

Manual local grade (read-only; do not `--apply` NCB from a laptop): `python3 tools/football_grade.py` with the flags in that file's header. The historical box command `football-db/grade.py --week N` still exists and is what `box/nightly_fallback.sh` calls.

## 6. Troubleshooting and known edge cases

| Symptom | Cause | What to do |
|---|---|---|
| Dashboard says "results check pending" on a FINAL game, or grade_catchup keeps re-grading the same games | The post-game check (football-grade) has not graded that game yet, or `football/results/weekNN/summary.json` lost it. Since Dec 15 2026 `football_grade.py merge-status` keeps every graded game (from `weekNN/games/*.json`) and pushes `grades_status.json` to Blobs `football/grades.json` (page: `/data/grades.json`). | Check NCB `footballdb.prediction_grades` for the game. If graded there but not on the page, dispatch `football-grade` for that week + game. If the Blobs push warns NETLIFY_TOKEN missing, wire that secret. |
| A slip is refused `unknown line_id <game>|live-..._rN_...|NNN (not on the current slate)` | Before Dec 14 2026: a republish (post-inactives rN -> rN+1) changes every published line_id's model-version part, so slips saved earlier were refused. Fixed: `slips.mjs rekeyStaleLegs` re-points by game/team/player/stat. | If it recurs, the player/stat is no longer on the slate (ruled out) or matches twice; rebuild that leg on the page. |
| A window publish stops after `$ .venv/bin/python thresholds.py` and is cancelled at 60 min | Before Dec 13 2026: `explain._assert_clean` re-imported the no-market guard per payload node (quadratic in the post-inactives scratch copy). Fixed: guard loaded once. | If it recurs, dispatch football-publish `action=verify` from a branch that runs `postinactives.py --test-build` with `faulthandler.dump_traceback_later` (see CHANGELOG Dec 13) to get the stack. Never publish from that branch. |
| `QB NOTES AUTO FAIL` | ESPN team list, injury report, or a needed depth chart could not be fetched, or every QB on the chart is unavailable. | Nothing was written. Re-dispatch when the feed is back. A fresh manual note for those teams also unblocks the gate. |
| `QB RECONFIRM FAIL ... SOURCES CONFLICT` / `no healthy QB could be resolved` / `depth chart could not be fetched` | ESPN named a starter who is also inactive, flagged two starters, or every QB is inactive or the depth chart feed is down. | Check the ESPN game roster for that event by hand; if the real starter is known, commit a dated `football/notes/week<N>.json` entry (a newer stamp wins over any auto swap) and let the next 15-minute tick rebuild. |
| `STALE-QB CHECK FAIL` / `GATE FAIL` on a QB | Auto-fill did not run or did not cover that team (missing note, no calendar date, or timestamp older than 48h). | Section 5. `qb_notes_auto.py` is supposed to run first inside `run.sh`, `postinactives.py`, and `action=verify`. |
| `QB RECONFIRM FAIL` | ESPN game-roster starter flag names a different QB than the projected note. | The window stops on purpose. Fix the note (manual override or a corrected depth chart) and re-dispatch. Never `--force-late`. |
| Weather gate FAIL at the window | No hourly row, or the Wednesday pull is >6h old once inside 6h of kickoff. | `wx.py` must run inside the rebuild (`run.sh` does this unless `--no-fetch`). Do not bypass `wx_fresh.py`. The Pushover "not frozen 40 min out" alert is the backstop. |
| ESPN week looks like week 18 in the middle of the season | `current_week()` that calls the scoreboard with `dates=<season>` returns the last week. | `football-publish-dispatch.live_week()` calls the scoreboard with **no** dates/week params. Do not "fix" it by passing `dates=`. |
| Game stays `LIVE` or flips late | ESPN `status.type.completed` lags. | The board hides a game only when `final` is true (`game_status.mts`). Send-safety still uses kickoff + 4.5 h if status is missing (`app.js` `isOver`). Do not drop the game early. |
| Sharp features all 0, or a refit log line `sharp: …` | Markup drift (`SchemaError`) or the page was down. | Expected fail-soft: last-good snapshot, else 2025 participation prior. Do not scrape a new Sharp URL; only the two paths in `ALLOWED` are legal. |
| Sharp `asof_week` on a live fetch | The live weekly fetch still stamps `asof_week = upcoming week - 1` (`stamp_sharp_week`). The page's `updated` time is the season stamp, not that live week label. | Archived pages are different: `asof_week_from_updated` uses the page's updated date (last Monday strictly before it), never the Wayback capture date. A snapshot still applies only when `asof_week < game week`. |
| ESPN trench or Sharp-only features stay 0 | Coverage gate. A lone Through Week 12 snapshot has no completed rows after it (`TEAM_MIN_ROWS=160`). | The refit backfills Wayback copies of the same free pages (`football/wayback_backfill.py`). Do not backfill from a paid grade. The shrink rule still handles a feature that hurts. |
| `week requested, week.json is …` | The inputs bundle's `week.json` was last week. | `box/publish_runner.sh` runs `week_check.py --fix` and `data_refresh.py` before the check. If it still fails, the schedule file in the bundle is stale — refresh the bundle (below), do not hand-edit `week.json` on the runner. |
| Code fix "didn't ship" | The tarball `football-inputs-latest` still has the box's old `football/*.py`. | Publish overlays git `football/*.py`, `football/*.sh`, top-level `football/*.json`, `football-db/*.py`, `football-db/kickoff_overrides.json` and `backtest/grading.py` (into `football/backtest/`, for `verify.py`) after extract (Dec 11 2026). Notes for the requested week are copied from git when present. New data files and pickles are **not** overlaid. Rebuild with `box/build_inputs_bundle.sh --upload` from the approved runner (it runs `no_market_guard.py` and `secret_scan.py` before upload). |
| NCB sync skipped | Secrets unset, or the three Stage 2 tables are not created in the footballdb dashboard. | The job is `continue-on-error: true` and exits 0 on a missing table. Create the tables from `ncb/tables.json` / `docs/NCB-SCHEMA.md` in the **football** instance. Do not create them on `778050_tradingdb`. |
| Gameday report or dashboard shows an empty / stale slate | Writer (`dashboard/football-deploy-box/blobs.mjs`) and gameday report both default to Tea Daddy site ID `36d4d633-e8b6-411c-a9a6-5f492192dba4` (`https://football-iq-dash.netlify.app`). | Confirm Actions `NETLIFY_TOKEN` is the Tea Daddy token (not the xilb51x/`football-iq-dash-james` token). The live function reads Blobs store `football` key `slate.json`; a new slate is a Blobs upload, not a Netlify deploy. |
| `NO-MARKET GUARD FAIL` | A banned column landed in DuckDB, a JSON key, or a Sharp header. | Remove the field. Do not add it to `DROP_EXACT` to make the build pass. |
| Double publish | Notte retries. | `load_log` request_key dedup, plus `window_frozen_live.py` skip, plus `push_slate_netlify.py` refuses to un-freeze a game. |
| Injury / Saturday refresh dies in `slate.py` on `audit_bak/old/SLATE_SUMMARY.md` | `refresh_changed.py` used to tar a scratch copy with `audit_bak` excluded and never copy the template back in. That failed run 47458044120. | Confirmed fixed: the script copies `audit_bak/old` after the tar, same idea as `postinactives.py`. Do not "fix" it by running the refresh on the Grok box. |
| Week 13 Sunday window never rebuilds after T-75 | Notte `football-publish-dispatch` only dispatches when a window is 75–100 minutes from kickoff. GitHub `football-weekly.yml` is the one that keeps polling until kickoff, and it used to skip weeks before 14. | `START_WEEK` is 13. After this change is on `main`, Week 13 Sunday/Monday windows run on the GitHub 15-minute watch. |
| Game at the wrong kickoff on the slate / window never rebuilt (flex move) | nflverse `games.csv` lags NFL flex moves (Week 14 KC@CIN stayed 4:25 PM ET, ESPN 1:00 PM). | Since Dec 11 2026 every publish runs `football/kickoff_sync.py` (ESPN scoreboard -> `football-db/kickoff_overrides.json`) and `apply_kickoff_overrides.py` (sched.csv + duckdb `games`), and `publish_runner.sh` re-applies after `data_refresh.py`. `::error::KICKOFF SYNC FAIL` means ESPN was unreachable: add a dated entry to `kickoff_overrides.json` by PR. |
| `FileNotFoundError ... freeze_watch.json` (changed-game filter) | Overlay copied `football/*.py` only; the bundle has no `freeze_watch.json`. | Fixed Dec 11 2026: the overlay copies top-level `football/*.json` and `football-db/*.py` and fails loudly if a required config is missing. New code-side config files belong at `football/<name>.json`. |
| Live slate lost games after a refresh/push (15 -> 3) | A refresh runner exports only the games it rebuilt. Since Dec 11 2026 `push_slate_netlify.py protect()` carries every same-week live game missing from the export, with its lines. To drop a game deliberately, set `SLATE_DROP_GAMES=<game_id,...>`. |
| A dashboard slip sat at `received` | Since Dec 12 2026 the Notte trade bot `0446f45f` runs only on the doorbell (each slip POST) plus 5 after-game settle runs a week; the 3-minute cron is gone. If a kick failed (Netlify function log: `trade bot kick failed/error`), start one run by hand from Notte (`runs/start`, no variables). The lease and per-slip claims make a duplicate run safe. |
| Sent card or My bets says `received` but the slip is placed on Kalshi | (1) Before Dec 18 2026 the Sent section read only the newest 100 slips, so an older slip kept its send-time answer; now `GET /api/slips?ids=` (web/slips.js v1.1). (2) A combo with no per-leg results showed every leg as received; legs now take the slip's final status. (3) If `GET /api/slips/<id>` itself says `received`, the bot placed it but never wrote the row back: that is a trade bot fix (`xilb51x/trading-system`, Notte 0446f45f). |
| GATE VERIFY `PRACTICE RULE ... pending but published` for a suffixed name (Kyle Pitts / Kyle Pitts Sr.) | practice_log.csv (NFL.com) and the ESPN roster spell suffixes differently. `gate.py`, `thresholds.py` and `verify.py` match pending/Questionable names with Jr/Sr/II/III/IV/V stripped (Dec 11 2026). |
| A final game has no grade | GitHub delayed/dropped the `football-grade` cron. | `football-weekly.yml` job `grade_catchup` (`football/grade_catchup.py`) dispatches the grader for final, ungraded games 4-96 h after kickoff (current + previous week). Manual: dispatch `football-grade` with `week`, `games`, `ncb_sync=apply`. |
| `Unknown column 'row_key'` on NCB `inactives` / `NCB SYNC FAIL` | Live NCB `inactives` has no `row_key` and names `window` `inactive_window` (Notte v1.1). | `ncb/tables.json` `ncb_drop` / `ncb_rename` / `ncb_natural_key`; `box/sync_duckdb_to_ncb.py` upserts on the natural key. Any NCB write error now turns the publish red after the slate push (`FOOTBALL ALERT: NCB sync failed`). |

### Pre-merge checklist

- [ ] `python3 tools/repo_market_scan.py` exits 0.
- [ ] `python3 tools/secret_scan.py . --git` exits 0 (no values printed).
- [ ] No new hit-rate tau, k, or "drop this leg" gate.
- [ ] Floors still come from `model_range.py`. A 0 floor is allowed.
- [ ] `publish_longest_ppr` still false.
- [ ] No Kalshi/odds field added under `football/`, `backtest/`, or `slate.json`.
- [ ] NCB target still the football instance.
- [ ] PR is open. `main` is untouched. Netlify production was not deployed.

## 7. Change log pointer and live deploy state (Dec 4 2026, 8:15 PM ET)

Dated change history is in `CHANGELOG.md` (newest first). Live dashboard (Tea Daddy site `36d4d633-e8b6-411c-a9a6-5f492192dba4`, `football-iq-dash.netlify.app`): production deploy `6b146bb4a07680520003ec65` = main `2df0b28` (PR #90 per-line Why these numbers, deployed Dec 5 2026 ~2:55 PM ET; CTO review: 0 numeric differences main vs PR on the same inputs, merged slate about 3.5 MB of the 6 MB function limit). Previous good deploys, newest first: `6b145bed1b626ef65a216ad1` (PR #88 queued slips, main `22049a4`), `6b12f2d1d63901b1951435ac` (PR #84, main `1172db8`), `6b124546568ea0bbecd0ff7a` (PR #83, main `a0aac0c`), `6b123aaa20ad7954feaac776` (PR #80). Roll back by POSTing `/api/v1/sites/<site>/deploys/<id>/restore` with the Tea Daddy token (name only: `/workspace/.secrets/netlify_teadaddy_token`).

Proven site-deploy method: fresh worktree of main, `npm ci --omit=dev` in `dashboard`, `node scripts/stamp-version.mjs`, prove every function zip that imports `@netlify/blobs` bundles it (zip-it-and-ship-it with `basePath: dashboard`), then once: `netlify deploy --prod --no-build --dir dashboard/web --functions dashboard/netlify/functions --site <id>`. Do not use `--build`. Smoke `/`, `/version.json`, `/data/slate.json`, `/api/slips`, `/api/kalshi-strikes`, `/api/market-flags`; restore on failure. Netlify deploys use credits: one deploy per batch, no retries.

Market activity panel (PR #83): Notte function `football-market-flags` id `0e06099c-d3e2-4470-96b6-69d925707814` (3 enabled schedules, run input names `netlify_token`, `mode`), writes Blobs `market-flags/market_flags.json`, read by `GET /api/market-flags`. Display only; `tests/test_market_flags_isolation.py` locks it away from projections. Details: `docs/MARKET-FLAGS.md`.

Data-gap fixes (PR #86, Dec 4 2026): the refit job runs `football/wayback_backfill.py` (Wayback CDX plus id_ captures of the ESPN trench page and the two Sharp pages only; 1 s between requests; fail-soft; no write token) and passes its file to `r21_bt.py --wayback`. Snapshots are stored by `asof_week` and read only for strictly later weeks. It is described as one-time but the step still runs each refit (Tue/Thu/Sun 6 AM ET); the result is also carried in `free_sources_snapshot.json` on the `football-metrics` branch. `opp_rush5` uses FTN `n_pass_rushers` for the same season, earlier games only. Upcoming-week `ol_out` comes from `football/injury_report.py` (Out/Doubtful plus ESPN suspensions). `football/transaction_picture.py` writes `transactions.json` for the post-inactives filter; a changed picture rebuilds a not-yet-kicked-off game once (`freeze_watch.transactions_reason`). Gotcha: games frozen before this merge have no stored picture, so the first changed-only window run after the merge rebuilds each not-yet-kicked-off game once; ESPN's list is a rolling 200 items, so an item rolling off can also read as a change.

Known gotchas: `dashboard/tests/kalshi_strikes_test.mjs` reports 1 failed of 95 on main (pre-existing); `tools/repo_market_scan.py` exits 1 on main (pre-existing, same files). Drive-mirror export: this repo as a git bundle; the Notte source is `code/notte/*/main.py`; no secret values are stored.


### Fix A: TD share v2 (Dec 5 2026)
Anytime-TD chance = calibrated v2 share model (`football/td_share.py`), called from `user_stats.py`. US['etd'] = -ln(1-p), so readers are unchanged. v1 is kept in US['etd_v1'] and inputs in US['td_v2']. Revert with env FIQ_TD_SHARE=v1. To refit: `backtest/fix_a_20261205/final_td.py` (nflverse pbp 2019 to the current week), then paste the weights into td_share.py. Backtest doc: backtest/FIX_A_TD_SHARE_20261205.md.
## Fix G (Dec 5 2026): factor layer on every line
- metric_state rows carry `core: {stat: bool}`. Non-core rows and full-distribution lines get METRICS_APPLIED records with `info_only: true` (mult 1.0, `mult_info` = would-be). `dist: true` marks full-distribution records, which never attach to published lines.
- Flags (football/rules/flags_override.json → metric_layer): `dist_lines` (compute and show), `dist_apply` (move the numbers; keep it off until a walk-forward test shows a gain).
- Evidence and the trench/defense audit: backtest/FIX_G_FACTOR_LAYER_20261205.md.

### Fix C: dist band 10/90 (Dec 5 2026)
full_dist.py widens the VOLUME_ALL 20/80 band to 10/90 (band_p10_p90) so unpublished lines match published lines and the probability anchors. Fix B (coverage widening) was backtested and held: backtest/FIX_B_BAND_20261205.md.
### Fixes D/E/F (Dec 5 2026)
See docs/FIX_DEF_20261205.md. rush+rec median is now the sum of the published rush and rec medians (last step of volume.capped()).
## FIB-8 (2026-12-10, Grok Bot, PR only)

- Kalshi strike picker (`dashboard/netlify/lib/kalshi_strikes.mjs`, `GET /api/kalshi-strikes`): the 10 `STAT_SERIES` fetches run in parallel via `Promise.all`; pages of one series stay serial. Test: `TZ=UTC node dashboard/tests/kalshi_strikes_test.mjs`.
- Gameday-report sources already point at Tea Daddy site `36d4d633-e8b6-411c-a9a6-5f492192dba4` (PR #79 merged).


Dec 10 2026: dashboard site deploys now go through GHA workflow `dashboard-site-deploy.yml` (dispatch with `confirm=DEPLOY`, secret name `NETLIFY_TOKEN`). Never deploy the site from the box.


### Anytime-TD range (FIB-31, Dec 10 2026)
Display-only 10th/90th range for the anytime-TD chance on full-distribution lines. Fields: `td_floor`, `td_ceiling`, `band: p10_p90`, `td_range` (inputs and per-step arithmetic). Built in `football/td_share.py::p_range` from `US['etd_why']` (team points, FG, TD mix) and the model's game-total SD (`dashboard/full_dist.py::resolve_total_sd`: `--total-sd`/`FIQ_TOTAL_SD`, else graded SD from the football duckdb, else 13.7). Only team-points uncertainty is modelled; shares and pass/rush mix are held fixed (flagged in the write-up). Never changes `td_prob`, picks or grading. Roll back by reverting the PR.

## 2026-12-10 — FIB-32: 2+/3+ TD No boxes, collapsed players/lines, smaller mobile fonts (PR #125, eaf62dc)

- `dashboard/web/app.js`: `picksFor` renders six TD boxes: Yes/No for 1+, 2+ and 3+ TDs. `td_multi_no` = No, under n TDs = 1 − Poisson P(TDs ≥ n). Player cards are `<details class="player">` and stat lines `<details class="line">`. No `open` attribute and no storage, so everything starts collapsed on every load.
- `dashboard/web/style.css`: FIB-32 mobile block (≤600px): smaller fonts (12–14px), pick boxes min-height 44px.
- `dashboard/netlify/lib/draft.mjs`: keeps the TD threshold 2/3, and uses tier `td_multi_no` for under.
- `football/line_why.py`: adds "## 2+ and 3+ TDs: Yes and No". This text is generated at publish time, so it appears only after the next publish rebuild.
- Trade bot (trading-system PR #18): Poisson pricing for x = 2/3. Source only, not deployed to Notte.
- Undo: revert #125 / restore deploy 6b1b0b18ebe62489ef38af1f.

## 2026-12-10 — FIB-32b: collapsed game-bets block, Why button ≥36px

- `dashboard/web/app.js` `renderGameBets` returns `<details class="game-bets">` with summary `.gb-head` (matchup + total prediction). No `open` attribute, no storage.
- `style.css` FIB-32b block: mobile `.gb-sec .stat`, `.ou-thr` 13px; `.why-btn` and `.why-btn.why-line` min-height 36px.
- Undo: revert the PR.


## 2026-12-10 — FIB-33: game-line widths, all Kalshi strikes, both-team spreads
- `dashboard/game_bets.py`: `game_total_sd` (per-game total SD; steps in `game['sd_math']`), `total_strikes`, `spread_grid`, `attach_game_bets(games, total_sd, total_sd_n, ctx, listed)` sets `total_sd`, `margin_sd` (flat 13.5), `sd_math`, `strikes_source`, `bets` per game.
- `dashboard/game_sd_coef.json`: coefficients + backtest summary. Refit: `python3 football-db/backtest/game_sd_backtest.py --out-coef /tmp/coef.json --out-report docs/audit/GAME-SD-BACKTEST.md` then copy the trimmed fields (see the file's `_note`). Ship a new shape only if it beats flat out of sample.
- `dashboard/kalshi_game_strikes.py`: public read-only Kalshi `/markets` for KXNFLTOTAL and KXNFLSPREAD; returns strike values only. Fail-soft → model grid. `export_slate.py --no-listed-strikes` skips it.
- `dashboard/export_slate.py`: `_why_sources` (WHY.json paths, loaded once), `game_sd_context` (dome + model forecast wind per game), game-line write-ups rendered directly and `bets_why` copied from the explain copy.
- Slate key names avoid the no-market guard words (no "spread"/"odds" keys): `total_sd`, `margin_sd`, `sd_math`, `strikes_source`.
- Trade bot (Notte 0446f45f) prices game legs from the slate's `model_p` (its `p_at_least` returns None for game stats), so it picks up the new widths without a deploy. Spread matching is exact strike + `market_side_team == leg.team`, so underdog rows (team = underdog) match that team's market. Not changed. Gotcha: a snapped total leg keeps the requested line's model_p (pre-existing; exact strikes now exist for every listed total).
- Gotchas: margin/winner per-game width failed the backtest (kept flat); QB status/volatility is not an input yet; widths only move about 13–15 points.

## 2026-12-10 — FIB-34: QB volatility for game-line widths (tested, not shipped)
- Harness: `football-db/backtest/game_sd_qb_backtest.py` (imports `game_sd_backtest.py`); report `docs/audit/GAME-SD-QB-BACKTEST.md`; result block `qb_volatility_fib34` in `dashboard/game_sd_coef.json`.
- Total: tie with current (NLL diff -0.00007, SE 0.00097) and worse on real 2026; margin: worse NLL. Nothing shipped; write-ups say "tested, not used" with numbers.
- Gotcha: historical starter = games.*_qb_id (actual starter); production would need the projected starter from the QB notes mapped to gsis ids. Not built because nothing shipped.

## 2026-12-10 — FIB-35: open-state preservation, accordion, Keep sections open
- `dashboard/web/app.js`: `OS` state + `osCapture` / `osRestore` (called around the board rebuild in `renderBoard`), `osAccordion` (capture-phase `toggle` listener; toggle does not bubble), `osWire` (toggle `#fKeepOpen`, localStorage `fiq_keep_sections_open`).
- Stable keys required on every board `<details>`: add `data-*` when adding a new collapsible and list it in `OS_KINDS`.
- Gotchas: closing a parent `<details>` does not close child `<details>` in the DOM; we explicitly close children so reopening starts collapsed. Test: `dashboard/tests/open_state_test.mjs`.


## Quick slips (Dec 16 2026)
`dashboard/web/autoslip.js` (pure `autoBuild()` + UI, test `dashboard/tests/autoslip_test.mjs`). Tiers by model chance (`legP`): high >= 0.78 (highest listed strike), medium 0.55-0.78 (nearest 0.66), low 0.30-0.55 (highest chance). Stacks: shootout (total >= 47), script (|margin| >= 6), weather (forecast sentence: very windy, >= 60% rain/snow/storm, <= 25°F; domes skipped). Kalshi strike feed = availability only; feed not loaded -> nothing built. v1.1 (Dec 18 2026): candidates are Yes (over) and No (under) on every listed strike, one leg per stat line; High picks the hardest leg that clears (lowest chance >= 0.78: Over on the highest strike or No on the lowest); stacks stay Overs. `splitLegs()` cuts a tier into parts of <= 100 legs and ~50 KB (estimated from the `buildSlip` leg shape), highest chance first, named `(i/N)`, because `/api/slips` and `/api/slip-draft` refuse bodies over 64 KB (a 347-leg Medium slip failed). A 401 from `/api/kalshi-strikes` sets `S.marketsState = "auth"` and Quick slips ask for the slip passcode. Scope = all not-kicked-off games (<= 2 legs/game) or `F.game`. v1.2 (Dec 19 2026, James: "all quick slips even the game scripts need to have the best option of yes over or no under"): Medium and Low call `chooseBest()`: `leanSide()` takes the side the model favors on the line (Yes if the model's Yes chance at the listed strike closest to 50% is >= 0.5, else No), the tier's rule picks the strike on that side, and only if that side has nothing in the tier does the other side count. High is unchanged (harder leg of either side). Stacks pick each leg on the side the script calls for: weather adds No on both QBs' pass yds; shootout adds No on both teams' rush att; lopsided adds No on the favorite's pass att and the underdog's rush att (0.55+ legs). Why Medium/Low leaned Yes before: graded p_pred is above 0.5 for most stats, so with "nearest 0.66" / "highest chance" the Over at the projection strike usually won. Simulated 28-game slate (p_pred 0.58, 2-step strike ladder): Medium went from 185 Yes / 135 No to 159 / 161; Low 158 / 171 -> 157 / 172; High unchanged 152 / 177. v1.3 (Dec 19 2026): Kalshi refused two single-game High chance slips (42 / 29 legs) with 400 `duplicated_legs` (Swift U60 rec yds + U40 rush yds already guarantee U120 rush+rec). Kalshi combo codes (API docs): `duplicated_legs`, `conflicting_leg_outcomes`, `invalid_market_combination`, `invalid_parameters` (leg count, No on a Yes-only event, per-event limits, closed markets); legs are re-validated on every create. `dashboard/web/kalshi_combo.js` (loaded before slips.js; `globalThis.__FIQ_COMBO`) propagates whole-number bounds per player (rush+rec = rush + rec yds; completions + INT <= att; pass TD <= completions; zero catches/carries/completions -> zero yards; all >= 0) and flags any leg the other legs decide; game lines allow one winner-or-spread leg per game. `sendBlocker` refuses such combos; `autoBuild` runs `comboFilter` on stacks and `sizeTier()` on tiers: best legs first, `AUTO_CAPS` = 1 leg per player, 3 per game (all-games scope), stop before the combined chance falls under `tier.combo` (0.30 / 0.10 / 0.03), min 2 legs. `res.tiers[k].pool` keeps every qualifying pick.
v1.4 (Dec 19 2026, CTO Bot): replaced one-leg-per-player / 3-per-game / 30%-10%-3% combined-chance caps with one-leg-per-player-per-stat-category dedup (same player allowed across different categories; same player + same category blocked in both `autoslip.js` `sizeTier()` and `kalshi_combo.js` v1.1 `comboConflicts()`), kept all qualifying Kalshi-valid legs (split via `splitLegs()`), and wired `"anytime TD": "KXNFLTD"` into `kalshi_strikes.mjs` (`STAT_SERIES`), `kalshi_strikes.mts` (`v2:` cache sig), `app.js` (`liveStrikesFor`), `autoslip.js` (`AUTO_STATS` + `td_yes`/`td_no`/`td_multi`/`td_multi_no` tiers), and `kalshi_combo.js` (`KC_STATS`) so 1+/2+/3+ TD Yes and No legs populate.


## R23 learned model (live Dec 16 2026)
- Code `football/r23_model.py`; refit `.github/workflows/football-r23-refit.yml` (Tue/Wed/Thu/Sat/Sun ~8 AM ET + dispatch) -> `r23_state.json` on football-metrics.
- `thresholds.py` `_r23()` replaces the prediction for `r23.stats` when the state week = week.json. The range scales by new/old; the ratio guard is 0.5-1.8. No row -> old path.
- Off switch: `rules/flags_override.json` `r23.enabled=false` (merge to main).
- If the state is stale (refit late), the build silently uses the old path; check the publish log line `R23 learned model: ON/off (...)`.


## CTO-114 (Dec 16 2026): Claude PR #159 handover record

- PR #159 merged as `0db97b02`: `docs/SYSTEM_MAP.md` (start here) and the weekly NCB football backup (`ncb-backup.yml` -> `ncb-backup` branch, run 49805746524 success, 11/11 tables). No site deploy (latest site deploy stays `6b220bf624d10b9a8b4c5b71`).
- James (Dec 16, t1183s4809) answered "Yes, back them all up" for the other NCB databases. Built by Grok CTO in the **private** repo `xilb51x/box-backup-20261121`: workflow `ncb-backup-all.yml` + `checks/ncb-backup-all/ncb_backup_all.py`, weekly Wed 5:17 AM ET + manual dispatch, writes gzipped JSON + MANIFEST per database to that repo's `ncb-backup` data branch (secret-looking columns dropped). Details and run results: that repo's `checks/ncb-backup-all/README.md` and CHANGELOG. First backup: branch `ncb-backup` commit `7c6409f2acca79f7517c6f534aefc9a507a9a963`, 13/13 databases, 87/87 tables, 295,868 rows. The weekly Actions schedule cannot start yet: private-repo Actions are billing-blocked (run 49820032211).
- Not stored in this repo because `xilb51x/football-iq` is public and the other databases hold private project data.
- Mirror: `docs/SYSTEM_MAP.md` and `CHANGELOG.md` copied to NCB `778050_opsshareddb.reports`.

## Backups (Dec 16 2026)
- NCB football tables -> `ncb-backup` branch weekly (`ncb-backup.yml`, `ncb/backup.py`; secret columns dropped). Restore: read `<table>.json.gz` and re-insert with `ncb/client.py` (`create`).
- DuckDB + betting-db -> release `football-state-latest`. Model states -> `football-metrics`. Grades -> `football-results`.

## Quick slips High chance Yes / No (Dec 19 2026)
`tools/quickslip_split.mjs <slate.json> <kalshi-strikes.json> [game_id]` prints each tier's Yes/No split with the page's own code (read-only). Live Week 15 (v1.4): High 73 Yes / 599 No because only 93 of 774 lines have a Yes strike at 78%+ (Kalshi's lowest strike is above the floor on 507 lines) while 689 have a No at 78%+. A favored-side-first rule for High was tried and gave fewer Yes (43); not shipped. Rules kept: no leg cap or combined-chance cutoff without James's word; prices never read.
## Week 15 QB fallback (Dec 19 2026)
`gen.py` `sched_qb_fallback()` now also runs when the team's QB note came from `qb_notes_auto.py` (`_auto_qb_note()`: source text names the ESPN depth chart and site.api.espn.com), not only when there is no note. Order: nflverse schedule QB if he passes the gate, else `recent_passer_fallback()` (latest-week, most-attempts passer for the team who passes the gate). Hand notes are never overridden; no gate-passing QB still stops the build. Cause: MIA Malik Willis on IR (Dec 11) stayed on ESPN's depth chart; the gate removed him and the publish stopped.

## Dec 20 2026: JAX didNotPlay + High chance Yes
`qb_reconfirm.decide_team`: when the team has no ESPN starter flag, a QB's game-roster didNotPlay alone no longer makes him inactive; it needs the ESPN injury report (Out/Doubtful/IR) or the manual --file list (Week 15 JAX: Ewers was listed didNotPlay pre-game but started). Quick slips v1.5: High takes Yes whenever a Yes strike clears 78%, No only otherwise (James, Dec 20). `qb_notes_auto.py` also skips QBs in the ESPN roster IR/out, suspended or practice-squad groups (`roster_out_names`, ROSTER_URL), so a depth chart that still lists an IR QB (MIA Willis) no longer writes him.

## Dec 20 2026: live slate refresh + Quick slip re-pick
`app.js` v1.1 `checkSlate()` runs every `SLATE_POLL_MS` (120 s): GET `/data/slate.json?meta=1` (slate.mts returns generated_at/export_version/week/dist only); if the signature changed, GET the full slate, `applySlateData()`, then `__FIQ_AUTO.autoRefreshSlips()`. autoslip v1.6 stamps `sl.auto_sig` when it builds a slip; `autoRefreshCore()` re-picks only open slips whose legs still equal `auto_sig` and whose name parses (`parseAutoName`: "<tier label> · <all games|AWAY@HOME>[ (i/N)]" or "Stack: <kind...> AWAY@HOME"). Slips synced from another device without `auto_sig` are not re-picked.

**Freshness display (Dec 20 2026, app.js v1.2, freshness.js v1.0, autoslip v1.7).** `freshness.js` exports `__FIQ_FRESH` (pure): `etMs` (no-offset times are Eastern), `clock`, `gameFresh(g, slate, now)` (after-inactives = `frozen` and model_version contains `post_inactives`; time = `frozen_at_et` when frozen, else slate `generated_at`; stale = not kicked off and ≤`STALE_BEFORE_MIN` 75 min to kickoff without the after-inactives update), `slateFresh(slate, games, lastCheck, now)` (also stale when the last good check is older than `PAGE_STALE_MS` 6 min), `slipFresh(games, slate, now)`. `app.js renderFreshness()` writes `#freshness` on load, after each `checkSlate()` and each minute; `S.lastCheck` = last good meta check. `slips.js slipFreshNote()` adds the line above Send; autoslip stamps `sl.auto_at` (ISO) when it builds or re-picks. Display only: Send is never blocked by it.



## Dec 28 2026: chance model backtest, NCB backfill, postgame ingest, kickoff lineup gate, playoff stakes
Recorded by Grok CTO on Dec 29 2026 from the Dec 28 CHANGELOG and docs/CLAUDE_HANDOFF.md. Details stay in CHANGELOG.md.

- **Chance backtest (~12:30 AM ET).** `backtest/chance_2026_only.py` 1.2 scored every 2026 week 1-16. The live 5-season chance model stayed: Brier 0.1292 over weeks 1-16, and 0.1288 vs 0.1297 for 2026-only on weeks 2-16. No model change. Medium-band under fixes were not shipped.
- **NCB backfill (~1:00 AM ET).** New footballdb table `backfill_lines` and `tools/ncb_backfill.py` 1.0 loaded 38,029 rebuilt projection lines (R23 walk-forward 2022-2026 plus 2026 weeks 1-3). `.github/workflows/football-backfill.yml` runs Tue 9:47 AM ET.
- **Postgame ingest (~6:45 AM ET).** `football/grade_catchup.py` 1.1 is due 3.5 h after kickoff, at most one dispatch per 40 min. `.github/workflows/football-postgame.yml` runs every 20 min from noon to 3 AM ET. Grade runs back up published lines to NCB `backfill_lines` when ncb_sync=apply.
- **Kickoff lineup gate (~9:30 PM ET, PR 212, main edc0418).** `dashboard/netlify/lib/slips.mjs` 1.2 refuses a slip from 45 min before kickoff until kickoff unless its games were re-checked in the last 20 min (422 lineup_not_checked). `football/postinactives.py` 2.1 writes the check stamp. `box/sync_duckdb_to_ncb.py` 2.1 scopes the window sync so it cannot delay the next check.
- **Playoff stakes (~10:30 PM ET, PR 213, merged 83f99ce).** `football/playoff_stakes.py` 1.0 tags locked / clinched / must_win / alive / out. Shipped only as Quick slip rules in `dashboard/web/autoslip.js` 2.2 `stakesKeep`: locked team no legs; clinched team in week 18 no Yes legs; must-win team no No legs at 55%+. The projection multiplier failed the keep rule and was not shipped. `dashboard/export_slate.py` adds `games[].stakes` (export 2026.12.28-stakes1). `app.js` 1.6 shows a badge. Dashboard deploy run 52527249588 on 83f99ce succeeded; live autoslip.js is AUTO_VERSION 2.2 and app.js is APP_JS_VERSION 1.6. A later dashboard deploy, run 52527462093 on edc0418 (PR 212), left those versions in place. The live `/data/slate.json` on Dec 29 2026 8:11 AM ET was still week 16, export_version 2026.12.22-chance22, with no games[].stakes. The next football-publish is the check for week 17 stakes. Expected week 17 tags when built: must_win PIT, NE, CLE; no team locked. Those tags can shift after MNF NYG@DET.

**Cushion rule (Dec 31 2026, autoslip 2.5; slip grader 1.1).** A hit (James's definition) is the stat landing past Kalshi's strike on our side. Cushion = (prediction - strike) / (ceiling - floor) for Yes and (strike - 0.5 - prediction) / (ceiling - floor) for No, from the line's published floor / prediction / ceiling. `autoBuild` leaves out High and Medium candidates (model chance >= `AUTO_CUSHION.fromP` 0.55) with cushion < `AUTO_CUSHION.min` 0.20 and counts them in `res.cushion_left`; Low legs and lines with no range are kept. `netlify/lib/slip_grades.mjs` 1.1 adds `props` and `cushion` tables to the weekly report (private Blobs store slip-grades) so the rule is re-checked every week in plain code. Evidence is private: box-data-mirror `notte/football-trade-bot/reports/KALSHI_LEG_GRADES_20261231.md`.
