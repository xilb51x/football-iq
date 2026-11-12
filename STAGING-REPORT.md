# Staging report — football-iq-repo (Nov 12 2026, ~12:20 AM ET)

Path: `/workspace/football-iq-repo` (box). Local git repo, branch `main`, one commit, **no remote, nothing pushed**.
No GitHub repo created, no Notte or NCB call made, no messages sent, nothing run on a user machine.

## Size and counts
~428 files, ~4.1 MB on disk (424 tracked files, ~3.4 MB; the two NCB screenshots another agent dropped in ncb/ are git-ignored).
| folder | files | what |
|---|---|---|
| football/ | 45 | 27 live model .py + run.sh + run_tnf_window_w8.sh, config/ (model_flags.json + 6 small configs), rules/rulebook.md, audit/check.py+diff.py, notes/, survivor/, gate_src/refresh.json, GATE_LOG.md |
| football-db/ | 25 | 12 cycle .py (update, predict, grade, game_script, review, pred_lib, guard, ...), fdb, 7 docs, backtest/ (baseline scripts + report), logs/.gitkeep |
| backtest/ | 303 | 35+ markdown reports + scripts from the top level and every round folder (.py/.md/.sh/.txt < 1 MB) |
| code/notte/ | 19 | football-nightly-cycle, football-sunday-inactives, football-weekly-review, football-daily-done (main.py + VERSION.txt + schedule.json, all disabled), _src/, _shared/ (helpers + build.py), README |
| ncb/ | 4 tracked | tables.json (8 tables), client.py (env-only keys), README; dashboard-inspect.md from another agent's read-only NCB look |
| box/ | 5 | nightly_fallback.sh, refreeze_post_inactives.sh, sync_duckdb_to_ncb.py, pull_reports.py, state/.gitkeep |
| docs/ | 8 | ARCHITECTURE, NCB-SCHEMA, ROUTINES (saved Grok routine prompts), EXCLUSIONS, SCHEMA, FIELDS-FOR-CTO, QUALITY, INVENTORY |
| knowledge/ | 11 | RULES.md (Oct 27 no-betting-data rule + keep rule etc.), 3 football-iq rulebooks, 7 Football IQ team docs |
| ops/box-scheduler/ | 2 | CTO's football_cycle.py + football_update_gate.sh (reference) |
| tools/ | 1 | repo_market_scan.py |

## CTO requirements (Nov 12 steering) — status
1. Notte layout `code/notte/<kebab>/main.py` + VERSION.txt + schedule.json, 4 functions, all `"state": "disabled"` — done. Optional shadow-grade not added (needs model re-runs on DuckDB; documented as a box step).
2. No `os` in Notte files; keys are run inputs (`ncb_api_key`, `ncb_instance`), never printed — done; `build.py --check` enforces no os/subprocess/threading/lambda.
3. NCB tables named as DuckDB: games, game_script, inactives, injuries, load_log, prediction_grades, predictions_frozen, predictions_frozen_lines; no prediction_lines, no views; TEXT cut at 60,000; VARCHAR(255) short text; 500-row pages with metadata.hasMore; booleans 0/1; timestamps ISO text — done (ncb/tables.json, docs/NCB-SCHEMA.md).
4. .gitignore has `*.duckdb*`, `*.parquet`, `*.pkl`, `.env`, `**/grading_bak_market_*`, `**/audit_bak/`, `__pycache__/` — done.
5. Warehouse stays on the box (Notte first, box fallback); Notte reads/writes slim NCB tables; bounded (time_budget_s) and resumable runs; documented sync — done (box/sync_duckdb_to_ncb.py, code/notte/README.md, docs/ARCHITECTURE.md).
6. No NCB calls, no keys in the repo; dedicated football instance noted as CTO's — done.

## Scans
- **Market-data scan: CLEAN.** `python3 tools/repo_market_scan.py` -> "REPO MARKET SCAN OK" (column-level check of every CSV header / JSON key with no_market_guard.banned(), plus a token scan for line/odds/sportsbook terms outside guard/rule files). The DuckDB-side `no_market_guard.py` logic also runs inside the sync on every column it would send.
  - Excluded for betting/line content: round-12 batchC/D/D2/E/F.py, IMPROVE_ROUND12_20261026.md, WEEK7_TNF_REVIEW.md, WEEK6_FINAL_REVIEW.md, r2_extra.py, football/audit/AUDIT_NOTES.md, grading_bak_market_20261023/.
  - Redacted copies: backtest/HYPOTHESES.md (222 INVALID Round 12 market rows removed), backtest/LOG.md line 277 (an against-the-spread study quote).
  - Flag for a decision: football/gen.py line 175 comment cites that same against-the-spread study as the source of CIRC_PTS=-1.5 (no line data is read). Kept byte-identical to the live file.
- **Secrets scan: CLEAN.** No sk-/ghp_/github_pat_/xox/AKIA/private keys, no key=value secrets, no Bearer literals, no .env/.pem files. No personal health/family details. Secret files were never opened.

## Tests run
- Notte nightly smoke against live ESPN (week 8: 14 games, all final). Mock-NCB run of all four functions using football.duckdb rows: nightly game grades match grade.py exactly (15/15, 0 diffs) and a re-run writes 0 (resumable); weekly review and daily done render; inactives roster parser returned 8 CAR inactives for the Week 8 TNF game.
- `box/sync_duckdb_to_ncb.py` dry run: 7,410 rows in scope across 8 tables (no network). `nightly_fallback.sh` and `refreeze_post_inactives.sh` with DRY=1 print the right commands (model version `live-4f3e31725750_post_inactives`, the same as the existing DB rows).

## Gaps / open items
- The routine prompts in docs/ROUTINES.md come from the bot's transcript snapshots (latest visible edit), not the live routine store. Check them against the live routines before re-enabling.
- week8/PUBLISHED.json has no top-level `triplet` key, so a re-freeze from it stores medians only. The re-freeze script warns about this.
- NCB: `window` / `tbl` column names may be reserved (untested); the `page` read parameter needs one check on the new instance; first full load is about 7.4k create calls unless NCB can bulk-insert.
- Some old backtest scripts import modules that are no longer on the box (cons3, r3lib, ev3). They are kept as a record of the methods but won't run as-is.
- Copied scripts keep their box paths. `FDB` overrides the DB path; the model paths (/workspace/football) are fixed.
- Repo-local git identity set to "Football IQ Bot <football-iq-bot@users.noreply.github.com>" (global config untouched). Amend the author if wanted.
- Another agent added ncb/dashboard-inspect.md and two screenshots during staging. The .md is committed (it has no secrets and is useful). The PNGs are git-ignored because they are account UI captures.

## Next steps to push (parent / CTO)
```
cd /workspace/football-iq-repo
python3 tools/repo_market_scan.py && python3 code/notte/_shared/build.py --check      # both must pass
gh repo create <owner>/football-iq --private --source . --remote origin                 # or create in the UI, then:
git remote add origin git@github.com:<owner>/football-iq.git   # if not added by gh
git push -u origin main
```
Then fill the GitHub URL placeholder in README.md. To deploy to Notte (CTO; schedules stay disabled until James approves), create the 4 functions from code/notte/*/main.py and set schedule variables by name. To set up NCB (CTO), create the dedicated football instance, then the 8 tables from ncb/tables.json, then run `box/sync_duckdb_to_ncb.py --apply` with the env keys.
