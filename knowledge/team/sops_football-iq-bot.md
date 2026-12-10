# Football IQ Bot: SOPs (2026-10-28)
Owner bot: Football IQ Bot (NFL game projections, floors, winners, survivor pick, self-improvement).
Citations are rule ids from /workspace/knowledge/rulebooks/football-iq-bot.md (R-01 to R-37, NB-1, C-01 to C-05); read a cited page with `libsearch --page DOCID PAGE`.
James's rules win over any book.
**NB-1 (James, Oct 27 2026, 5:41 AM ET):** no betting or line data anywhere. That means no spreads, totals, odds, DraftKings, market lines, implied totals or vegas_wp, in models, backtests, survivor picks, comparisons or messages.
Order of tools: script first, owned tool second, Grok last.
Never change model files or flags except through the KEEP rule.
Messages to James go only through Chief of Staff.

## SOP-1 Weekly game build (Week N)
- **Trigger:** the day after MNF (week_check.py auto-advances week.json); full build Wednesday; window rebuilds Thursday through Monday.
- **Steps:**
  1. Data: `cd /workspace/football && .venv/bin/python data_refresh.py`. It pulls nflverse pbp, snaps, depth, sched and players, backs up old copies to audit_bak/data_<stamp>/, strips market fields through market_guard and rebuilds the stats pickles.
  2. Injuries, Thursday and Friday (official practice reports):
     - `python3 /workspace/knowledge/technology/snippets/nfl_injury_watch.py`. It prints only status changes and prints NO NEW INJURY CHANGES when quiet, so no Grok turn is needed then.
     - If anything changed for a projected starter, run the injury-first rebuild: refresh.py, order.py, injury_fresh.py and `stale_qb_check.py --strict`. All of these run inside ./run.sh.
  3. Starting QB: `qb_notes_auto.py` (inside ./run.sh, before stale_qb_check.py --strict) fills a missing, undated, or stale week note from the ESPN depth chart and injury report. A fresh dated manual note in notes/week<N>.json still wins. On game day `qb_reconfirm.py` swaps the starting QB automatically (notes/week<N>_auto.json) when the ESPN starter flag names a different QB or the projected QB is on the official inactive list (next healthy QB by depth chart), and rebuilds the game. The build stops only if those feeds cannot be fetched or the sources genuinely conflict (flagged starter also inactive, no healthy QB) (R-17: QB first).
  4. Build: `./run.sh` for the full slate. Use `./run.sh --window tnf|sat|1pm|late|snf|mnf` about 90 minutes before each window, after inactives. Inactives: `python3 .../snippets/nfl_inactives_poll.py`. Use only pre-kickoff information (R-06).
  5. **Do NOT use nfl_game_pull.py as-is.** Its JSON and printout include ESPN spread and over/under (lines 64-67, 100), which NB-1 bars. Use refresh.py and wx.py (market-stripped) for game and weather inputs until Technology ships a no-odds version (handoff item).
- **Owner:** Football IQ Bot. Window timing comes from the COO schedule. No calendar writes.
- **Tools:** data_refresh.py, refresh.py, order.py, injury_fresh.py, qb_notes_auto.py, qb_reconfirm.py, stale_qb_check.py, gate.py, gen.py, volume.py, thresholds.py, slate.py, verify.py, market_guard.py, nfl_injury_watch.py, nfl_inactives_poll.py.
- **Verify:**
  - GATE line printed (last good build: GATE 536/150/386);
  - verify.py `VERIFY OK` (last: 1,709 rows);
  - gen.py `NO-MARKET CHECK OK`;
  - audit_bak/publish_<stamp>/ exists before the publish folder changes;
  - ▽ tags show on metrics under 90% (model_flags lower_probability).
- **Citations:** R-06, R-17, R-19, R-20, NB-1.

