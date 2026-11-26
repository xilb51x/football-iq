# QA: Week 12 projection inputs, floors and ceilings (Nov 26 2026, ET)

James (Nov 26): "QA the script, it seems it's not pulling all the data and using that data to come up with ceilings and floors based on football metrics at all."
Evidence: Actions run 45868067811 (Nov 26 12:30 PM ET full build, branch fix/runner-week-advance-w12), its artifact PUBLISHED.json / full_dist.json,
the live dashboard slate.json, the run log, the box bundle copy of football/*.py (bundle built Nov 24 8:08 PM ET) and git main 89df046. Nothing was run on the box;
spot checks are pandas reads of the same nflverse play-by-play (weeks 1-11).

## 1. What the Week 12 run actually used

The runner ran the Nov 24 box bundle code (run log: "bundle built 2026-11-24T20:08:24-05:00", only verify.py overlaid). That run.sh has no `wx.py` and no depth/snap refresh step
(git main run.sh:28 has both). The bundle's wx.json holds Week 11 games only (WAS_NYG ... LAC_BAL), so every Week 12 game fell to the "weather.gov hourly NOT FOUND" branch with
the 8.1 flag false (gen.py:317 path). Zero of 14 games had a weather input; PUBLISHED.json has no weather text at all. PR #37 (git-code overlay) fixes the code path.

| Input | Pulled this run? | Read by the model? | Moves the numbers? |
|---|---|---|---|
| Play-by-play 2026 wk1-11 (+ Wed GB@LA) | yes, 12:30 PM | gen.py:8-9, volume.py | yes: plays, pass rate, att, YPA, shares, catch%, yds/target, YPC, pts/drive |
| Snap counts | yes, 12:30 PM (Actions data_refresh) | volume.py active_weeks (8+ snaps) | yes: which games are in each player's log |
| Depth charts | yes, 12:30 PM | gate (roster) + IQ F1 OL-starter-out | only through the gate / F1 |
| Injuries NFL.com + ESPN | yes, 12:30 PM (Wed report = latest) | gate.py, volume.py injury redistribution | yes: Out removed, shares redistributed, Questionable blanked |
| Starting QB (notes/week12.json, 11 teams) | yes (git) | gen.py:31-33, stale_qb_check | yes: QB log; 4 new starters get 4.4 terms |
| Weather | NO (bundle had no wx.py; wx.json = Week 11) | gen.py:301-318 | would only move numbers via the 8.1 flag; flag was false for every game |
| Opponent pace (plays allowed, pass rate faced) | from pbp | volume.py:60,72 | yes, small (shrunk n/(n+3)) |
| Opponent pass/run defense quality | from pbp | NOT USED (volume.py:92,229; gen.py:382 "R17 opponent terms removed") | no |
| Opponent points allowed | from pbp | NOT USED in team points (gen.py:382) | no (only the 25% Elo total blend sees the opponent) |
| Game script (projected margin) | derived | volume.py:69-70, 230 | yes: pass rate, RB yds x1.03/0.97 |
| Travel / rest / home field | schedule | gen.py score adj (rest diff, 8.2 flags, +1.5 home) | team points only |
| Officials, sec/play, OL continuity, ST penalties, PROE | bundle: NOT FOUND; main: pulled | display only (PR #27) | no |
| NGS / FTN / participation / PFR adv, PFF, TWP | 404 / paid | n/a | no |

## 2. How floors and ceilings are really made

Only the prediction (median) is player-specific. Every published floor and ceiling is a fixed formula of that one number:
- floor = round(k x prediction) with one k per stat (publish_conservative.k, fitted through week 7): pass yds 0.59, completions 0.66, pass att 0.72,
  rush att 0.47, rush yds 0.50, rec yds 0.49, rush+rec 0.69, team points 0.50, team total yards 0.65 (thresholds.py:93-114);
- receptions / team sacks / pass TDs / team FGs floor = Poisson quantile at the ROUNDED prediction (thresholds.py:99-105, 116-121). Receptions tau .91 makes the floor 1 for
  every prediction from 1 to 4;
- ceiling = prediction + z x sqrt(prediction x 10 yds / 1 count), z fitted through week 7 (triplet_lib.py:33);
- the "▽ floor reached NN%" tag is one constant per stat (receptions 88%, rec yds 81%, rush yds 77%, rush+rec 74%), fitted through week 7, identical for every player (triplet_lib.py:70-80).
The volume model does compute a per-player spread (volume.py:36 two(): game-log percentiles / mean ± 0.84 SD), but VP.pkl keeps only floor and median (volume.py:369)
and thresholds.py:148 ignores that floor for publishing.

Week 12 slate (run 45868067811): 694 floor/prediction/ceiling lines, 230 blanks.
- 598 of 598 non-Poisson-team floors equal k x prediction or the Poisson rule exactly; 557 of 628 ceilings equal the z formula exactly (the other 71 are rush+rec raised to the rec yds ceiling).
- Receptions: 171 lines, 8 distinct floor/pred/ceiling triplets (1/2/4 x60, 1/1/2 x45, 1/3/6 x36). Rec yds: 141 lines, 21 distinct.
- 199 of 471 published floors sit below the model's own per-player floor (full_dist.json). Pass yds: average published floor 133 vs the model's own floor 182.
- 34 graded lines read 0 ("0 rec yds", "0 receptions", "0 pass TDs", "0 team FGs"): automatic hits. One "(100%)" probability (rulebook R-15).

## 3. Spot checks (2026 game logs, weeks 1-11, nflverse pbp)

| Player | Stat | His games | Low / median / high game | Published floor / pred / ceiling |
|---|---|---|---|---|
| Josh Allen (BUF) | pass yds | 10 | 196 / 250 / 334 | 130 / 220 / 335 |
| Patrick Mahomes (KC) | pass yds | 10 | 165 / 259 / 382 | 180 / 305 / 440 |
| James Cook (BUF) | rush yds | 10 | 57 / 101 / 157 | 45 / 90 / 140 |
| Travis Kelce (KC) | receptions | 10 | 2 / 4 / 9 | 1 / 4 / 7 |
| Rashee Rice (KC) | rec yds | 7 | 19 / 53 / 88 | 30 / 65 / 135 |
| Khalil Shakir (BUF) | rec yds | 10 | 6 / 47 / 101 | 20 / 40 / 95 |
Predictions track the player's own usage (Allen 29 att = BUF plays x pass rate with a lead-script cut; Cook 19 carries = carry share x team rushes, x0.91 calibration).
Floors are 0.5 x prediction regardless of how steady the player is: Cook's worst game (57) and Allen's worst (196) are far above their floors.
Opponent defense never entered: KC and BUF allow 6.26 / 6.41 YPA vs league 7.07, 3.49 / 3.76 YPC vs 3.94.
Weather never entered: at kickoff KC@BUF has 100% rain, 13 mph wind, 40 mph gusts (weather.gov grid) and ESPN gust 27; DEN@PIT 17 mph sustained; NO@CIN gust 24-25.
With main code all three would set 8.1 (pass rate -0.02, pass/rec yds -5%, team score -1 each); the published lines carry none of it.

## 4. Bugs and gaps, ranked by impact

1. Runner used stale bundle code: no weather pull, Week 11 wx.json, no officials (fixed by PR #37, open).
2. Floors and ceilings are formula transforms of the median (k ~0.5), not the player's distribution, and the k / z / ▽ rates were fitted through week 7 and never refit (rulebook line 12 forbids "hedged with lower floors"; R15-10, R15-14 queued). Needs a backtest; not changed here.
3. No opponent defensive quality in player or team numbers (removed in backtest R17; R19-03 failed the keep rule; R15-06/07 queued, never built). Needs a decision/backtest.
4. 8.1 trigger used the kickoff hour only; its gust path needed an ESPN gust, and the weather.gov "that day" gust list is the UTC calendar day of the local date, which ends before kickoff for night games. Heavy rain/snow never read. FIXED here (wx_rule.py); precipitation trigger ON (James OK Nov 26 1:36 PM ET), effect size untested.
5. wx_kick.json (kickoff-window gust/sustained) was only written for Open-Meteo games; weather.gov games printed "None" / Oct 18 values. FIXED (wx.py writes every game, full pull resets the file).
6. 34 zero-floor graded lines (automatic hits) inflate measured hit rates. FIXED: published as blanks with the reason (flag drop_zero_floor, default on).
7. "(100%)" / "(0%)" probabilities. FIXED: shown as >99% / <1%.
8. No per-build record of which inputs were fresh, missing or display-only. ADDED: input_audit.py writes INPUT_AUDIT.md/json after every build (report only, never fails the build).
9. Poisson floors use the rounded prediction as lambda; minor, left for the floor backtest.
10. GB@LA (played Wed) still in full_dist.json; cosmetic.

## 5. Needs a source or a decision
- Precipitation trigger for 8.1: ON per James (Nov 26 1:36 PM ET); its effect size is untested.
- Per-player floors from the player's own distribution (or NB/empirical-Bayes, R15-02/R15-10) to replace k x median, and refit k/z/▽ through week 11: backtest on Actions.
- Opponent defense multipliers (R15-06/07/12): backtest.
- OC/DC play-callers, crew tendencies, second depth-chart source, H2H definition, situational 8.6 list, stadium kicker adjustment: no source yet.
