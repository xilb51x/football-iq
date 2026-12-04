# Changelog (Football IQ)

Newest first. Times are ET. Maintained by the CTO bot.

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
