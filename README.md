# Football IQ Bot — NFL projection model, database, backtests and automation

Private repo for James's (Agent J) NFL projection work by Football IQ Bot: the live model, the football-only DuckDB
cycle (update / predict / grade / review), every backtest method and report, the docs and the football knowledge base,
plus Notte functions and a NoCodeBackend (NCB) layer for the operational tables.

GitHub: https://github.com/xilb51x/football-iq  ·  Notte functions (schedules off): see `code/notte/FUNCTION-IDS.json` — nightly `524e564d-056a-4809-ba58-18927d805893`, inactives `ead7ad7f-2bfc-40a8-87f3-cbcb0154766b`, weekly-review `ced6c117-8822-4920-af3f-12b5e0f84d65`, daily-done `a103cab1-792e-4d2b-8188-19647d7d7553`  ·
NCB instance: `<dedicated football instance — CTO>`
Dashboard Queued slips (several shared draft slips, bot loader; Slip tab UX v1.3 row toggle, quick Submit, Copy/Merge into, PR #178; v1.7 bulk edit: "All N slips" bar sets Paper/Live and stake on every open slip, Dec 31 2026): `docs/QUEUED-SLIP.md`. Per-line "Why these numbers" with the arithmetic and a math check: `docs/PLAIN-WRITEUPS.md` (audit report: `docs/audit/`).

**New here (person or AI)? Start with `docs/SYSTEM_MAP.md`:** every code area, data store and backup, scheduled job, data source, the current model state and open items on one page.

## Hard rules (read first — full text: knowledge/RULES.md; takeover runbook: docs/KNOWLEDGE_TRANSFER.md)
- **No betting or line data, ever** (James, Oct 27 2026): never look at, test, cite or use spreads, totals, odds,
  DraftKings, market lines, Kalshi prices or Linemate in projections, backtests, survivor picks or messages. Bet slips and
  their results are betting data too: model reviews use only our graded projections vs box scores (Nov 17 2026). Guards:
  `football/market_guard.py`, `football-db/no_market_guard.py`; Notte strips ESPN odds keys; the NCB sync aborts on a banned column.
- Model changes only through the walk-forward **keep rule** and `model_flags.json` off switches.
- No automation on James's own computer; no secrets in git (keys = Notte run variables / box env, names only).

## Layout
| path | what |
|---|---|
| `football/` | live model: `run.sh` pipeline (gate -> gen -> volume -> user_stats -> thresholds -> slate -> published_sync -> verify), injury/inactives/weather/order fetchers, Elo pick, TD model; `config/` (model_flags.json, output_flags.json, venue/order overrides, week.json, lg.json, mods73.json), `rules/rulebook.md`, `audit/`, `notes/` (QB notes; `week<N>_auto.json` = game-day auto starter swap from `qb_reconfirm.py`, merged by `notes_lib.py`), `survivor/used.csv` |
| `football-db/` | DuckDB cycle: `update.py`, `fetch_nflverse.py`, `predict.py`, `grade.py`, `game_script.py`, `review.py`, `pred_lib.py`, `no_market_guard.py`, `book_features.py`, `floor_hitrate.py`, `gen_docs.py`, `inventory.py`, `fdb` query CLI, docs (README, SCHEMA, FIELDS-FOR-CTO, QUALITY, INVENTORY, LINEMATE-NOTE), `backtest/` (baseline) |
| `backtest/` | backtest scripts and reports: IMPROVE_ROUND*, HYPOTHESES (redacted, see docs/EXCLUSIONS.md), LOG, REVIEW_*, CATEGORY_HIT_RATES, FOOTBALL_MECHANISM_AUDIT, FLAG_LIVE, TRIPLET_*, VARIANCE_ANALYSIS, week reviews, round folders |
| `code/notte/` | 4 Notte functions (`main.py` + `VERSION.txt` + `schedule.json`, all disabled), `_src/` + `_shared/` + build script |
| `ncb/` | NCB table definitions (`tables.json`), box client (env-only keys) |
| `box/` | box runners: `nightly_fallback.sh`, `refreeze_post_inactives.sh`, `sync_duckdb_to_ncb.py`, `pull_reports.py` |
| `ops/box-scheduler/` | reference copies of the CTO's current box jobs (`football_cycle.py`, `football_update_gate.sh`) |
| `dashboard/` | Over/Under pick board on our frozen projections -> slip -> trade bot intake (`dashboard/README.md`, `slip.schema.json`); `export_slate.py` (2026.12.18-p2.1) builds `data/slate.json`, now with each game's team lines and game props |
| `tools/` | `repo_market_scan.py` (run before every push; exit 0 = clean); `writeup_math_count.py` v1.3 (counts write-up lines whose math does not add up or does not end at the published number; run by `football-writeup-audit.yml`); `gate_audit.py` v1.0 (P1: gate removals by reason, removed starters, published lines for Out/Doubtful/IR players; `--strict` fails on any); `feed_check.py` v1.1 (P2: HTTP status and newest week of every 2026 nflverse feed the model reads, and which metrics lose their feed) |
| `docs/` | SYSTEM_MAP (start here), KNOWLEDGE_TRANSFER (operator takeover), CLAUDE_HANDOFF (Claude → Grok CTO handoff log), ARCHITECTURE, NCB-SCHEMA, ROUTINES (saved Grok routine prompts), EXCLUSIONS, SCHEMA, FIELDS-FOR-CTO, QUALITY, INVENTORY |
| `knowledge/` | RULES.md, rulebooks (football-iq-bot*.md), team docs (SOP, KPIs, routine review, library list, model notes, handoff README) |

Kickoff times (Dec 11 2026): every `football-publish` run syncs kickoffs from the ESPN scoreboard into
`football-db/kickoff_overrides.json` (`football/kickoff_sync.py`) and applies them to `sched.csv` and duckdb `games`
(`football-db/apply_kickoff_overrides.py`), so NFL flex moves reach the slate, freeze and post-inactives windows.
Grading after each game (Dec 28 2026): `football-postgame.yml` (every 20 min, noon-3 AM ET) and `football-weekly.yml` job `grade_catchup` run `football/grade_catchup.py` 1.1, which dispatches `football-grade` for each final game left ungraded 3.5+ hours after kickoff. Each grade run backs that game's lines and results up to NCB `backfill_lines` (`tools/ncb_backfill.py` 1.1); `football-backfill.yml` (Tue 9:47 AM ET) is the weekly catch-up. The week's review: `tools/miss_review.py` ("Why we missed", every grade run) and the dashboard slip grader (`/api/slip-grades`).

**Playoff stakes (Dec 28 2026).** `football/playoff_stakes.py` 1.0 tags each team entering a week as locked (in, seed settled), clinched, must_win (a win moves its playoff chance 30+ points), alive or out, from final scores only (coin-flip simulation of the rest of the season, simplified NFL tiebreakers). The slate export puts both teams' tags on `games[].stakes` (export `2026.12.28-stakes1`; off: `FIQ_PLAYOFF_STAKES=0`), the game card shows a badge (app.js 1.6), and Quick slips (autoslip.js 2.2) leave out every leg on locked teams, Yes legs on clinched teams in week 18 and No legs at 55%+ on must-win teams. Evidence and what did not hold: `backtest/LATE_SEASON_FACTORS_20261228.md` (`backtest/late_season_factors.py`). Projections are unchanged.

**Slate pushes never shrink the slate (Dec 11 2026).** A refresh or push only rebuilds some games. `push_slate_netlify.py` keeps every other same-week live game as it is, frozen or not. Set `SLATE_DROP_GAMES` to remove a game deliberately. Pending/Questionable name matching ignores Jr/Sr/II/III/IV/V suffixes.

**Trade bot (Dec 12 2026).** Dashboard slips start the Notte trade bot through the doorbell (`lib/trade_bot_kick.mjs`). The 3-minute cron is gone; 5 after-game runs a week settle finished slips.

## Running the cycle (box; /usr/bin/python3 has duckdb)
The scripts were copied as-is and keep their box paths: model files in `/workspace/football`, DB at
`/workspace/football-db/football.duckdb`. Override the DB with `FDB=/path/football.duckdb` (football-db scripts). The DB
file is runtime data and is **not** in git; rebuild it with `update.py --full`.
```
cd /workspace/football && /usr/bin/python3 data_refresh.py                 # refresh football/ inputs (market columns stripped)
cd /workspace/football-db
/usr/bin/python3 update.py --full                  # full rebuild 2005-2026
/usr/bin/python3 update.py --week 8                # weekly upsert (re-download 2026 files) + guard + backtest_lines
/usr/bin/python3 update.py --week 8 --light        # injuries / inactives / weather / ESPN snapshots only (~5 s)
cd /workspace/football && ./run.sh --pub week8     # build + publish the slate (PUBLISHED.json)
./run.sh --window snf --pub week8                  # per-window official-inactives rebuild (~90 min before kickoff)
cd /workspace/football-db
/usr/bin/python3 predict.py --week 8               # freeze not-yet-kicked-off games (already frozen = SKIP)
/usr/bin/python3 predict.py --game 2026_08_CHI_SEA --model-version live-<sha12>_post_inactives --source /workspace/football/week8/PUBLISHED.json
/usr/bin/python3 grade.py --week 8 [--tuesday-report]
/usr/bin/python3 game_script.py --week 8
/usr/bin/python3 review.py                         # -> /workspace/football/backtest/REVIEW_<date>.md
/usr/bin/python3 no_market_guard.py football.duckdb   # exit 0 = clean
fdb "select * from team_log('GB',2026)"            # read-only query CLI
```
Wrappers: `box/nightly_fallback.sh [WEEK]` (update -> guard -> grade -> game_script -> review on Tue -> NCB sync),
`box/refreeze_post_inactives.sh WINDOW [WEEK]` (R19: runs `postinactives.py --window`; `MANUAL=<csv>`; never `--force-late`). Both take `FOOTBALL_ROOT`,
`FOOTBALL_DB_DIR`, `FDB`, `PY`, and `DRY=1`.

One game's bad input no longer stops the rest (Dec 21 2026, `football/game_isolate.py` v1.0): `postinactives.py` v2.0 and
`refresh_changed.py` v2.0 run the team-scoped steps (QB re-confirm, stale-QB gate, official inactives, roster gate, gen) for
all games first; if that fails, each game is tried alone and only the games that fail alone are dropped. Dropped games keep
their previous numbers, are not frozen, and are retried on the next 15-minute window tick. Drops go to
`/tmp/out/dropped_games.txt/.json`; `football-publish` writes a `gh:publish-alert` row for them (run stays green). An inactive
list that is simply not out yet more than 75 minutes before kickoff is logged as WAIT, not an alert (Christmas and Saturday
windows hold games hours apart). A failure that only happens with all games together still stops the whole run, as before.
The Tuesday full build (`run.sh --pub`) does the same through `python game_isolate.py --step ...` (v1.1): a game whose
stale-QB gate, roster gate or gen fails on its own is left off the slate with an alert, and the next injury refresh rebuilds
it and appends it (`window_merge.py` v1.1 "MERGE ADD").

Write-up no-market check (Dec 13 2026): `football/explain.py` loads `football-db/no_market_guard.py` once per process
(`FOOTBALL_DB`, sibling `football-db/`, or `/workspace/football-db`) before writing WHY.json. It used to re-import per value, which hung
post-inactives window publishes (see CHANGELOG Dec 13).

Chance at the prediction (Dec 21 2026, cal v2): `export_slate.py` p_pred counts only graded lines predicted above 0
(a line predicted 0 always "hits"), when there are 30+ of them. This fixed "1+ INT" showing ~84% for every QB. See
`backtest/CAL_V2_ZERO_PREDICTION_20261221.md`.

After each game, `football-grade` (dispatched by `football-weekly` grade_catchup) checks the numbers published before kickoff against what happened. The dashboard shows it: a "Results check" line at the top and "checked vs actual" on each final game (`/data/grades.json`, display only).

Quick slips (`dashboard/web/autoslip.js` v2.1, Kalshi combo check `dashboard/web/kalshi_combo.js` v1.1): buttons above the board build a new slip from our model's chances, either High (78%+ legs), Medium, Low/upside, or game-script stacks (shootout, lopsided game, bad weather). Each tier slip keeps all qualifying Kalshi-valid legs (at most one leg per player per stat category — different categories for the same player are allowed; no per-game or combined-chance cutoff so you prune what you want; since v1.8 a player's legs in one slip must agree about his game: a No below his projection never sits with a Yes on him, and a Yes above it never with a No, the higher-chance leg wins), including 1+/2+/3+ anytime TDs (Yes and No from `KXNFLTD`); no slip holds legs Kalshi refuses as duplicated or conflicting (the same check blocks Send on any combo). Every tier and every game-script stack takes the best of Yes (over) or No (under) per stat line (Medium and Low pick the side the model favors on that line; stacks carry the No legs that fit the script); a tier with more than 100 legs or about 50 KB is split into numbered slips (1/N) so each stays under the 64 KB intake limit. Since v1.9 (Dec 24 2026) each tap makes up to 5 balanced slips: a slip takes legs (best chance first) until one more would take its combined chance under 60% (High), 35% (Medium) or 20% (Low), so safer legs make longer slips and riskier legs shorter, bigger-payout ones; "Submit all" sends every open Quick slip with each slip's usual checks (`backtest/QUICK_SLIPS_BALANCE_20261224.md`). They use all upcoming games, or only the selected game chip. Every leg is a strike Kalshi lists (`/api/kalshi-strikes`, threshold availability only, no prices). Since v2.3 (Dec 29 2026) a High chance slip has at most 4 legs, and one exact leg (player, stat, side, strike) goes on at most 2 slips, counting sent slips the bot did not refuse and open Quick slips; legs already on 2 slips are left off and the toast says how many (the evidence is private, in box-data-mirror `notte/football-trade-bot/reports/SLIP_CAPS_20261229.md`). Since v2.4 (Dec 29 2026) Quick slips follow the game script by our model's margin: favorite by 6+, no Yes on its QB's pass att; underdog by 6+, no Yes on its rush att or rush yds; underdog by 3+, no No on its QB's pass att; no Yes on pass TD anywhere. Since v2.5 (Dec 31 2026) a High or Medium leg (model chance 55%+) needs room between the Kalshi strike and our projection: cushion (projection minus strike for Yes, strike minus projection for No, over our floor-to-ceiling range) of at least 0.20; legs right on top of the projection kept missing (evidence private, box-data-mirror `notte/football-trade-bot/reports/KALSHI_LEG_GRADES_20261231.md`). A "Script edge" button makes up to 10 two-leg slips from only those script legs, across different games, each at the listed strike just above our projection (season backtest weeks 1-16: those legs hit 62% of 489; evidence private, box-data-mirror `notte/football-trade-bot/reports/SEASON_BT_20261229.md`). "Game winners" (v2.1, Dec 26 2026) puts the model's winner pick in every game on one slip, best chance first: picks under 60% are left off and named, 60-65% picks are marked "weak leg" (rules from `backtest/GAME_WINNERS_BT_20261226.md`: 3,876 games, 60%+ picks won 71%, an every-game slip won 1 week in 259).

