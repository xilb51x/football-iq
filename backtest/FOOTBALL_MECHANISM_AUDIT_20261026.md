# Football mechanism audit: hierarchical factor checklist (Oct 26, 2026, ET)

> **Note (Oct 27 2026): betting data barred by James.** The rows that list betting lines / implied totals as a candidate input are withdrawn. They are never to be used or tested.

Method used for every row:
- Walk-forward or out-of-time testing on nflverse data (pbp 2005–26, participation 2018–25, FTN 2022–26, injuries 2009–26, snaps 2013–26, officials 2015–26, contracts).
- 95% CI, with errors clustered by player or season.
- Player effects are measured against the player's own rolling-8 expectation, controlled for trend, scale and experience.

Status labels:
- **IN** = already in the live model (gen.py)
- **REAL** = tested and real but not live (failed KEEP or not yet harness-tested)
- **NULL** = tested, no effect
- **UNTESTABLE** = no data

Only KEEP passers go live. Nothing in R10–R11 passed KEEP. The round-8 package is still applied by the 11:45 PM ET routine and has not been changed.

Sources: HYPOTHESES.md R7–R11; improve_round9/10/11 folders.

## Level 1: game environment
| Factor | Data | Test | Effect (95% CI) | Metrics moved | Status |
|---|---|---|---|---|---|
| Home field | schedules | Elo residual, WF 2015–26 | HFA unbiased (R7-11, coef −0.06); home RB rush +4.6% | winners, rush | IN |
| Crowd noise (stadium visitor false-start rate) | pbp penalties | prior-32-game stadium rate → this game | visitor FS +0.065/g [±0.035]; home margin +0.16 [±0.59] (R11-27) | penalties only | REAL tiny / NULL for margin |
| Attendance / crowd size | not in nflverse | — | — | — | UNTESTABLE (no feed) |
| Weather: wind ≥15 | schedules | controlled | rec −5.9%, rec yds −8.0%, pass yds −9.0%, RB rush +5.1% (R10-27) | pass/rec/rush | IN |
| Weather: cold ≤32F | schedules | controlled | rec −7.4%, pass yds −7.4%, RB rush +9.3% | pass/rec/rush | IN |
| Dome | schedules | controlled | rec +3.1%, rec yds +3.6% | rec | IN |
| Altitude (DEN) | venue | Elo residual | +1.2 pts [−1.0,+3.4] (R10-07) | winners | NULL |
| Turf | schedules | controlled | tiny/null (R10-30) | — | NULL |
| Travel distance | venue coordinates | Elo residual | +0.10 [−0.44,+0.65] (R10-06) | winners | NULL |
| Rest / bye / short week | schedules | Elo residual | null (R9-01..03); long rest rec −4.8% (tiny) | winners | NULL |
| Time zone / West→East early game | schedules | Elo residual | null (R9-04/05) | winners | NULL |
| Prime time | schedules | Elo residual | +0.23 [−0.66,+1.11] (R10-08) | winners | NULL |
| Referee crew penalty rate | officials + pbp | crew prior rate (shrunk), WF | +0.79 penalties/g per SD [±0.17]; crews stable (r .64) (R11-25) | penalties | REAL (penalties only) |
| Referee crew → totals / margin / home flags | officials + pbp | WF | total +0.24 [±0.34]; margin +0.18 [±0.54]; home-flag share unstable (r −.28); home bias −0.26 [−0.57,+0.05] (R10-18) | total, margin | NULL |
| DPI / holding by crew | pbp penalty_type | same as above (pooled) | folded into crew rate; no total/margin effect | — | NULL |

## Level 2: teams and coaches
| Factor | Data | Test | Effect | Metrics | Status |
|---|---|---|---|---|---|
| Team strength (Elo) | schedules | WF | base; acc .642 | winners, margin, TD | IN |
| New / backup starting QB | pbp | Elo residual | −3.9 pts; acc .6414→.6488 (R9-13) | winners | REAL, failed KEEP |
| Neutral PROE | pbp | team OLS | team rush yds −3.9%/SD; player stats null (R11-01/02) | team rush | REAL small |
| Run-stubbornness when trailing | pbp | team OLS | team rush +3.1%/SD; RB rush −3.3% | rush | REAL small |
| Pace (neutral) | pbp | controlled/team | null | — | NULL |
| 4th-down aggression | pbp | controlled | null for player stats | — | NULL |
| Play-action rate | FTN 2022+ | controlled | null/tiny | — | NULL |
| Blitz rate (defense) | FTN | controlled/team | null | sacks | NULL |
| Play-caller / HC change, first-year HC | schedules | controlled / Elo residual | null (R10-12, R11-04) | — | NULL |
| Coach vs coach H2H, coach vs former team | schedules | Elo residual | −0.21 (regresses); +0.67 [−2.7,+4.1] (R10-11/13) | winners | NULL |
| Team RZ play-calling (inside-10 pass rate, RZ trips/TDs) | pbp | TD WF logit | part of the full TD model's gain (12/12 seasons) (R11-TD04) | anytime TD, first TD | REAL (display) |
| Situational: letdown, lookahead, rematch, division | schedules | Elo residual | all null (R9-09, R10-15..17) | winners | NULL |

