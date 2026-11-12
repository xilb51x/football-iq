# Improve round 8 — Oct 26 2026 (prepared ~11:00 AM–12:30 PM ET; NOTHING LIVE CHANGED)
Folder: backtest/round8_prepared/. No live file, week7/ or run.sh touched. Harness-only edits in /workspace/fb_improve/backtest/bt.py (backup bt.py.pre_r8; new params press_w/press_all/press_k/press_hw, q_cut/q_dnp/q_cs_only, all default off = LIVE3).

## 1. Ready to apply after MNF final (~11:30 PM ET)
`bash /workspace/football/backtest/round8_prepared/apply_after_mnf.sh`
- Checks ESPN that DAL@PHI is STATUS_FINAL (aborts otherwise; FORCE=1 overrides), backs up model_flags.json/thresholds.py/user_stats.py/slate.py to audit_bak/round8_<stamp>/, runs apply_r8.py (exact-string asserts, restores on failure), py_compile, prints stale-schedule rows + a dry run of the published winner/margin per R.pkl game, appends LOG.md. Does not run ./run.sh. Undo: revert_r8.sh <stamp>.
- (a) team total yards k 0.70→0.65 (hit .933→.967, all sets ≥.948).
- (b) winner_elo_blend w .15 + elo_pick.py: winner/margin lines in THRESHOLDS, USER_STATS, SLATE_SUMMARY = .85 model + .15 Elo; projected score/players/script unchanged (header discloses the winner can differ from the score leader). 56→60/89.
- Tested end-to-end on a scratch copy of the football folder: only diffs = header note, 5 "Winning margin"/"projected winner" lines (no pick flips on current R.pkl; DAL by 3.4→2.3), team-total-yards floors (−10 to −20). Apply→revert restored files byte-identical.
- BEFORE the week-8 build: sched.csv lacks W7 scores (13 games) — run data_refresh.py so Elo includes week 7 (the script lists stale rows).
- Caveat: w .15 is a sharp peak (w .10→57, .20→58) on 89 games; expected real gain smaller than +4.

## 2. Sacks pressure model in harness — REJECTED (R8-04..08)
Best (100% pressure): team-sacks MAE 1.407→1.326 overall, but W6 and PIT@NO worse; 2026 correlation of any sacks prediction with actual ≈ 0 (n172). Sacks stay flagged.

## 3. Scenarios v2 (round8_prepared/scenarios.py; display only)
Total feature = walk-forward Elo total (R8-01, shootout/grind skill up); blowout/fav-win/upset normalised to 100%; compact % shifts; `python3 scenarios.py rpkl DAL@PHI` reads R.pkl read-only. `mnf_scenarios.sh` writes MNF_DAL_at_PHI_scenarios.md — rerun after the ~6:50 PM rebuild, append by hand. Numbers in the published message unchanged.

## 4. Lower-probability flag draft: round8_prepared/FLAG_DRAFT.md (not live)

## 5. Hypotheses R8-01..R8-22 in HYPOTHESES.md. Injury-adjusted carries (Questionable → carry share ×0.70) improved rush yds on TUNE/HOLD/W6 but fails KEEP (TUNE all-cat +.001; W7 untestable, harness injury file ends wk6) — promising, retest with W7 injury data.