Freshness (`dashboard/web/freshness.js` v1.0, `app.js` v1.2): the header shows "Projections updated <time> ET · checked <time> ET" with ✓ Up to date or a red ⚠ Stale flag; each game card shows when its numbers were last updated (after inactives or not) and each slip card shows its leg projection time and when Quick slips picked its legs. Stale = a game 75 min or less from kickoff without its after-inactives update, or the page hasn't reached the server for 6 minutes (it checks every 2 and reloads new projections by itself). Display only; Send is never blocked by it.

Player floors/ceilings are the model's own 10th/90th percentile (`football/model_range.py`). Since Dec 16 2026, receiving-yards ranges use the textbook small-sample interval (t with n-1 df x sqrt(1+1/n), n = the player's games this season). That is the only stat that beat the current ranges on every season in the R22 walk-forward backtest (`backtest/r22/`, workflow `football-backtest-r22`). Other stats stay on the normal 1.2816 multiplier (`SMALL_N_STATS`).

Learned model (R23, live Dec 16 2026; QB pass att, completions and pass yds added Dec 22 2026, r23-2): pass att, completions, pass yds, rush att, rush yds, receptions, rec yds and rush+rec yds predictions come from `football/r23_model.py`, a gradient-boosted model on about 90 football inputs. `football-r23-refit.yml` refits it 5 times a week and writes `r23_state.json` to the football-metrics branch. Off switch: `football/rules/flags_override.json` `r23.enabled`. Backtest: `backtest/r23/R23_RESULTS.md`; against the published numbers on every graded 2026 week: `backtest/r23/R23_VS_PUBLISHED_20261222.md`. Since Dec 23 2026 the runner stats (rush att, rush yds, rush+rec yds) also learn from `football/r23_extra.py` (injury report, defense vs position, opponent offense, FTN charting, Next Gen Stats, PFR advanced; `backtest/r23/R23_EXTRA_20261223.md`).

