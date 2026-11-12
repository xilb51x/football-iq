# Edge catalog (R10, 2026-10-26)
All features are pre-game only (nflverse 2005–2026 REG). Effects are controlled estimates: the player's within-team rolling-8 expectation, adjusted for player trend, log-expectation and experience, with player-clustered 95% CIs. Familiarity edges are compared among team-changers only.
Team edges are measured as Elo-residual margin points with season-clustered CIs, plus walk-forward pick lift over 2015–25.
Source files: edges_player_controlled.csv, edges_team.csv, edges.py (scan), edge_scan_wk8.md.

## REAL (CI excludes 0, same sign in 2005–14 and 2015–26, |effect| ≥3%)
| Edge | Stat | Effect [95% CI] | n flagged |
|---|---|---|---|
| Returning after ≥2 missed team games | rec yds / rush yds / pass yds / targets | −25% [−29,−22] / −21% [−28,−14] / −34% [−40,−28] / −23% | 2,558 / 746 / 316 / 1,985 |
| Top target-share teammate (≥20%) absent | targets / receptions / rec yds | +12.7% / +10.7% / +11.4% | 2,765 / 3,403 / 3,130 |
| Same, effect on the QB | pass yds | −9.7% [−12.6,−6.8] | 512 |
| Revenge: first meeting vs former team, left ≤430 days | targets / receptions / rec yds | +10.8% [+8.4,+13.2] / +8.4% [+5.7,+11.1] / +6.2% [+3.2,+9.3] | 2,904 / 3,256 / 3,084 |
| RB vs former team | rush yds | +4.1% [+0.7,+7.4]; left ≤430 days +5.7% [+1.5,+10.0] | 2,952 / 1,480 |
| Played under the opposing HC | receptions / targets | +3.1% / +4.1% | 9,448 / 8,589 |
| Weak opponent run D (top 20% allowed) | RB rush yds | +12.3% [+9.2,+15.3] | 4,314 |
| RB on a team favored by ≥7 (Elo) | rush yds | +8.8% [+5.2,+12.5] | 2,857 |
| Cold ≤32F | rec / rec yds / pass yds / RB rush | −7.4% / −6.0% / −7.4% / +9.3% | 3,181 / 2,961 / 440 / 953 |
| Wind ≥15 mph | rec / rec yds / pass yds / RB rush | −5.9% / −8.0% / −9.0% / +5.1% | 5,899 / 5,466 / 858 / 1,807 |
| Dome | rec / rec yds | +3.1% / +3.6% | 18,900 / 17,521 |
| Long rest (≥10 days) | receptions | −4.8% | 8,547 |
| Home | rush yds / rec yds | +4.6% / +3.2% | 10,712 / 32,892 |
| QB on a ≥7-pt Elo dog | pass yds | −5.2% | 1,161 |
| Prime time | RB rush yds | −4.1% | 4,340 |

## NOT SUPPORTED (null, or failed controls)
- **QB vs former team:** pass yds −1.3% [−3.3,+0.7]. QB revenge game: +3.9% [−0.5,+8.3]. QB vs former coach: null.
- **Defenders vs former team/coach (sacks):** n 79–299, every CI spans 0.
- **Player-vs-opponent career splits:** looked like −50% before controls, which was an artifact. After controls they are null or mean-reverting.
- **Team/coach level (winners):** none of these give pick lift (edges_team.csv):
  - travel distance, altitude (DEN +1.2 pts [−1.0,+3.4]), prime time, cold-vs-warm visitor, wind
  - coach H2H (−0.21, regresses), first-year HC, coach vs former team, QB vs former team
  - lookahead (the −3.7 pts in the first version was a leak; leak-free it is +0.2 [−0.3,+0.8])
  - letdown, rematch revenge, referee crew bias (−0.26 [−0.57,+0.05])
- **Weak D for receivers:** receptions +3.2% (REAL but small); rec yds not significant.

## Lift in the 2026 harness (KEEP)
- Applying the REAL player edges as multipliers to the 2026 graded lines **fails KEEP**:
  - receptions MAE W6 +1.7%
  - rush yds TUNE +2.7%, W6 +4.8%
  - floor hit unchanged
- The current model already absorbs most of these effects (usage, matchup and weather inputs are in gen.py).
- Edges stay display-only (the edge scan), except "returning", which is a lower-probability (▽) candidate. It is not yet testable on 2026 because only 3 graded lines are flagged.

## Not tested (data or time)
- coach PROE / 4th-down / play-action / blitz tendencies (pbp 2021+ only; queued)
- OL/DL continuity
- CB1 vs WR1, TE vs LB/S matchups (no coverage data)
- crowd noise (false starts)
- contract year
- red-zone/goal-line share (pbp 2021+)
- kickers vs former team
