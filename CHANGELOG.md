# Changelog (Football IQ)

Newest first. Times are ET. Maintained by the CTO bot.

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
