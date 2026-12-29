# Late-season factors and playoff stakes (v1.0, Dec 28 2026, Claude)

James (Dec 28 2026): clinched teams rest starters, wild-card teams are hungry, eliminated teams slip or try new players.
Then: "Do due dolligence on this though stop just taking my word for things and build off my ideas think holistically".

Football data only: nflverse schedule scores, weekly player stats, PFR snap counts, R23 walk-forward predictions
(football-metrics `r23_history.json`, 2022-2026), 2026 week 16 published lines (football-results). No prices, no lines,
so no P&L and no check of whether Kalshi prices already account for this (football-only rule, Dec 26 2026).

Code: `football/playoff_stakes.py` 1.0 (team tags), `backtest/late_season_factors.py` 1.0 (this report),
numbers: `backtest/late_season_factors_20261228.json`, Week 17 tags: `backtest/playoff_stakes_2026_wk17.json`.

## Verdict

| James's idea | Holds? | What the data says |
|---|---|---|
| Clinched teams rest starters | **Only when nothing is left to play for** | Seed settled ("locked"): 9 of 10 such teams sat most starters in week 18 (2022-2025); starters played 21% of their usual snaps. Clinched with the seed still moving: week 18 72% of usual snaps (27% of starters under half); **before week 18: 95%, no rest at all.** |
| Wild-card teams are hungry | **Yes** | Must-win teams' Medium unders hit 2-5 points under the model's chance in every season 2023-2026, High unders 0-4 under; their overs hit 1-3 over. Their starters beat the model center by 3.5% (2022-2025, t 2.3). |
| Eliminated teams slip / try new players | **Mostly no** | Starters played 87% of usual snaps vs 92% for other teams (14% vs 9% under half), so a few more new players. But their players' output beat the model (+3% 2022-2025, +6% 2026); it did not slip. What shows is more swing: their High legs ran 0-2 points under the model on both sides. |

## How teams are tagged (`football/playoff_stakes.py` 1.0)
Entering each week, the rest of the regular season is simulated 4,000 times with every game a coin flip, seeds drawn with
the NFL's first tiebreakers (simplified). Labels: **locked** (in every path, same seed 99%+), **clinched** (in every path,
seed moving), **must_win** (a win moves its playoff chance 30+ points), **alive**, **out** (in under 1% of paths).
Check: entering 2026 week 16 it had 13 of the 14 teams the press listed as eliminated (TB was at 0.9%, now "out" under
the 1% rule); every 2022-2024 locked team matches the teams that rested in week 18.

## A. Starters' snaps (2021-2026, QB/RB/WR/TE with 70%+ of snaps over their last 4 games)

| Team's stakes | Starter games | Snap share vs usual | Under half usual |
|---|---|---|---|
| alive | 5,586 | 91.5% | 8.8% |
| must_win | 530 | 90.9% | 9.6% |
| clinched, weeks 4-17 | 255 | 95.4% | 5.1% |
| clinched, week 18 | 133 | 71.8% | 27.1% |
| locked (all week 18) | 35 | 21.4% | 82.9% |
| out | 971 | 86.6% | 14.0% |

Locked teams, week 18: NYG 2022 (6 of 6 starters sat), TB 2022 (2 of 4), BAL 2023 (3/3), CLE 2023 (3/4), SF 2023 (5/5),
BUF 2024 (1/1), HOU 2024 (2/3), KC 2024 (3/3), PHI 2024 (4/4), LA 2025 (0/2, played its starters).

## B. What the model already misses (players who played; actual vs the chance model's center)
R23 rows only exist for players who played, so a starter who sat does not show here; part A covers those.

| Factor (2022-2025) | Rows | Actual / center | Mean z | t |
|---|---|---|---|---|
| Locked team, high-usage players | 59 | 0.59 | -2.20 | -5.9 |
| Locked team, low-usage players (backups) | 56 | 1.78 | +2.53 | +2.7 |
| Backup QB starting: his passing stats | 255 | 0.88 | -0.86 | -4.0 |
| Wind 15+ mph outdoors: passing | 294 | 0.91 | -0.70 | -3.6 |
| Wind 15+ mph outdoors: rushing | 537 | 1.06 | +0.48 | +2.7 |
| Interim coach: rushing | 168 | 1.20 | +1.15 | +3.2 |
| Week 18, clinched (seed moving) | 521 | 0.87 | -0.41 | -2.2 |
| Must-win team, high-usage players | 1,438 | 1.04 | +0.21 | +2.3 (alive: 1.02) |
| Out team, high-usage players | 2,151 | 1.03 | +0.20 | +2.6 (alive: 1.02) |
| Cold, 25F or under | 757 | 0.99 | +0.05 | +0.4 |
| Every row (baseline) | 29,924 | 1.03 | +0.20 | |

