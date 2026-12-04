# Changelog (Football IQ)

Newest first. Times are ET. Maintained by the CTO bot.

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