## Level 3: units
| Factor | Data | Test | Effect | Metrics | Status |
|---|---|---|---|---|---|
| Pass rush × pass protection (sack/QB-hit rates, log5) | pbp | WF team | corr .056→.207 (R7-35) | team sacks | REAL, failed KEEP (R8-04/05) |
| OL core missing | snaps | team OLS | +3.1% sacks/SD (R11-05) | team sacks | REAL small |
| Pressure allowed / opponent pressure | participation 2018–25 | team OLS | +6.6% / +3.3% sacks per SD | team sacks | REAL (2026 data stale) |
| OL continuity (games together) | snaps | team/controlled | −2.8% sacks; rush null | sacks | tiny |
| Run defense (opp ypc allowed; weak D top-20%) | pbp | controlled | rush +4.5%/SD; weak D RB rush +12.3% (R10-28) | rush, rush+rec | IN (opponent D) |
| Defense vs position (WR1/TE/RB) | pbp | controlled | rec yds +3.3% | rec yds | REAL tiny |
| CB shadow on WR1 | needs player-level coverage | — | — | — | UNTESTABLE (no free data) |
| TE vs LB/S coverage | same | dvp TE proxy | null | — | NULL / partly untestable |
| Opponent TD allowed by position (RZ D) | pbp | TD WF | part of the full TD model | anytime TD | REAL (display) |

## Level 4: players
| Factor | Data | Test | Effect | Metrics | Status |
|---|---|---|---|---|---|
| Usage (targets/carries expectation, target share) | pbp | — | base | all | IN |
| Snap share level | snaps | controlled | +14–17%/SD (R11-07) | rec, rec yds, rush, rr | REAL (tier feature) |
| Snap trend | snaps | controlled | +8–12% | same | REAL |
| RZ / GL / inside-5 share | pbp | controlled + TD WF | rush +9.1%, rec yds +6.4%; TD ll gain 8/12 | rush, rec, TD | REAL |
| Top-target teammate out | snaps/pbp | controlled | targets +12.7%, rec +10.7% (R10-25) | rec, rec yds | REAL, failed KEEP as multiplier (R10-31) |
| Returning from missed games | injuries | controlled + 2026 lines | −16% to −43% history; 2026 lines already discount (R11-14/15) | all | REAL; multiplier REJECT |
| Questionable status | injuries | controlled + 2026 lines | −8% to −13%; lines hit .724 vs .818 | all | REAL → ▽ candidate |
| Play style (aDOT, power/space back, end-zone WR, slot, seam TE) | pbp | TD WF, floor tiers | no lift beyond usage (R11-TD03, TD12) | TD, floors | NULL beyond usage (tags for display) |
| vs former team (revenge, first meeting) | rosters | controlled | targets +10.8%, rec +8.4%, rec yds +6.2%; RB +4.1% (R10-19/20) | rec, rush | REAL, failed KEEP |
| Played under opposing HC | rosters | controlled | rec +3.1% | rec | REAL tiny |
| QB vs former team (e.g. Winston vs TB) | rosters | controlled | −1.3% [−3.3,+0.7] | pass yds | NULL |
| Kicker vs former team | pbp | FG% over expected | +0.97% ± 2.7% | — | NULL |
| Player-vs-opponent career split | pbp | controlled | reverts (R10-24) | — | NULL |
| Contract year | contracts | controlled | −4 to −11% (age/role confound) | — | REJECT |
| Same-QB continuity | pbp | controlled | null | — | NULL |
| Personality / "plays up vs teams" | — | captured by revenge/former-team tests | — | — | partly tested |

## Level 5: market and context
| Factor | Data | Test | Effect | Metrics | Status |
|---|---|---|---|---|---|
| Injury news timing / final inactives | nflverse injury report (Wed–Fri) | Out/Doubtful value (R9-22) | MAE-only gain | winners | REAL tiny |
| Lineup status at kickoff | not reliably archived | — | — | — | UNTESTABLE historically (use live) |
| Betting lines / implied totals | not in local data | — | — | — | UNTESTABLE here (would be the biggest single TD/total input) |

## Per-metric status and priority (expected lift)
| Metric | Current | Best tested mechanism | Status / next |
|---|---|---|---|
| Anytime TD | 48% W6–7 published | Calibrated full logit (usage + RZ + opponent position D + implied pts): tier p≥.5 53% hist / 63% 2026 | **1. Highest lift: replace overstated % with calibrated p (display ▽).** 90% is impossible for TDs |
| First TD scorer | — | TD model share: top pick 14% | display at 10–15% |
| First TD team | — | Elo + team RZ rate | testable, not built (low expected lift, ~coin flip +5) |
| Receptions | ~.85 | snap share / stable-role tier .931 (fails W7 7/8) | 2. Nearest to 90% tier; re-test after W8 |
| Rec yds | ~.81 | tier .94 at 28% coverage (fails PNO 2/3) | 3. same |
| Rush yds | ~.77 | snap share, RZ carries, game script (+8.8% fav ≥7) | below 90 at ≥30% coverage |
| Rush+rec | ~.74 | same | below |
| Team sacks | ~.79 | pressure log5 + OL missing; NB P≥.90 tier .947 at 10.6% coverage (R10-36) | low coverage |
| Winners | .674 (pick-only Elo .15) | Elo p≥.75 label .769 | display label ready |
| Margin / total | — | Elo total for scenarios (R8-01); refs/crowd/altitude null | no new lift |
| Quarter / half leaders | — | Elo + pace; not built | testable (pbp scores by quarter), low priority |
| Penalties (not published) | — | crew rate real (+0.8/g/SD) | only if a penalty market is added |

## Data gaps that would add the most
1. Betting lines / implied team totals: the strongest TD and total input.
2. Player-level coverage / CB matchup charting (PFF-type).
3. Pressure data for 2026 (participation ends 2025).
4. PFR yards after contact (download failed).
5. Attendance / crowd metrics.
