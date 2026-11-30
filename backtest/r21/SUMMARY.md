# Round 21: every audit metric wired (summary for CTO review)

James, Nov 30 2026 (t233u): "wire all metrics thats the whole point". Ran on GitHub Actions only, never on the box: [run 46504866243](https://github.com/xilb51x/football-iq/actions/runs/46504866243), about 35 seconds of compute after downloads.
Data: public nflverse play-by-play, games.csv (referee, coaches, stadium, starting QB ids), snap counts, players and NGS passing, 2021-2026 regular season (2021 warm-up). No betting, line, odds or Kalshi column is read; the BAN regex is asserted on every frame.
Walk-forward: every week's weights, shrink flags and band quantiles are fit on earlier weeks only. Held-out seasons for OOS effects: 2023, 2024, 2025, 2026 W1-12 (MNF pending).
Prediction proxy: trailing mean of the player's last 8 active games (same as R13/R14/R20). **Before** = the live rules on that proxy (k fit through week 7, Poisson for receptions/TDs/INTs, A2 rec yds, sqrt ceiling). **After** = proxy x metric-layer multiplier, floors and ceilings from per-player bands.

## What changed in the code

- `football/metric_layer.py`: registry of the 25 audit items (the audit's 8 partial + 14 not-wired rows, with multi-metric rows split), 32 features, the combine rule (ridge weight per SD, shrink x0.25 when OOS hurt, total move capped +-25% per rule 11.4) and per-player bands. Live code only reads `metric_state.json`.
- `backtest/r21/r21_bt.py`: builds every feature pre-kickoff, fits weights weekly, backtests, and writes `metric_state.json` for the upcoming week.
- `.github/workflows/football-metrics-r21.yml`: unit tests + refit. After merge it runs Tue/Thu/Sun 6 AM ET and pushes `metric_state.json` to the data branch `football-metrics` (never main).
- `football/thresholds.py`: for every player stat line and team points (plus pass TDs and INTs), the metric layer replaces the k / Poisson / A2 floor and the z ceiling when a fresh state row exists. Otherwise the old rules run unchanged. OFF SWITCH: `rules/flags_override.json` `metric_layer.enabled=false`.
- `football/explain.py`: every write-up lists every metric with its input, fitted weight, shrink flag, OOS effect and the change it made to that line (including 0). When the layer is off for a build, the old gap list says why.

## Hit rates and MAE, before -> after (held-out 2023-2026 pooled)

| stat | n | MAE | floor hit | floor / prediction | prediction hit (actual >= pred) | ceiling coverage | ceiling / prediction |
|---|---|---|---|---|---|---|---|
| pass att | 1944 | 7.55 -> 7.56 | 84.3% -> 90.6% | 0.72 -> 0.58 | 50.3% -> 50.4% | 86.1% -> 85.0% | 1.28 -> 1.28 |
| completions | 1944 | 5.28 -> 5.29 | 86.1% -> 91.6% | 0.66 -> 0.56 | 52.9% -> 52.4% | 85.3% -> 85.4% | 1.29 -> 1.31 |
| pass yds | 1944 | 64.89 -> 64.78 | 86.0% -> 92.1% | 0.59 -> 0.44 | 49.2% -> 49.1% | 93.3% -> 88.4% | 1.52 -> 1.43 |
| pass TDs | 1944 | 0.92 -> 0.92 | 91.7% -> 91.7% | 0.33 -> 0.32 | 61.3% -> 62.0% | 87.0% -> 89.4% | 1.61 -> 1.70 |
| INTs | 1944 | 0.69 -> 0.69 | 99.4% -> 93.4% | 0.02 -> 0.22 | 68.5% -> 65.6% | 87.7% -> 93.3% | 1.87 -> 2.52 |
| rush att | 3263 | 4.33 -> 4.31 | 87.7% -> 92.1% | 0.47 -> 0.42 | 47.8% -> 48.9% | 88.8% -> 91.3% | 1.54 -> 1.64 |
| rush yds | 3263 | 25.67 -> 25.51 | 73.6% -> 91.3% | 0.50 -> 0.25 | 42.3% -> 42.2% | 88.5% -> 89.9% | 1.77 -> 1.92 |
| receptions | 9748 | 1.69 -> 1.68 | 87.4% -> 89.3% | 0.39 -> 0.30 | 51.4% -> 51.8% | 92.6% -> 85.7% | 1.80 -> 1.49 |
| rec yds | 9748 | 23.27 -> 23.18 | 82.8% -> 92.0% | 0.34 -> 0.17 | 40.7% -> 41.2% | 94.0% -> 85.6% | 2.32 -> 1.83 |
| rush+rec yds | 3263 | 29.65 -> 29.43 | 64.8% -> 91.2% | 0.69 -> 0.30 | 43.3% -> 43.1% | 88.2% -> 86.6% | 1.67 -> 1.66 |
| team points | 1988 | 7.86 -> 7.77 | 88.9% -> 90.9% | 0.50 -> 0.46 | 51.4% -> 53.0% | 85.0% -> 86.5% | 1.45 -> 1.50 |

2026 only is in R21_RESULTS.md. Reading the table:
- **Floors now reach the 90% target for every stat except receptions (89.3%).** The live k floors, frozen at week 7, were landing at 65-89% (rush+rec yds 64.8%, rush yds 73.6%, rec yds 82.8%).
- **The cost is lower floors.** Hitting 90% honestly needs floors further below the prediction, for example rec yds 0.34 -> 0.17 of the prediction and rush yds 0.50 -> 0.25. INT floors go the other way (0.02 -> 0.22): some QBs now get a real 1-INT floor at 93%.
- **Receptions cannot reach 90%.** Its quantile is already at 0. The 'a 1+ count never publishes as 0' rule caps the hit rate at about 89%.
- **MAE improves for 7 of 11 stats**, mostly a little (pass TDs and INTs flat): team points 7.86 -> 7.77 (2026: 8.03 -> 7.66), rush yds 25.67 -> 25.51 and rush+rec yds 29.65 -> 29.43. Pass att and completions are flat to slightly worse (+0.01).
- **Ceilings are tighter where coverage was above target** (pass yds 93% -> 88%, rec yds 94% -> 86%) and wider for rush stats and INTs.

## Per-metric table

Weight = ridge coefficient per 1 SD of the input, as a fraction of the prediction, from the latest fit; the table shows the stat where it matters most. OOS = change in MAE on held-out seasons when the feature is included, as % of MAE (positive = it helps). 'Shrunk on' = stats where the weight is x0.25 because the feature hurt out of sample on earlier weeks. Nothing is dropped: every feature stays wired and shows in every write-up.

| audit item | metric | source | wired | strongest weight (stat) | OOS effect (helps / hurts, best and worst) | shrunk on |
|---|---|---|---|---|---|---|
| Depth charts | OL starters out (depth chart) (ol_out) | pbp: nflverse snap counts: the team's top-5 OL by snaps over its last 4 games who are not on this game's snap list (inactive proxy; live = 0 until inactives) | yes | +0.028 (INTs) | 4 / 4; best team points +0.13%; worst pass att -0.06% | 10 of 11 |
| Line health | Line health (pressure allowed) (line_health) | pbp: nflverse pbp: (sacks + QB hits) per dropback allowed by this offense, last 10 games, shrunk to league | yes | -0.017 (INTs) | 0 / 9; worst rush+rec yds -0.05% | 10 of 11 |
| Career weather splits | QB career wind split (wind_split) | pbp: nflverse pbp + schedule wind: starting QB's EPA/dropback in 15+ mph outdoor games minus calm, shrunk (n/(n+150)); applies only when the game is windy | yes | -0.010 (rush+rec yds) | 2 / 4; best completions +0.02%; worst team points -0.01% | 10 of 11 |
| Explosive-play rates | Explosive-play matchup (explosive) | pbp: nflverse pbp: offense 20+ yard play rate plus opponent 20+ yard rate allowed, each vs league | yes | -0.021 (rush yds) | 4 / 5; best completions +0.07%; worst rush yds -0.05% | 6 of 11 |
| Game-state role splits (5.5) | Lead/trail role split (state_split) | pbp: nflverse pbp: player's share when trailing by 8+ minus share when leading by 8+, times our expected margin from prior point differential (no lines) | yes | +0.019 (rush yds) | 5 / 4; best INTs +0.24%; worst rec yds -0.07% | 8 of 11 |
| People / place / matchup write-ups | Unit matchup (EPA) (matchup) | pbp: nflverse pbp: offense EPA/play vs league plus opponent defense EPA/play allowed vs league | yes | -0.098 (team points) | 4 / 7; best team points +0.39%; worst INTs -0.61% | 7 of 11 |
| Anytime-TD model | Red-zone opportunity share (rz_share) | pbp: nflverse pbp: player's share of team targets+carries inside the 20 minus his overall share (anytime-TD model input) | yes | -0.017 (INTs) | 1 / 4; best rush att +0.02%; worst pass yds -0.03% | 8 of 11 |
| Per-player distribution floors | Per-player floor/ceiling band | player's own last <=16 active games, quantile ratio shrunk to the position ratio; quantile refit weekly to the 90% floor target | yes (floors/ceilings, all 11 stats) | quantile refit weekly | floor hit at 90% target, see table above | - |
| Officials / referee crews | Referee crew tendencies (ref_pen) | pbp: nflverse games.csv referee + pbp: crew's accepted penalties and total offensive plays per game, prior games, shrunk (k=8) | yes | +0.013 (receptions) | 3 / 4; best rush+rec yds +0.06%; worst INTs -0.04% | 9 of 11 |
| Officials / referee crews | Referee crew tendencies (ref_plays) | pbp: nflverse games.csv referee + pbp: crew's accepted penalties and total offensive plays per game, prior games, shrunk (k=8) | yes | -0.045 (INTs) | 4 / 5; best team points +0.09%; worst rush yds -0.03% | 9 of 11 |
| Seconds per play | Seconds per play (pace) (pace) | pbp: nflverse pbp: game-clock seconds between snaps on the same drive in neutral states (|score diff| <= 8, Q1-3), both teams, vs league | yes | +0.012 (rush+rec yds) | 2 / 7; best team points +0.05%; worst rush+rec yds -0.10% | 11 of 11 |
| OL continuity | OL continuity (ol_cont) | pbp: nflverse snap counts: overlap of the last two games' top-5 OL by snaps | yes | +0.027 (rush+rec yds) | 4 / 5; best rush att +0.30%; worst pass TDs -0.03% | 6 of 11 |
| ST penalties | Special-teams penalty yards (st_pen) | pbp: nflverse pbp: penalty yards charged to this team on special-teams plays per game, shrunk | yes | +0.016 (rush yds) | 3 / 8; best rec yds +0.07%; worst completions -0.04% | 10 of 11 |
| PROE | Pass rate over expected (PROE) (proe) | pbp: nflverse pbp pass_oe (nflfastR expected pass model; football state only) | yes | +0.042 (rush yds) | 8 / 2; best pass att +0.32%; worst team points -0.22% | 3 of 11 |
| Opponent pass/run defense quality | Opponent pass/run defense (opp_pass) | pbp: nflverse pbp: opponent net yards per dropback allowed and yards per carry allowed, last 10 games, shrunk k=4 (re-built shrunk after R17/R19-03) | yes | +0.029 (rec yds) | 6 / 5; best team points +0.53%; worst rec yds -0.04% | 5 of 11 |
| Opponent pass/run defense quality | Opponent pass/run defense (opp_run) | pbp: nflverse pbp: opponent net yards per dropback allowed and yards per carry allowed, last 10 games, shrunk k=4 (re-built shrunk after R17/R19-03) | yes | +0.043 (rush yds) | 6 / 5; best rush yds +0.41%; worst completions -0.07% | 7 of 11 |
| Opponent points allowed | Opponent points allowed (opp_pts) | pbp: nflverse games.csv scores: opponent points allowed per game, last 10, shrunk | yes | -0.077 (INTs) | 7 / 2; best team points +1.56%; worst pass TDs -0.04% | 6 of 11 |
| Play-caller identity / DC tenure (F2) | Play-caller and coordinator tenure (hc_ten) | proxy: nflverse games.csv coach names 1999+: head-coach seasons with the team (play-caller proxy) for both teams. Coordinator (OC/DC) names are not in free structured data; stage 2 adds PFR team pages | yes | +0.033 (rush+rec yds) | 2 / 8; best team points +0.01%; worst rush att -0.01% | 10 of 11 |
| Play-caller identity / DC tenure (F2) | Play-caller and coordinator tenure (opp_hc_ten) | proxy: nflverse games.csv coach names 1999+: head-coach seasons with the team (play-caller proxy) for both teams. Coordinator (OC/DC) names are not in free structured data; stage 2 adds PFR team pages | yes | -0.034 (team points) | 6 / 3; best team points +0.32%; worst INTs -0.05% | 6 of 11 |
| Personnel grouping matchups (5.3) | Personnel usage (same-position players on field) (personnel) | proxy: nflverse snap counts: summed offense snap % of the player's position group (WR / TE / RB) = average count on the field, last 4 games, vs league (participation/FTN 2026 404) | yes | -0.006 (rush+rec yds) | 0 / 2; worst rush att -0.02% | 5 of 11 |
| NGS / FTN / PFF pressure, blitz, coverage | Pressure, coverage and time to throw (opp_pressure) | partial-data: pbp proxies: opponent (sacks + QB hits)/dropback and completion % over expected allowed; NGS avg time to throw when nflverse has the season (neutral when 404) | yes | -0.033 (pass TDs) | 3 / 3; best team points +0.36%; worst rush yds -0.07% | 8 of 11 |
| NGS / FTN / PFF pressure, blitz, coverage | Pressure, coverage and time to throw (opp_cov) | partial-data: pbp proxies: opponent (sacks + QB hits)/dropback and completion % over expected allowed; NGS avg time to throw when nflverse has the season (neutral when 404) | yes | +0.052 (pass TDs) | 6 / 4; best INTs +0.12%; worst pass att -0.11% | 6 of 11 |
| NGS / FTN / PFF pressure, blitz, coverage | Pressure, coverage and time to throw (qb_ttt) | partial-data: pbp proxies: opponent (sacks + QB hits)/dropback and completion % over expected allowed; NGS avg time to throw when nflverse has the season (neutral when 404) | yes | -0.062 (INTs) | 4 / 5; best receptions +0.09%; worst rush+rec yds -0.02% | 7 of 11 |
| Head-to-head, same personnel | Head-to-head vs this opponent (h2h) | pbp: nflverse pbp: player's prior games vs this opponent, actual / his prior trailing mean, shrunk n/(n+4) | yes | -0.037 (pass TDs) | 2 / 4; best rush+rec yds +0.15%; worst pass TDs -0.03% | 8 of 11 |
| Situational 8.6 | Situational spots (letdown) | pbp: nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games) | yes | -0.012 (INTs) | 1 / 6; best pass att +0.01%; worst team points -0.11% | 11 of 11 |
| Situational 8.6 | Situational spots (lookahead) | pbp: nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games) | yes | -0.010 (rush att) | 0 / 7; worst team points -0.08% | 10 of 11 |
| Situational 8.6 | Situational spots (revenge) | pbp: nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games) | yes | -0.021 (pass TDs) | 0 / 5; worst completions -0.06% | 11 of 11 |
| Situational 8.6 | Situational spots (hotseat) | pbp: nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games) | yes | -0.010 (team points) | 3 / 4; best rush yds +0.02%; worst INTs -0.01% | 10 of 11 |
| Stadium kicker adjustment | Stadium kicking factor (kick_stadium) | pbp: nflverse pbp: FG makes minus distance-expected makes at this stadium (prior seasons' league rate by 5-yd bin), shrunk k=40 kicks | yes | +0.033 (pass TDs) | 2 / 6; best team points +0.14%; worst INTs -0.03% | 8 of 11 |
| QB chemistry / years-together | QB-receiver chemistry (chem) | pbp: nflverse pbp + games.csv starting QB id: receiver's completion over expected on prior targets from this game's starting QB, shrunk k=30 | yes | -0.038 (rec yds) | 2 / 0; best rec yds +0.18% | 3 of 11 |
| 3.8 blitz rate | Blitz rate (3.8) (opp_blitz) | proxy: nflverse pbp: share of the opponent's sacks/QB hits credited to defensive backs (blitz proxy; FTN blitz data 2026 404) | yes | -0.020 (pass TDs) | 5 / 4; best rush att +0.25%; worst INTs -0.01% | 8 of 11 |
| 3.9 rush-EPA matchup notch | Rush-EPA matchup (3.9) (rush_epa) | pbp: nflverse pbp: offense rush EPA/carry vs league plus opponent rush EPA allowed vs league | yes | -0.036 (INTs) | 7 / 2; best INTs +0.13%; worst rush yds -0.04% | 6 of 11 |
| Weather 8.1 precipitation effect size | Precipitation (precip) | pbp: backtest: nflverse pbp game weather text (rain/snow/showers) outdoors; live: the hourly forecast line (weather.gov / Open-Meteo) | yes | -0.030 (rec yds) | 5 / 6; best pass yds +0.20%; worst completions -0.06% | 8 of 11 |

**Plain reading:** the big, consistent gains come from opponent points allowed (team points +1.6% MAE), opponent pass/run defense (rush yds +0.4%, team points +0.5%), PROE (pass att +0.3%, rush yds +0.3%), OL continuity (rush att +0.3%), QB-receiver chemistry (receptions/rec yds +0.2%) and the blitz proxy (rush att +0.25%). Situational spots, line health, seconds per play, own head-coach tenure and personnel mostly hurt out of sample, so their weights are shrunk toward 0 and the write-up says so. Opponent head-coach tenure helps on 6 of 9 stats. Opponent defense quality, the feature R17 and R19-03 rejected, now helps team points and rushing once it is shrunk (k=4) and fit jointly. It still slightly hurts pass yds and rec yds, where it is shrunk.

## Data still missing (what it would take)

Source probes from this run (all free nflverse release assets):
- **FTN charting 2026: now AVAILABLE** (346 KB, probably partial weeks). Stage 2 replaces the DB-pressure blitz proxy with FTN `n_blitzers`, adds box count (`n_defense_box`) for rush and interception-worthy throws for INTs. FTN covers 2022+, so the backtest would have 2022-2026.
- **PFR advanced stats 2026: AVAILABLE** (weekly passing: times blitzed, hurried, pressured). Stage 2 cross-checks the pressure proxy.
- **NGS passing 2026: AVAILABLE and wired** (time to throw, 2023-2026 seasons in the file). The earlier seasons fall back to neutral.
- **Participation 2026: still 404.** True personnel groupings (11/12/21) and coverage shells need it. Until then personnel is the snap-count proxy (average WR/TE/RB on the field). Paid alternatives: PFF or FTN premium; not bought.
- **Coordinators (OC/DC names, play-caller).** These are not in free structured data. Stage 2 scrapes Pro-Football-Reference team pages (free, 1 page per team-season), or James keeps a 32-row CSV. Today it is head-coach tenure for both teams.
- **Historical precipitation.** The backtest uses the NFL game-book weather text inside pbp (rain/snow/showers). Stage 2 can use the Open-Meteo archive (free, no key) for hourly mm at kickoff by stadium.
- **OL starters out in live.** This is known only after inactives. Live uses 0 until the post-inactives window; wiring it to the gate's Out list is a small follow-up.

## Caveats for review

- The weights are fit against the trailing-mean proxy. Live, they multiply the volume model's prediction, which already carries pace, script, weather and injuries. Some double counting is possible. Recommended: one shadow week (state on, compare F/P/C vs the old rules) before relying on it.
- In the backtest, the starting QB (chemistry, wind split) and OL out come from the game itself, standing in for the confirmed starter and inactives. Weather is the observed game weather, standing in for the forecast.
- With 32 correlated features, individual signs can look odd (for example chemistry is negative per SD but helps OOS). The joint ridge fit and the per-feature ablation are what count.
- Pass TD and INT floors at 90% are often 0, and the existing zero-floor rule then blanks them.
