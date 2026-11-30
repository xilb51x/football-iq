# Round 21: every audit metric wired (summary for CTO re-review)

James, Nov 30 2026 (t233u): "wire all metrics thats the whole point". CTO review 6119991902 failed the first version (run 46504866243). This is the fixed version, re-run on GitHub Actions only, never on the box: [run 46507605013](https://github.com/xilb51x/football-iq/actions/runs/46507605013) (read-only runner on the throwaway branch `backtest/r21-run`, not part of the PR).
Data: public nflverse play-by-play, games.csv (referee, coaches, stadium, starting QB ids), snap counts, players, injury reports and NGS passing, 2021-2026 regular season (2021 warm-up). No betting, line, odds or Kalshi column is read. The BAN regex is asserted on every input frame, every derived frame (team-game, feature, player-game and team-total frames) and the output keys.
Walk-forward: every week's weights, shrink flags and band quantiles are fit on earlier weeks only. Held-out seasons: 2023, 2024, 2025 and 2026 W1-12 (W12 MNF is tonight and not in the data).
Prediction proxy: trailing mean of the player's last 8 active games. **Before** = the live rules on that proxy (k fit through week 7, Poisson for receptions/TDs/INTs, A2 rec yds, sqrt ceiling). **After** = proxy x metric-layer multiplier, with floors and ceilings from per-player bands.

## What changed since the failed review

**Blocker 3, double counting.**
- I did not refit against the volume model's output. That needs walk-forward volume predictions for every backtest week, and those are archived for only a few graded weeks, which is too few to fit 32 weights. So the fit target stays the trailing-mean proxy, and the overlap is removed instead.
- Every feature the volume or team-points model already uses is now **fit as a control only and never applied**. Its delta is always 0, and the write-up shows it as "control only (covered by …)" with the fitted value that was not added again.
  - Player stats (8 features): pace, PROE, lead/trail split, wind split, precipitation, opponent pressure, line health, OL out.
  - Team points (3 more): opponent points allowed, EPA matchup, explosive plays.
- The layer's own move is capped at **±10%**, down from ±25%.
- Live, the layer also sits **inside the shared ±25% 11.4 cap**: `volume.py` now records each line's volume/core ratio (`VPC.pkl`), and layer x volume is clipped to 0.75-1.25 of the core median. Most stacking is now 1.25x; it was about 1.56x.
- Applied per-feature deltas are scaled so they add up to the clipped move.

**Blocker 4, workflow.**
- `refit` job: `contents: read`, `persist-credentials: false`. It runs pip, the tests and the fit with no write token anywhere.
- `publish` job: `needs: refit`, runs on main only (schedule, or dispatch with commit=true), and is the only job with `contents: write`. It runs no pip and no repo code. It downloads the artifact and pushes three files to the `football-metrics` data branch.
- No push trigger. Workflow-level permissions are `{}`.

**Other fixes.**
- **OL out:** comes from the nflverse pre-kickoff injury report (Out/Doubtful) for the team's usual top-5 OL by snaps over the prior 4 games. It is no longer taken from the game's own snaps.
- **Coach tenure:** uses each game's own coach and prior seasons only.
- **Weather:** flagged as the observed-weather stand-in in the results meta and header. Both weather features are controls only.
- **Fail closed:** when week.json is missing, the layer is off (stale check). When the flags file is unreadable, the layer defaults OFF.
- **TD and INT floors:** never above the live Poisson floor (min of the band floor and the old floor). This removes the 1-INT floors from the first version.
- **Tests:** `tests/test_metric_layer.py` now covers controls-only overlap, the shared cap, the TD/INT floor and fail-closed week.json (12 tests). With test_explain that is 23 tests, all passing. The two `test_r19_review` failures also fail on main and need an origin/main checkout.

## Hit rates and MAE, before -> after (held-out 2023-2026 pooled)

| stat | n | MAE | floor hit | floor / pred | zero floors | 85% target option: hit, floor/pred | ceiling coverage | ceiling / pred |
|---|---|---|---|---|---|---|---|---|
| pass att | 1944 | 7.55 -> 7.58 | 84.3% -> 91.6% | 0.72 -> 0.55 | 0% -> 0% | 85.0%, 0.70 | 86.1% -> 85.1% | 1.28 -> 1.28 |
| completions | 1944 | 5.28 -> 5.28 | 86.1% -> 91.5% | 0.66 -> 0.56 | 0% -> 0% | 85.9%, 0.65 | 85.3% -> 84.9% | 1.29 -> 1.30 |
| pass yds | 1944 | 64.89 -> 65.03 | 86.0% -> 91.9% | 0.59 -> 0.45 | 0% -> 0% | 84.6%, 0.60 | 93.3% -> 88.7% | 1.52 -> 1.43 |
| pass TDs | 1944 | 0.92 -> 0.92 | 91.7% -> 94.1% | 0.33 -> 0.25 | 54.7% -> 65.1% | 92.4%, 0.30 | 87.0% -> 89.1% | 1.61 -> 1.69 |
| INTs | 1944 | 0.69 -> 0.69 | 99.4% -> 99.7% | 0.02 -> 0.01 | 98.8% -> 99.2% | 99.6%, 0.01 | 87.7% -> 93.3% | 1.87 -> 2.52 |
| rush att | 3263 | 4.33 -> 4.31 | 87.7% -> 92.3% | 0.47 -> 0.41 | 0% -> 0% | 86.9%, 0.51 | 88.8% -> 90.8% | 1.54 -> 1.64 |
| rush yds | 3263 | 25.67 -> 25.51 | 73.6% -> 91.1% | 0.50 -> 0.25 | 0% -> 8.9% | 86.7%, 0.32 | 88.5% -> 90.0% | 1.77 -> 1.92 |
| receptions | 9748 | 1.69 -> 1.68 | 87.4% -> 89.3% | 0.39 -> 0.30 | 0.3% -> 0.4% | 85.7%, 0.44 | 92.6% -> 85.7% | 1.80 -> 1.49 |
| rec yds | 9748 | 23.27 -> 23.21 | 82.8% -> 91.9% | 0.34 -> 0.17 | 27.6% -> 40.1% | 87.5%, 0.25 | 94.0% -> 85.8% | 2.32 -> 1.83 |
| rush+rec yds | 3263 | 29.65 -> 29.43 | 64.8% -> 92.1% | 0.69 -> 0.29 | 0% -> 2.2% | 86.8%, 0.39 | 88.2% -> 86.0% | 1.67 -> 1.65 |
| team points | 1988 | 7.86 -> 7.76 | 88.9% -> 91.0% | 0.50 -> 0.44 | 0% -> 0% | 87.2%, 0.55 | 85.0% -> 87.6% | 1.45 -> 1.52 |

2026-only rows are in R21_RESULTS.md.

## Honest reading

- **The floor gains come mostly from lowering floors, not from better prediction.** The live k floors, frozen at week 7, hit 65-89%. Reaching 90% takes floors further below the prediction:
  - rec yds 0.34 -> 0.17 of the prediction, with 40% of rec-yds floors at 0 (was 28%)
  - rush yds 0.50 -> 0.25
  - rush+rec yds 0.69 -> 0.29
  - pass TDs: 65% zero floors (was 55%)

  That is a calibration choice, and the same floor/prediction trade-off as before.
- **Are floors that low useful?** For rec yds, rush yds and rush+rec yds, a 0.17-0.30x floor says little beyond "he plays". The **85% option** keeps the calibration fix and is still well above today's live hit rates (rush+rec 64.8%, rush yds 73.6%):
  - rec yds 0.25x, rush yds 0.32x, rush+rec 0.39x
  - pass yds 0.60x (about the same as today's 0.59x, but calibrated at 85%)

  My recommendation is 90% for count stats (attempts, completions, receptions, team points) and 85% for yardage. **That is James's call.** Today it is one constant, `FLOOR_TARGET` in metric_layer.py. Making it per stat is a one-line change.
- **INT floors no longer move up.** The first version raised INT floor/pred from 0.02 to 0.22, giving 1-INT floors at 93%. TD and INT floors are now capped at the live Poisson floor, so INTs stay at 0.02 -> 0.01 with a 99.7% hit rate.
- **MAE:** better for 6 of 11, flat for 3 (completions, pass TDs, INTs), and slightly worse for 2 (pass att +0.03, pass yds +0.14).
  - Better: team points 7.86 -> 7.76, rush yds 25.67 -> 25.51, rush+rec yds 29.65 -> 29.43, rush att, receptions, rec yds.
  - With the overlap features removed and the cap at ±10%, the prediction changes are small. Most of the value is the per-player bands.
- **Ceilings:** tighter where coverage was above the .85 target (pass yds 93% -> 89%, rec yds 94% -> 86%, receptions 93% -> 86%). Wider for rush stats and INTs.
- **Which applied features help out of sample** (sum of held-out MAE gain across the 11 stats, raw units; full table in R21_RESULTS.md):
  - Helps: opponent run defense (+0.15, mostly rush yds), opponent HC tenure (+0.09), OL continuity (+0.08), blitz proxy (+0.07), QB-receiver chemistry (+0.04), head-to-head (+0.03).
  - Slightly hurts, so shrunk x0.25 by the walk-forward rule but kept wired: situational spots, red-zone share, personnel proxy, special-teams penalties, rush-EPA, explosive plays.

## Per-metric table

The full per-metric, per-stat weights (c = control only, s = shrunk) and OOS effects are in [R21_RESULTS.md](R21_RESULTS.md). Every write-up lists every metric with its input, weight, shrink flag, OOS effect and the change it made to that line, including 0 and control-only.

## Data still missing (what it would take)

Source probes from this run (all free nflverse release assets):
- **FTN charting 2026: now AVAILABLE** (346 KB, probably partial weeks). Stage 2 replaces the DB-pressure blitz proxy with FTN `n_blitzers`, adds box count (`n_defense_box`) for rush and interception-worthy throws for INTs. FTN covers 2022+, so the backtest would have 2022-2026.
- **PFR advanced stats 2026: AVAILABLE** (weekly passing: times blitzed, hurried, pressured). Stage 2 cross-checks the pressure proxy.
- **NGS passing 2026: AVAILABLE and wired** (time to throw, 2023-2026 seasons in the file). The earlier seasons fall back to neutral.
- **Participation 2026: still 404.** True personnel groupings (11/12/21) and coverage shells need it. Until then personnel is the snap-count proxy (average WR/TE/RB on the field). Paid alternatives: PFF or FTN premium; not bought.
- **Coordinators (OC/DC names, play-caller).** These are not in free structured data. Stage 2 scrapes Pro-Football-Reference team pages (free, 1 page per team-season), or James keeps a 32-row CSV. Today it is head-coach tenure for both teams.
- **Historical precipitation.** The backtest uses the NFL game-book weather text inside pbp (rain/snow/showers). Stage 2 can use the Open-Meteo archive (free, no key) for hourly mm at kickoff by stadium.
- **Injury reports: AVAILABLE** (nflverse injuries 2021-2026). The backtest OL-out feature now comes from the official pre-kickoff report (Out/Doubtful), not the game's snaps. Live, OL-out is a control only (IQ factor F1 already covers it).
- **Archived forecasts.** There is no free archive of pre-kickoff forecasts, so the backtest uses observed game weather. Wind and precipitation are controls only (8.1 covers them), so this cannot inflate the applied gains.

## Caveats for review

- The fit target is the trailing-mean proxy, not the volume output (see blocker 3 above). The controls-only overlap list and the shared 25% cap are the mitigation. If James wants more certainty, run a shadow week on the archived graded weeks: state on vs the old rules.
- Backtest stand-ins:
  - The starting QB comes from games.csv qb ids, which nflverse pre-fills with projected starters.
  - OL out comes from the pre-kickoff injury report.
  - Weather is observed, not forecast. It is flagged, and it only feeds control features.
- With 32 correlated features, individual signs can look odd. The joint ridge fit and the per-feature ablation are what count.
- Rollback: `football/rules/flags_override.json` `metric_layer.enabled=false`. An unreadable flags file or a missing week.json also turns the layer off.
