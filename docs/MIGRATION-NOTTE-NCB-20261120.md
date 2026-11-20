# Football IQ: move off the box to Notte + NoCodeBackend + GitHub (James t767u / t768u, Nov 20 2026)

Football side only. The trade-bot / auto-bettor half (betting data) is documented and backed up in xilb51x/trading-system
(folder football_k*/), never in this repo.

Status Nov 20 2026 ~6:45 PM ET: built and staged, nothing activated. Box jobs keep running until each replacement is verified.

- Notte Functions run one `requests`+stdlib file (no os/subprocess/filesystem/private attributes/lambdas), so the model build
  (run.sh / postinactives.py, ~0.5 GB inputs) and the 1.3 GB DuckDB cannot run in Notte. Off-box compute = GitHub Actions in
  this private repo, dispatched by Notte; NCB football instance keeps the slim tables + load_log.
- New Notte function `football-publish-dispatch` (cbc81180-0fa8-4ea8-a06d-8ab88e5f626e, v20261120_233144, saved, no schedule):
  Wed 9 PM ET full-week publish + window re-runs 75-100 min before each kickoff window (task 079 item 2), deduped in NCB
  load_log (`notte:publish-dispatch`), watchdog `slate_missing` from Thu noon if no `gh:publish-done` row. Tests:
  tests/test_publish_dispatch.py (offline) + live-ESPN smoke (week 11: Wed full, Sun 11:30 1pm x7, 2:45 late x3, 6:50 snf, Mon 6:45 mnf).
- `.github/workflows/football-publish.yml`: workflow_dispatch only, gated by repo variable FOOTBALL_PUBLISH_ENABLED (unset).
  Blocker: model inputs + warehouse are not in GitHub yet (plan: private release asset `football-inputs-latest`).
- `box/publish_runner.sh full|window` = the exact publish steps (also the interim box fallback). `ncb/mark_publish_done.py`.
- Planned schedules (disabled): dispatch `0 2 ? * THU *` (Wed 9 PM EST) + `0/15 15-23 ? * THU,SUN,MON *` + `0/15 0-2 ? * FRI,MON,TUE *`
  = ~145 runs/week at ~$0.0015/run measured = ~$0.22/week.
- Interim box fixes Nov 20: run.sh retire loop skips sub-folders; `football-db/kickoff_overrides.json` (PIT@PHI 1:00 PM,
  JAX@NYG 4:25 PM; nflverse lags the Nov 9 flex) re-applied after every update.py; `football/notes/week11.json` QB notes.
