# Stage 3: free football-only sources in the R21 metric layer

Code: `football/free_sources.py`, wired by `backtest/r21/r21_bt.py` (runs only in the GitHub Actions `football-metrics-r21` refit).
Tests: `tests/test_free_sources.py` (offline: mocked HTTP / HTML / parquet), plus sync tests in `tests/test_sync_stage2_metrics.py`.

Rules for every source: football data only (URL allowlist, column / key whitelists, `no_market_guard` + the repo BAN regex on every frame and key),
walk-forward (a game only reads rows strictly before it; league means are earlier-weeks-only), shrunk, fail-soft (0.0 when a feed is missing or its
schema drifts, recorded in `metric_state.json -> free_sources.status` and `R21_RESULTS.md`), no hit-rate target or gate (floors/ceilings stay the fixed
p10/p90 model range), no secrets, no accounts.

| # | Source | Features (R21 FEATS) | Walk-forward rule | Fail-soft |
|---|---|---|---|---|
| 1 | nflverse `nextgen_stats/ngs_rushing.csv.gz`, `ngs_receiving.csv.gz` | `ngs_ryoe`, `ngs_box8`, `ngs_ttlos`, `ngs_sep`, `ngs_cush`, `ngs_yacoe`, `ngs_aysh` | weeks `< target week`, volume-weighted, shrunk k=15..40 to the earlier-weeks league mean; `week==0` aggregate rows dropped | 0 when the player has no earlier row or the file is missing/changed |
| 2 | ESPN trench win-rate article (weekly, polite, strict table schema) | `ol_pbwr`, `ol_rbwr`, `opp_dl_prwr`, `opp_dl_rswr` | latest snapshot "Through Week N" with N `<` the game week, as deviation from the league | last-good history (seed + `football-metrics` branch + NCB backup); held at 0 until enough weeks exist (coverage gate, see below) |
| 3 | SportsDataVerse release assets, direct URLs (never the GitHub API listing): `nfl_ngs_gamecenter_pass_rushers`, `espn_nfl_depthcharts`, `espn_nfl_adv_defensive`, `espn_nfl_adv_situational`, `espn_nfl_adv_player_usage` (+ `espn_nfl_team_tendencies` validated, context only) | `opp_havoc`, `opp_blitz_ngs`, `opp_qbsep`, `opp_front34`, `sit_third`, `sit_rz`, `pu_3d_oe`, `pu_rz_td` | earlier games only (rolling 10, shrunk); depth-chart base front from the latest snapshot strictly before kickoff | per-asset schema check; 0 on failure |
| 4 | nflverse `pbp_participation` of the PREVIOUS season: 11/12/21 personnel, Cover 1/2/3/4, man, 5+ rushers | `pers11`, `pers12`, `pers21`, `opp_man`, `opp_cov3`, `opp_cov4`, `opp_rush5` | prior shrunk to league (150 plays), blended with live 2026 proxies (snap-count WR/TE/RB on field; defense decays to the league) as `(6*prior + sum live)/(6+n)`; only season-1 priors are read | last-good priors from the snapshot; 0 when none |
| 5 | Sleeper public API `players/nfl` (fetched at most once per run) and `projections/nfl/<season>/<week>` | none (context only): injury body part on the player rows, football volume projection in the snapshot | n/a (never fitted or applied) | context omitted |

The Sleeper players payload contains market-ID keys (`kalshi_id`, `oddsjam_id`); the whitelist drops them and the dropped names are listed in `rejected_fields`.

## Honest limits
- True 2026 play-by-play personnel and coverage shells are not published until after the season. Item 4 is a prior plus proxies, not those shells.
- ESPN trench win rates are team-level (not PFF player grades) and have no free history before the 2026 weekly snapshots.
- **Sparse-feature gate (`coverage_gate`).** A feature enters the fit only with at least `min_rows` completed rows that have real data (team features `TEAM_MIN_ROWS=160`, i.e. five full league weeks of 32 team rows; player features `MIN_ROWS=200`). Coverage (`min_cov` 0.5 for team features) is measured inside the feed's own active window: from the first week where the feed has data onward, so a 2026-only feed is judged on 2026 rows and not diluted by 2021-2025 rows it never covered. Anything failing the gate is zeroed on every row (inert in the ridge). `opp_front34` (2026 depth charts) self-enables as soon as it has 160 rows; the four ESPN trench features (first snapshot: week 12, so rows with data start at week 13) self-enable once 160 completed rows follow the first snapshot, i.e. after about five completed league weeks (roughly week 17). Rows before the feed starts are neutral 0.0 in the fit.
- **Player coverage is honest.** `pu_*` and `ngs_*` coverage counts only rows where the player had a real earlier row in the feed (`player_features(..., with_history=True)`); a rookie or unqualified player's neutral 0.0 is a zero-fill and is not counted. Player features gate on the row count only (`min_cov=0`), because unqualified rows are legitimately neutral. `R21_RESULTS.md` shows coverage, rows with data, window start and active per feature.
- **Outage fast-fail.** The fetcher has a run-wide deadline of 10 minutes (each attempt's timeout is capped to what is left) and trips a host after 3 consecutive hard failures (retries exhausted, network/5xx/empty body; a 404 is an absent file and does not count). Everything skipped stays neutral or falls back to last-good, so an upstream outage cannot run into the 120-minute refit timeout. Response bodies are read in chunks and dropped at the size cap, never buffered unboundedly.
- Adding features does not by itself prove better numbers. The weekly refit reports out-of-sample gain per feature in `R21_RESULTS.md` and the existing shrink / cap rules (10% layer cap, 25% shared cap) still bound every move.

## Data flow (GitHub Actions only)
`refit` (no write token): checks out the `football-metrics` branch to `_lastgood` (fail-soft), fetches the feeds, fits, uploads `free_sources_snapshot.json` in the artifact.
`publish` (main only): adds `free_sources_snapshot.json` to the data branch. `ncb_sync` (main only): backs the three snapshot parts up to the existing `source_snapshots` table (`dataset=free_sources`) with the same chunking and circuit breaker. No new NCB table, no new secret.
