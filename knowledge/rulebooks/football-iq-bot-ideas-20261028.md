# Football IQ Bot: ideas to help James more in football analysis (Oct 28 2026 ET)
All ideas use football metrics only. No betting or line data (NB-1).

## 1. Opponent scouting card per game (studs, soft spot, tendencies)
- **What:** one script-built card per Week N game from free nflverse pbp:
  - pass rate by down and distance;
  - what the defense allows by depth, field location and run gap;
  - early-down success and explosive plays for and against;
  - the 2 "studs" to avoid and the 1 "soft spot" to attack.
  It goes into each game file as context; it changes no numbers until a KEEP-rule test passes.
- **Why:** James gets the football reasons behind each projection, not just numbers. It also feeds the queued R15-06/07/15/16 tests (R-09, R-10, R-11, R-23, R-24).
- **Effort:** about 1 day, one pandas script (tendency_card.py) on the pbp already downloaded.
- **Grok cost:** none to build each week (script). About 1 turn to review the format once.
- **Who else:** nobody required. Technology can schedule it after data_refresh.py.

## 2. Weekly "why we missed" report (miss-cause breakdown, R15-21)
- **What:** after each window final, a script tags every floor miss as injury or early exit, blowout script, weather, role change or plain variance (pbp + injury files + wx.py). It prints shares per category and the 3 biggest misses with one-line causes.
- **Why:** it shows James whether the six ▽ categories (rec yds .81, rush yds .77, rush+rec .75, team sacks .83, team FGs .87, receptions .88) miss from fixable causes or from variance, and points the next tests at the right fix (R-30, R-31).
- **Effort:** about half a day on top of regrade_james.py.
- **Grok cost:** 0 per week (script output). Optionally 1 turn for a 5-line summary.
- **Who else:** Technology (optional) to add it to the Monday grading job.

## 3. Season-long survivor planner (model strength only)
- **What:** each week, project the model's win probability for every remaining team-week (Elo walk-forward + the rest, injury and travel inputs already in gen.py). Then pick the path that maximises the chance of surviving the season, not just this week. Show the pick, a backup and the teams being "saved" for later weeks.
- **Why:** the survivor pick gets better than "best team this week" with no new data, and the measured winner rate (.67 backtest) is disclosed with it (R-28, R-36, R-37).
- **Effort:** about 1 day: a used-teams file + a small dynamic-programming or greedy-lookahead script over the schedule.
- **Grok cost:** 0 per week (script). About 1 turn to explain the first plan.
- **Who else:** James once, via Chief of Staff, for the teams already used this season. Default: none used.

## Process feedback
- Rate limits cut runs. Small saved steps plus "check what exists first" worked: nothing was redone this run. Keep handing out orders as numbered steps with file paths.
- "53 books" in the order was the line count of library-by-bot/football-iq.md. Real routed books: 41 (40 listed + #1988). A count field in that file would prevent this.
- The daily self-improvement routine also runs on days with no new games (Round 14, Oct 27: "No new games"). A script gate (no Final game and no ready hypothesis means a DONE line) is the cheapest Grok saving for this bot.
- Shared snippets need a no-betting review before other bots adopt them: nfl_game_pull.py carries ESPN spread/total.
