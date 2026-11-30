# Football IQ publisher status

## Nov 29 2026, 6:21:43 PM ET: trade-bot intake hotfix (CTO approved post-deploy)
- Notte fn `0446f45f` now reads store `site:trade-slips`, deployed 6:21:43 PM ET Nov 29 as `v20261129_232142`.
  CTO approved it post-deploy. box-data-mirror PR #1 merged 6:29:50 PM ET Nov 29 as `adc28f0b`.
- Rollback: redeploy Notte fn `0446f45f` to `v20261127_214742`.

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