Ranked by how much they move results: locked teams (by far), then backup QB, wind, interim coach, week-18 clinched,
must-win. Opponent's stakes showed no steady effect. In 2026 the backup-QB effect did not repeat (30 rows, 0.99),
nflverse has wind for only 45 of 239 games, and no team changed coach, so those three can't be tested on this season yet.

## C. A stakes factor on the projections, 2026 weeks 5-16 walk-forward (not shipped)
Center x multiplier per (stakes, stat family), fit only on rows before each test week, shrunk with 300 rows. Scored on
both sides of every strike on the grid (80,655 strike-sides; 12,918 on stakes teams).

| Variant | Brier all | Brier stakes teams | High hit / model (stakes teams) | Medium | Low |
|---|---|---|---|---|---|
| No factor | 0.1272 | 0.1380 | 90.2% / 91.1% | 66.6% / 67.0% | 42.3% / 42.3% |
| Fit on 2026 only | 0.1272 | 0.1379 | 90.2% / 91.1% | 66.4% / 66.9% | 42.6% / 42.2% |
| Fit on 2022-2026 | 0.1272 | 0.1376 | 90.3% / 91.1% | 66.2% / 66.9% | 42.7% / 42.2% |
| By usage level, 2022-2026 | 0.1272 | 0.1376 | 90.4% / 91.1% | 66.2% / 66.9% | 42.7% / 42.2% |

Gain of 0.0004 on stakes teams and none overall, so it fails the keep rule. The misses are about which side of the line
(must-win unders) and about players who don't play (locked teams), not about the center.

## D. What shipped: Quick slip stakes rules (`dashboard/web/autoslip.js` 2.2)
1. Locked team: no legs. 2. Clinched team in week 18: no Yes (over) legs. 3. Must-win team: no No (under) legs at 55%+.
4. Out team: no rule. Teams without a tag (older slates) keep every leg.

Every Quick slip tier, weeks 13+, hit minus model chance, every leg vs the legs the rules keep (rules fixed, no fitting):

| Season | High all | High kept | Medium all | Medium kept | Low all | Low kept |
|---|---|---|---|---|---|---|
| 2023 | -0.4 | -0.1 | -0.2 | +0.1 | +0.2 | +0.2 |
| 2024 | -0.4 | -0.2 | -0.4 | 0.0 | +0.2 | +0.2 |
| 2025 | +0.6 | +0.8 | +0.7 | +1.1 | -0.3 | +0.1 |
| 2026 (weeks 13-16) | 0.0 | +0.1 | +0.2 | +0.5 | -0.3 | -0.3 |

Better in every season for High and Medium (2026: Medium 67.2% -> 67.5% hit at 67.0% said). Small per leg, because
stakes teams are a slice of the slate; it adds up on 5-leg slips in weeks 17-18, when most teams carry a tag. Week 18
locked teams are not in the 2026 numbers yet (no team is locked before week 18).

The tiers behind rule 3, must-win teams by season (hit minus model):

| Season | High under | Medium under | High over | Medium over |
|---|---|---|---|---|
| 2023 | -1.0 | -1.9 | +2.4 | +1.8 |
| 2024 | 0.0 | -4.9 | +0.8 | +1.9 |
| 2025 | -1.3 | -2.7 | +2.8 | +1.0 |
| 2026 | -4.1 | -5.5 | +3.0 | +1.2 |

## Why the model missed on stakes teams in 2026
The biggest 2026 misses on tagged teams were young or depth players on eliminated teams getting a bigger role:
Reggie Virgil (ARI wk13, 114 rec yds vs 16 centered, backup QB), Caleb Douglas (MIA wk16, 180 vs 46), Quentin Johnston
(LAC wk14, 136 vs 28), Brevyn Spann-Ford (DAL wk16, 93 vs 15), Zachariah Branch (ATL wk15, 81 vs 14), Carnell Tate (TEN
wk13, 187 vs 66). In 2026, low-usage players on eliminated teams beat their center by 11% in weeks 13+ (t 2.7), but in
2022-2025 they did not beat other teams' low-usage players (1.04 vs 1.07), so no rule yet. Must-win LA (Blake Corum, wk12,
184 rush yds vs 53) and CAR (Jalen Coker, wk12, 162 rec yds vs 42) are the under legs rule 3 now leaves out.

## 2026 week 17 tags (before MNF NYG@DET is final)
- Clinched: BUF, CAR, CHI, DEN, DET, JAX, SF (no change for week 17: they play their starters).
- Must-win (no 55%+ unders): PIT, NE, CLE.
- Out: ARI, ATL, BAL, DAL, HOU, IND, LAC, LV, MIA, NO, NYJ, PHI, TB, TEN.
- Locked: none yet. Week 18 is where rule 1 and rule 2 will matter.

## Next candidates (not shipped, each needs its own walk-forward test)
Backup QB passing (0.88x, t -4.0 in 2022-2025), wind 15+ passing (0.91x) now that the center blends half the player's
recent games (which know nothing of wind), and interim-coach rushing (1.20x).
