# Football IQ Bot: rulebook changes actually applied (Oct 28 2026 ET)

This file lists only changes actually made to documents, routines, queues or code. Rules that are written but not yet applied stay in football-iq-bot.md and HYPOTHESES.md. The model changes only through the KEEP rule: beat live on every test set, or James's explicit decision.
Rule ids come from rulebooks/football-iq-bot.md (R-xx rules, R15-xx concepts, C-xx conflicts, NB-1 no-betting rule).

| # | Where | Before | After | Rule id | Proof / revert |
|---|---|---|---|---|---|
| 1 | football/backtest/HYPOTHESES.md (queue) | No book-derived Round 15 rows | R15-01 to R15-19 added as QUEUED (football metrics only, no line data, KEEP rule tests) | R15-01..R15-19 (from R-01..R-29) | HYPOTHESES.md "| R15-" rows |
| 2 | football/backtest/HYPOTHESES.md (queue), Oct 28 | No rows from batches 7-8 | R15-20 (survivorship grading check), R15-21 (miss-cause breakdown), R15-22 (bucketed rating-to-win calibration) added as QUEUED | R-30, R-31, R-36 | backup football/audit_bak/HYPOTHESES.md.bak-20261028-r15add |
| 3 | football/model_flags.json + gen.py (model) | Game total = model total | total_elo_blend enabled, weight .25 (Elo total from football results only) | R13-01. This was an exception to the KEEP rule by James's explicit decision (Oct 27 2026, 5:40 AM ET) | backtest/LOG.md "R13-01 applied" entry; revert audit_bak/r13_01_20261027_054123/revert.sh |
| 4 | football code (market_guard.py new; data_refresh.py, stats.py, gen.py) | Market/line columns present in downloaded data | Stripped on download and load; gen.py NO-MARKET CHECK fails the build on any market field; R12 market scripts raise SystemExit | NB-1 (James Oct 27 2026, 5:41 AM ET) | LOG.md (Oct 27 purge entry); audit_bak/no_market_20261027_054948/RESTORE.md (restore only if James reverses) |
| 5 | football/backtest/HYPOTHESES.md + 3 review docs | 222 Round 12 rows counted as tests | Marked "INVALID: betting data barred by James"; INVALID banners on IMPROVE_ROUND12, WEEK7_TNF_REVIEW, FOOTBALL_MECHANISM_AUDIT | NB-1 | LOG.md (same entry) |
| 6 | knowledge/rulebooks/football-iq-bot.md (doc) | 29 rules / 19 concepts / 4 conflicts; #124 skipped | Batch 7 (#1988, R-30..R-34) and Batch 8 (#124 rating chapter, R-35..R-37) added; C-05 added; R15-20..22 listed; section 5 counts updated (37 / 22 / 5); section 6 coverage update | R-30..R-37, C-05 | backup football-iq-bot.md.bak-2026-10-28-coverage |
| 7 | knowledge/library-problems-football.md (new doc) | none | 8 problem entries for Technology | (library hygiene) | file itself |
| 8 | knowledge/library-wishlist.md (doc) | No football-iq line | 4 football-analytics books requested (no betting books) | (library hygiene) | backup library-wishlist.md.bak-2026-10-28-football |

Not applied (written only): R-01..R-37 as process rules (enforced by the SOPs, sops/football-iq-bot.md); R15-01..R15-22 still QUEUED; C-01..C-05 all recommend keeping James's rules. Routines: none edited (proposals only, see routine-review/Football IQ Bot.md). model_flags.json was not touched in this run.
Related flag changes from the KEEP rule, not from book rules: R13-02 sack Poisson tau and R14-01 receptions Poisson tau .91. Both passed the KEEP rule (see LOG.md and IMPROVE_ROUND14_20261027.md).
