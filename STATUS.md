# Football IQ publisher status

## Dec 15 2026 — CTO-111: xilb51x Netlify account retired
- The xilb51x Netlify account (site football-iq-dash-james, fd0a87e5-6bc5-4a22-8b14-43ff11b347e7) is retired. It was superseded Dec 3: Tea Daddy football-iq-dash (36d4d633-e8b6-411c-a9a6-5f492192dba4, https://football-iq-dash.netlify.app) is the only board and already had every newer slate/slip. Old blobs backed up box-only (/workspace/.secrets/netlify-migration-20261215/football/). ui_sweep.py, push_slate_netlify.py docs and football_jobs.json text now name football-iq-dash. No deploy.

## Dec 3 2026, 9:43 PM ET — Gameday report pointed at Tea Daddy
- Live Notte `football-gameday-report` (`4f910a90-18d0-442a-9fea-942a7b62b102`) is `v20261204_024245`. `SITE_ID` is Tea Daddy `36d4d633-e8b6-411c-a9a6-5f492192dba4` (`https://football-iq-dash.netlify.app`); function_env secret name is `FOOTBALL_NETLIFY_TOKEN_TEADADDY`. Schedules unchanged.
- Repo copies `code/notte/football-gameday-report/main.py` and `code/notte/_src/football-gameday-report.py` now default to the same site ID. No Netlify deploy.
- Rollback of the live function: `/workspace/gameday-teadaddy-flip/rollback_to_old_site.sh`.

## Dec 3 2026, 8:42 PM ET — Canonical primary is Tea Daddy football-iq-dash (James t304s1483)
- James approved deploying PR #76 to `https://football-iq-dash.netlify.app` (Tea Daddy site `36d4d633-e8b6-411c-a9a6-5f492192dba4`) and pointing Actions back there.
- `dashboard/football-deploy-box/blobs.mjs` default `SITE_ID` is again `36d4d633-e8b6-411c-a9a6-5f492192dba4`. Optional `NETLIFY_SITE_ID` override remains.
- Canonical primary board: `https://football-iq-dash.netlify.app`. The xilb51x account site `https://football-iq-dash-james.netlify.app` (`fd0a87e5-6bc5-4a22-8b14-43ff11b347e7`) is not used for Actions publishes (that account is out of deploy credits).
- Actions secret `NETLIFY_TOKEN` must be the Tea Daddy token. No extra Netlify site deploy is required for this writer change.

## Dec 3 2026, ~8:20 PM ET — Blobs writer re-pointed to football-iq-dash-james (James approved)
- `dashboard/football-deploy-box/blobs.mjs` default `SITE_ID` restored to `fd0a87e5-6bc5-4a22-8b14-43ff11b347e7` (live `https://football-iq-dash-james.netlify.app`). Optional `NETLIFY_SITE_ID` override.
- The Dec 1 switch to `36d4d633-e8b6-411c-a9a6-5f492192dba4` (`https://football-iq-dash.netlify.app`) made Week 13 TNF `football-publish` uploads miss the live james board. Week 13 TNF slate was copied onto the james Blobs store the same evening (no site deploy).
- Actions secret `NETLIFY_TOKEN` must be the token that can access the james site, or puts to `fd0a87e5` will fail. No Netlify deploy for this change.


## Nov 29 2026, 6:21:43 PM ET: trade-bot intake hotfix (CTO approved post-deploy)
- Notte fn `0446f45f` now reads store `site:trade-slips`, deployed 6:21:43 PM ET Nov 29 as `v20261129_232142`.
  CTO approved it post-deploy. box-data-mirror PR #1 merged 6:29:50 PM ET Nov 29 as `adc28f0b`.
- Rollback: redeploy Notte fn `0446f45f` to `v20261127_214742`.

## Nov 27 2026: post-game grader `football-grade` (James t225u "Make sure you have a script running to Check predictions vs actual results after games")
- GitHub Actions only (never the box): `.github/workflows/football-grade.yml` + `tools/football_grade.py`. Cron Fri/Sat/Sun/Mon 3 AM ET, Tue 3 AM + 10 AM ET, Wed 10 AM ET
  (UTC crons, EST); `workflow_dispatch` inputs week, games, ncb_sync (apply|dry|off), commit_results. Scheduled runs only fire after the file is on main.
- Grades only FINAL games (nflverse score + player stats loaded); others stay pending. Projections = rows frozen before kickoff, else the newest
  football-publish artifact (PUBLISHED.json) as-of BEFORE kickoff (a source as-of at/after kickoff is never used). Scratch DB copy, state never saved back,
  nothing frozen or marked late. Results: branch `football-results` -> `football/results/weekNN/` (REPORT.md, summary.json, grades_*.csv, sources.json), run artifact,
  NCB `prediction_grades` + load_log `gh:grade-done`. Failures/coverage gaps: red run + load_log `gh:grade-alert` ("FOOTBALL ALERT: football-grade ...").
- Receiving-yards floor report: A2 per-player floor vs old k-formula by the build that produced the published numbers (code at the run's commit), baseline ~80%, verdict flags SLIPPING when n >= 30 and below 80%.
- Known gap (found while building this): week-12 post-inactives window runs failed GATE VERIFY on Nov 26 (weather bullet differs), so nothing was frozen; pregame `predict.py` on the football-db runner cannot see week12/PUBLISHED.json (it lives on the football-publish runner).


## Nov 22 2026, 3:10 PM ET (bridge 103b; James 2:56 PM ET "Just push it live")
- LIVE publisher: Notte `football-publish-dispatch` -> GitHub Actions `football-publish.yml`, repo variable
  `FOOTBALL_PUBLISH_LIVE=true` (set 3:01 PM ET; SHADOW-expression fix in PR #11, 6dde180). Verified: run 45064596097
  (action `push`) uploaded week 11 (13 games, 511 lines) to Netlify Blobs `football/slate.json` at 3:08 PM ET; content
  identical to the box's 2:36 PM slate (generated_at aside).
- Both publishers are safe together (PR #10): `push_slate_netlify.py` never replaces or un-freezes a game frozen on the live
  slate (except post-inactives replacing pre-inactives) and never moves the slate back a week; `box/window_frozen_live.py`
  makes the Actions runner and the box job skip a window already post-inactives frozen on the live slate. Each machine's
  rebuilds also hold `/workspace/football/.postinact.lock`. Never `--force-late`, never retro-freeze.
- Box jobs (`/workspace/knowledge/technology/snippets/jobs.json`):
  - `football_slate_push`: DISABLED 3:10 PM ET (not deleted). The Actions publisher and the box window job both push.
  - `football_postinact_refresh`: STILL ENABLED as the fallback until a live Actions WINDOW run (SNF Nov 22 or MNF Nov 23)
    has frozen and pushed AND the runner-freeze-to-box-DuckDB gap is closed (see the 3:15 PM entry). Then disable it the
    same way (enabled: false, never delete).
  - `football_slate_daily` (06:00 force push) and `football_inputs_bundle` (06:30 runner inputs) stay on.
- Known gap: the runner freezes into its own DuckDB copy (inputs bundle). New runner freezes go to NCB (football instance)
  through `refreeze_post_inactives.sh`; the box DuckDB only has its own freezes until the DuckDB source of truth moves off the box.

## Nov 22 2026, 3:15 PM ET: CTO post-merge review of 632ace2 passed; follow-ups
- **Pushover exception (football game-day report job only):** James's exact words, Nov 22 2026 2:47 PM ET: "Send game-day
  reports and failure alerts by Pushover". For the Notte `football-gameday-report` job only, this overrides his older rule
  (Pushover only for trade entries and new filtered tickers, never JOB_FAIL or GATE alerts). Every other job keeps the old
  rule: JOB_FAIL and GATE alerts from anything else do not go to Pushover.
- **Box fallback stays on:** `football_postinact_refresh` remains ENABLED until a runner (Actions) post-inactives freeze is
  verified live after SNF (Nov 22). Even then it stays on until the gap below is closed.
- **Gap to close before the box job goes off:** a runner freeze lands only in the runner's DuckDB copy (and NCB), not in the
  box's `/workspace/football-db/football.duckdb`. Grading, the nightly cycle and the box slate export read the box DuckDB,
  so the runner's frozen rows must be brought into the box DuckDB (or the source of truth moved off the box) before
  `football_postinact_refresh` is disabled.
- Tests: `tests/test_gameday_report.py` is pytest-safe (fixture from `FIQ_SLATE_FIXTURE` or the default path; a path
  argument only in the direct run).

## Rollback
1. Shadow again: `gh variable set FOOTBALL_PUBLISH_LIVE -R xilb51x/football-iq --body false`.
2. Box slate push back on: in jobs.json set `football_slate_push` `"enabled": true` (backup
   `jobs.json.bak_20261122_103b_pre_disable`); the running scheduler reloads it.
3. Old box push script: `/workspace/dashboard/football-deploy/push_slate_netlify.py.bak_20261122_103b_pre_live`.
4. Dashboard deploy before 103b: Netlify deploy 6afcbd8000e63e4547203a16 (publish it again from the Netlify deploys list).

## 2026-12-01 ~12:25 AM ET - Football Netlify site switch (James Option 1, approved Nov 30 8:39/8:46 PM ET)
- Preconditions OK: MNF Panthers 38-20 Buccaneers final (ESPN recap); no football-publish run in progress.
- Site ID fd0a87e5 -> 36d4d633-e8b6-411c-a9a6-5f492192dba4 in football-iq dashboard/football-deploy-box/blobs.mjs, trading-system dashboard/football/blobs.mjs and code/notte/football-trade-bot/main.py (pushed to main). Backups in /workspace/scratch/sw/bak.
- football-iq secret NETLIFY_TOKEN set to the Tea Daddy token. No Netlify deploy run. fd0a87e5 untouched (rollback). No slips replayed.
- Not done: Notte football-trade-bot has no stored token (run input, function staged/unscheduled, deployed code still v20261120 with old site ID).
- gitleaks on changed files: clean.
