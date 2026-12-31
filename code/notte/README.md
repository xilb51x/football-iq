# Notte functions — Football IQ

Layout (CTO standard, same as the trading-system repo): `code/notte/<function>/main.py` + `VERSION.txt` + `schedule.json`
(cron + variable NAMES only, never values). Each `main.py` is self-contained because Notte deploys one file per function.
Edit `_src/<function>.py` or `_shared/helpers.py`, then rebuild: `python3 code/notte/_shared/build.py` (`--check` in CI).
The build fails if a main.py uses Notte-blocked constructs (`import os`, `os.environ`, `subprocess`, `threading`, `lambda`).

**All schedules are `"state": "disabled"` until James approves activation.** The CTO deploys with the existing Notte account;
the Notte API key and the NCB key are never committed. Run inputs (set as Notte schedule variables): `ncb_api_key`,
`ncb_instance` (dedicated football NCB instance), `mode`, and per function `season`, `week`, `window`.

| function | cron (UTC, Notte 6-field) | ET | does | writes (NCB) |
|---|---|---|---|---|
| football-nightly-cycle | `0 10 ? * * *` | ~5:00 AM (6:00 AM in EDT) | ESPN finals -> game-level grades for frozen predictions (same `grade_id` as grade.py), final scores on `games`, warehouse-freshness check, run summary | prediction_grades, games, load_log |
| football-sunday-inactives | `0/15 12-23 ? * THU,SAT,SUN,MON *` | every 15 min 7 AM-6:45 PM game days | `window=auto`: games 60-100 min out; ESPN game-roster didNotPlay = inactives (>= 3 per team = released); then one re-freeze request per window | inactives, load_log (notte:refreeze-request) |
| football-weekly-review | `0 17 ? * MON *` | Mon 12:00 PM | deterministic season review from prediction_grades (by week / stat / model version, MAE vs 10.62 / 10.82, worst misses) | load_log (report:weekly-review) |
| football-daily-done | `0 0 ? * * *` | 7:00 PM | no-model gate: "DONE: nothing today" or DONE / KPI / RISKS / NEEDS lines; file only, no messages | load_log (report:daily-done) |

Modes: `auto` (normal), `dry` (reads, no writes), `smoke` (ESPN only; no NCB). Every run is bounded (`time_budget_s`,
default 240 s) and resumable (rows already written are skipped; keys are deterministic).

## v1.1 (Nov 12 2026) — prepared in git, NOT redeployed (awaiting CTO review)
Deployed v1 (FUNCTION-IDS.json) sends `row_key` to `load_log` from all four functions, and sunday-inactives also sends
`row_key` + `window` to `inactives`. Neither `row_key` nor `window` exists on NCB (load_log is ts_et, tbl, mode, n, note;
the inactives column is `inactive_window`). v1.1 fixes all four:
- No payload sends `row_key`. Upserts key on natural columns: inactives (season, week, team, name, inactive_window, src);
  load_log run rows (ts_et, tbl, mode); report rows (tbl + ET date of ts_et); refreeze requests (tbl + note request_key).
- sunday-inactives writes `inactive_window`; the run input is still named `window`.
- Varchar text keys only (game_id, pred_id, line_id, grade_id); no FK / numeric parent-id mapping.
- Function ids unchanged; schedules stay empty/disabled. Redeploy only after the CTO approves the diff.

## What does NOT run on Notte (and where it runs instead)
- **The 1.3 GB DuckDB warehouse** (update.py, PBP loads, grade.py stat lines and football causes, game_script.py, review.py's
  DB parts) — Notte cannot host it. Box fallback: `box/nightly_fallback.sh` (Notte first, box where Notte cannot), then
  `box/sync_duckdb_to_ncb.py --apply` publishes the slim tables to NCB.
- **Freezing and re-freezing predictions** (run.sh model pipeline + predict.py) — needs the model code and DuckDB. Box:
  `box/refreeze_post_inactives.sh WINDOW` (acts on the Notte re-freeze request; never `--force-late`). The CTO's existing
  `football_pregame` box job keeps doing the pre-inactives freeze.
- **LLM self-improvement / hypothesis rounds** (`football-model-self-improvement`) — stay a Grok routine. Never on Notte.
- **Writing report files** into /workspace/knowledge — Notte has no box filesystem; `box/pull_reports.py` copies the
  report rows to the files.
- Shadow-grading held model flags needs model re-runs on DuckDB, so it stays a box backtest step (football/backtest scripts);
  no Notte function was added for it.

