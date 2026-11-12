# Football IQ Bot routine review (Oct 28 2026 ET)
Proposals only. No routine was edited in this run. Changes go to Chief of Staff, who forwards them to James if needed.
Format: NAME | schedule | verdict | change proposed | est. Grok saved

Football model self-improvement | daily 10:00 AM ET | CHANGE (SCRIPT-GATE) | Add a no-model step 0: check nflverse pbp/sched for any game Final since the last graded slate (LOG.md), and backtest/HYPOTHESES.md for a QUEUED row whose data is ready. If both are empty, write one DONE line ("no finished game, no ready hypothesis") and end without model work. Rounds 14 (Oct 27) opened with "No new games", so no-game runs are a real cost; queued rows still allow useful runs, so the gate checks both. When it does run: script batch first (harness + KEEP rule + auto-log), Grok reads only the summary | about 4 of 7 runs a week skipped (Tue/Wed and quiet days), roughly 60% fewer model turns on this routine
Weekly football bot review | Mondays 12:00 PM ET (never run yet) | CHANGE | Run it after Monday grading. Assemble it by script from KPI file kpis/football-iq-bot.md, IMPROVE_ROUND*.md "Live change" sections and HYPOTHESES verdict counts. Grok writes 5 lines only. On MNF Mondays move it to Tuesday noon so it includes MNF | about 1 turn a week (narrative from script output)
Football IQ daily done + ideas | 7:00 PM ET daily (new, script-gated) | KEEP | Already script-gated. Point it at today's IMPROVE_ROUND file and the handoff file so quiet days cost 0 turns (same pattern as AppSumo daily_ideas_gate.py) | 0 to 1 turn on quiet days
Week 7 window rebuild one-offs (TNF/1pm/late/SNF/MNF, Oct 22-27; audit_bak/window_*) | done | RETIRE | Finished. Replace with SOP-1 window builds per week, each about 90 min before kickoff, run only after nfl_inactives_poll.py shows a change for that window's games | 0 now; saves about 1 to 2 turns per window with no change
Round 8 Elo-blend apply-after-MNF one-off (backtest/round8_prepared/apply_after_mnf.sh, not edited) | done | RETIRE | Ran: winner_elo_blend is in model_flags.json (line 144). Nothing left to run | 0
R13-01 / R14-01 apply one-offs (Oct 27) | done | RETIRE | Applied with backups and revert scripts (audit_bak/r13_01_*, r14_01_*) | 0
Book rulebook / coverage one-offs (Oct 27-28) | done | RETIRE | Coverage is 41 of 41 routed books; new books arrive through library routing, so this needs no routine | 0
Injury / inactives watch | none (manual today) | ADD (proposed) | Event-style: Thu-Sun run nfl_injury_watch.py and nfl_inactives_poll.py on a script schedule (Technology job_scheduler); wake Football IQ only on a change to a projected starter | about 3 to 6 turns per game week

IDEA | Technology | nfl_game_pull.py `--no-odds` (drop the ESPN odds/spread/overUnder block) | Football IQ is barred from line data (NB-1) and can't use the shared game read today
IDEA | Technology | a scripted grading runner (regrade + miss-cause tags R15-21) after each window final | Grok writes only the review narrative
IDEA | Parlay Bot / Parlay Lab (via Chief of Staff) | reuse the per-category floor hit rates and the R15-18 joint table | one backtest instead of two