## SOP-2 Post-game grading and self-improvement round
- **Trigger:** a game finished (nflverse pbp shows Final), or a queued hypothesis is ready. Routine: daily 10 AM, script-gated (see routine review).
- **Steps:**
  1. Gate: skip model work when no game finished since the last graded slate and no QUEUED row in backtest/HYPOTHESES.md has its data ready. Write one DONE line instead.
  2. Grade the frozen published lines with hit = actual >= published, under one fixed VOID/DNP policy (R-30). Count every projected player.
  3. Break misses into causes: injury or early exit, blowout script, weather, role change, variance (R-31).
  4. Pick the next QUEUED R15 rows. Name the football mechanism first and cap the inputs (R-32). Don't chase one outlier week (R-33).
  5. Test walk-forward on the 2026 sets (W5, W6, W7 early, W7 late, MNF, plus new weeks) and 2022-25 history. Tune inside the loop (R-19, R-20). Count every trial (R-01). Check significance (R-27, R15-19) and PBO for grids (R-03).
  6. **KEEP rule:** go live only if the change is better or equal on every set, better somewhere, beats the matched-hit live frontier, passes history and does not lower winners. Otherwise record FAIL in HYPOTHESES.md and LOG.md.
  7. A live change needs a backup in audit_bak/<round>/ with revert.sh, a scratch build in /workspace/fb_r13 (`./build.sh OUT`), and GATE, VERIFY and NO-MARKET checks OK.
- **Owner:** Football IQ Bot. A change that fails the KEEP rule goes to James (via Chief of Staff) as a recommendation only.
- **Tools:** backtest/ harnesses (improve_round*/), HYPOTHESES.md, LOG.md, fb_r13/build.sh.
- **Verify:**
  - a write-up backtest/IMPROVE_ROUND<n>_<date>.md exists with a "Live change" section;
  - the HYPOTHESES rows have a verdict;
  - model_flags.json diff equals the documented change (or none).
- **Citations:** R-01, R-02, R-03, R-19, R-20, R-21, R-22, R-27, R-29 to R-33, C-01.

## SOP-3 Weekly survivor pick (model strength only)
- **Trigger:** after the Wednesday full build. Recheck after the Friday injury rebuild.
- **Steps:**
  1. Rank this week's teams by the model's own win probability and margin (gen.py game files plus elo_pick.py, football results only). Never use market win probability or spreads (NB-1).
  2. Remove teams already used this season. The used list lives at /workspace/football/survivor/used.csv; it is not built yet, and James confirms the used teams once.
  3. Prefer the top team whose starting QB is confirmed and who has no key-starter doubt after Friday (R-17).
  4. Show the measured winner rate with the pick (winner ▽ .67, 60 of 89, backtest; model-only 56 of 89). Give one backup pick.
- **Owner:** Football IQ Bot drafts; Chief of Staff delivers to James.
- **Tools:** gen.py output, elo_pick.py, model_flags lower_probability.winner.
- **Verify:**
  - the pick is not in used.csv;
  - its QB is confirmed in the dated note;
  - the message has no line or market words (market_guard scan, SOP-4).
- **Citations:** R-28, R-36, R-37 (early-season prior), NB-1.

## SOP-4 No-betting-data guard
- **Trigger:** every data download, every load, every build, and before any message or report goes out.
- **Steps:**
  1. market_guard.py strips market columns on download (data_refresh.py) and on load (stats.py, gen.py).
  2. gen.py runs the NO-MARKET CHECK and fails the build on any market field.
  3. Round 12 market scripts raise SystemExit (BARRED). Don't revive them.
  4. Never open audit_bak/no_market_20261027_054948/QUARANTINE_market_data_DO_NOT_READ/ or the older /workspace/Sports-Betting-* and /workspace/betting/ docs for football work.
  5. New shared snippets must be checked for odds, spread or overUnder fields before use. nfl_game_pull.py fails this check today.
  6. Book advice that is line-based goes to CONFLICTS (C-02 to C-05); James's rule is kept.
- **Owner:** Football IQ Bot. Technology owns the snippet fixes.
- **Tools:** market_guard.py, gen.py, `rg -i "spread|overUnder|odds|moneyline|vegas" <file>`.
- **Verify:**
  - `NO-MARKET CHECK OK` in the build output;
  - `rg -il "vegas_wp|overUnder|moneyline" /workspace/football/week*_build` returns nothing.
  - A restore happens only on James's explicit reversal (RESTORE.md).
- **Citations:** NB-1, C-02 to C-05.