## What lives where
- **Git:** code, config, docs, knowledge, backtest methods and reports.
- **DuckDB (box):** the warehouse (PBP, logs, snaps, NGS, PFR, FTN, injuries, referees, weather) and the prediction tables.
- **NCB (football instance):** 8 slim operational tables — games, game_script, inactives, injuries, load_log,
  prediction_grades, predictions_frozen, predictions_frozen_lines (docs/NCB-SCHEMA.md). Synced by `box/sync_duckdb_to_ncb.py`.
- **Notte:** nightly game grades, inactives + re-freeze requests, weekly review, daily done (code/notte/README.md).
- **Grok routines (paused):** LLM self-improvement rounds and judgment steps (docs/ROUTINES.md).

## Setup
`pip install -r requirements.txt` (box already has these). Never commit `.env`, keys, `*.duckdb`, `*.pkl`, `*.parquet`
(see .gitignore). Rebuild Notte files after edits: `python3 code/notte/_shared/build.py`.

Notte backup trigger for dropped football-weekly schedules (Dec 5 2026): `code/notte/football-weekly-backup/` — see `code/notte/README.md` and `docs/KNOWLEDGE_TRANSFER.md`.

Game lines (Dec 10 2026, FIB-33): total-points width is per game (`dashboard/game_bets.py`, `dashboard/game_sd_coef.json`, backtest `docs/audit/GAME-SD-BACKTEST.md`); every listed Kalshi total/spread strike value is priced (`dashboard/kalshi_game_strikes.py`, thresholds only). See `docs/KNOWLEDGE_TRANSFER.md`. QB volatility was tested for both widths and not shipped (FIB-34, `docs/audit/GAME-SD-QB-BACKTEST.md`). Dashboard open/close (FIB-35): open sections survive background refreshes; accordion by default; "Keep sections open" toggle (see `docs/KNOWLEDGE_TRANSFER.md`).