## Data rule
ESPN payloads include betting keys; `strip_market()` drops `odds`, `pickcenter`, `againstTheSpread`, `predictor`,
`winprobability` on receipt, and nothing reads them (James's Oct 27 2026 rule).

## Tested (Nov 12 2026, on the box)
- `football-nightly-cycle` smoke against live ESPN (week 8: 14 games, all final).
- All four functions against an in-memory mock of the NCB API loaded from football.duckdb: nightly wrote 15 game grades whose
  winner/margin/total match grade.py's rows exactly (0 diffs); a re-run wrote 0 (resumable); weekly-review and daily-done rendered.
- `football-sunday-inactives` roster parser against a past game (CAR, Week 8 TNF): 8 inactives returned.
- No real NCB or Notte call was made.
- v1.1 (Nov 12 2026, box): build.py --check exit 0; all four mains run against an in-memory fake NCB that rejects any column
  not on the NCB table: 0 `row_key` / `window` keys sent; re-runs update in place (8 inactives, 1 refreeze request,
  1 report row per date, 1 nightly grade then 0 on re-run).

## football-gameday-report v1.1 (Nov 22 2026) — DEPLOYED + SCHEDULED, CTO review pending
Function 4f910a90-18d0-442a-9fea-942a7b62b102 (v20261122_194926). Every 15 min Thu/Sun/Mon 9:00 AM-8:45 PM ET
(`0/15 14-23 ? * THU,SUN,MON *`, `0/15 0-1 ? * FRI,MON,TUE *`). Read-only on the pipeline: reads the published slate (Netlify
Blobs football/slate.json), the football-publish GitHub Actions runs, and NCB load_log (dedupe). Sends:
- POST-INACTIVES REPORT per window, the only report (James Nov 22 2:48 PM: no 3-hours-before report), as soon as every game in
  the window carries a same-day `*_post_inactives` freeze (~60-75 min before kickoff): score, winner + margin, total, confidence
  (gen.py cut points), floor / prediction / ceiling for every non-blank line;
- FOOTBALL ALERT when a window has no post-inactives freeze 40 min before kickoff, or a football-publish run failed in the last
  4 h (failing step, FAIL lines, fix needed), or the slate cannot be read.
Delivery (James Nov 22 2:47 PM "Send game-day reports and failure alerts by Pushover"): Pushover, compact (reports: one line
per game + 5 strongest floors by graded floor-hit rate; alerts priority 1: step / FAIL lines / fix) with a link to the full
GitHub issue (labels football-report / football-alert), which stays as the backup log. Schedule variables (names only):
gh_token, ncb_api_key, ncb_instance, netlify_token, pushover_user, pushover_token, mode=auto, kind=auto. kind=test sends one
[TEST] report for the next window today. Tests: tests/test_gameday_report.py (offline, fixture slate).

## football-weekly-backup v1.0 (Dec 5 2026) — DEPLOYED + SCHEDULED (mode=auto)
Function `23232003-84bb-4edb-b28e-b2ec33e2a71d` (v20261205_200443). Backup trigger for `.github/workflows/football-weekly.yml`
after GitHub dropped every daytime schedule on Sat Dec 5 2026 (James approved 2:56 PM ET). `football/weekly_schedule.py`
stays the only decider; this function only re-creates a slot GitHub did not run, with one `workflow_dispatch`.
- **Slots:** Saturday 10:00 (`slot=injury`), 14:00 (`slot=final`), 18:00 ET (`slot=injury`); and each 15-min game-day tick
  GitHub's interval crons cover, when `due_window()` (copy of weekly_schedule's, test-asserted equal) has a window due at that
  tick -> `slot=window publish_window=<w>`. Football-publish then runs official inactives + `wx_fresh.py` (fresh weather.gov
  hourly); a missing outdoor forecast fails the run and `ncb/alert_publish.py` alerts.
- **Dropped test:** checked between slot+grace and slot+max age (fixed 20-60 min, ticks 8-20 min, so one check per tick).
  Fixed slot covered = a football-weekly run (schedule or workflow_dispatch) created in [slot-1 min, now] whose `publish` job
  did not skip, or is still deciding. Tick covered = any football-weekly run created in [tick-1 min, now]. Kickoff already
  passed = no dispatch.
- **Dedupe:** NCB `load_log` `tbl=notte:weekly-backup`, `note.request_key=backup:<slot>:<UTC time>`; a row = handled.
- **Overlap:** football-publish jobs share concurrency group `football-publish` (no cancel-in-progress), so a late GitHub
  run and a backup run build one after another.
- **Schedules (UTC):** `10/15 12-23 ? * THU,FRI,SAT,SUN,MON *` and `10/15 0-1 ? * FRI,SAT,SUN,MON,TUE *`; vars gh_token,
  ncb_api_key, ncb_instance, mode=auto. `schedule.json` has ids, cost and rollback.
- **Modes:** `dry` (reads only), `auto`. `probe=1` adds a GitHub + NCB reachability read. `test_assume_due=1` (dry only) treats
  every tick as due so the GitHub check can be tested on a past date. Tests: `tests/test_weekly_backup.py` (offline).

## Dec 31 2026 — self-heal relay ring (task 222)
- football-publish-dispatch v1.1 and football-weekly-backup v1.1 ring the AI relay (to auto, role dev, kind task, from grok) when the publish watchdog sets alert = slate_missing or a dispatch/run raises.
- The live schedule is football-ops-dispatch (4df05acf-10d6-4ff4-bf75-40e3388270ff, Notte v20261231_143944), which embeds both functions. Its embedded copies were updated the same way. Source backup: code/notte/football-ops-dispatch/main.py.
- Task 224 (Dec 31 2026): football-ops-dispatch v1.2, Notte v20261231_163400. The embedded helpers were defined as wb_wb__selfheal_secret and pd_pd__selfheal_secret but called as wb__selfheal_secret and pd__selfheal_secret, so the live ring raised NameError and sent nothing. Definitions renamed to match the calls. Schedules unchanged.
- Rings only in mode=auto, and at most once per alert key per ET day, recorded in NCB load_log table notte:selfheal-ring.
- The relay key is read at runtime from the Notte secret AI_RELAY_MCP_ACCESS_KEY. It is not stored in this repo.
- Deployed Notte versions: publish v20261231_143941, weekly backup v20261231_143942.
- Note: code/notte/_src version strings were bumped, but the deployed files include the Dec 2 Notte secret helper that is not in _src. Do not rebuild main.py from _src without checking that diff, or the deployed secret helper and this ring can be overwritten.
