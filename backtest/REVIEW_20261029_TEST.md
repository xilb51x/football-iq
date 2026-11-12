# Football IQ prediction review - season 2026

Generated 2026-10-29 09:35 ET by review.py (read-only). TEST rows only (is_test=true; NOT live results). Football metrics only.

## Season to date

Games graded: 14 (weeks 7); winner right 9/14 (64.3%); margin MAE 11.71 vs 10.62 baseline (+1.09); total MAE 12.57 vs 10.82 baseline (+1.75). Lines graded: 714; floor hit 81.4% (n=490); prediction hit 61.8% (n=691); within floor-ceiling 68.3% (n=41); above ceiling 9.8% (n=41); anytime TD hit 43.5% (n=23).

## Trend by week (baselines: margin 10.62, total 10.82)

| week | games | winner right | margin MAE | vs 10.62 | cum. margin MAE | total MAE | vs 10.82 | cum. total MAE | floor hit | pred hit |
|---|---|---|---|---|---|---|---|---|---|---|
| 7 | 14 | 9/14 | 11.71 | +1.09 | 11.71 | 12.57 | +1.75 | 12.57 | 81.4% (n=490) | 61.8% (n=691) |

## By model_version

| model_version | games | margin MAE | total MAE | floor hit | pred hit |
|---|---|---|---|---|---|
| retro-w7-test | 14 | 11.71 | 12.57 | 81.4% (n=490) | 61.8% (n=691) |

## By stat

| stat | lines | floor hit | pred hit | within range |
|---|---|---|---|---|
| INT | 25 | 84.0% (n=25) | 60.0% (n=25) | 100.0% (n=1) |
| anytime TD | 23 | - | - | - |
| completions | 25 | 76.5% (n=17) | 64.0% (n=25) | 0.0% (n=1) |
| pass TD | 25 | 96.0% (n=25) | 76.0% (n=25) | 0.0% (n=1) |
| pass att | 25 | 88.2% (n=17) | 60.0% (n=25) | 100.0% (n=1) |
| pass yds | 25 | 76.5% (n=17) | 72.0% (n=25) | 100.0% (n=1) |
| rec yds | 134 | 75.0% (n=96) | 54.5% (n=132) | 77.8% (n=9) |
| receptions | 158 | 81.2% (n=112) | 66.0% (n=156) | 70.0% (n=10) |
| rush att | 38 | 90.0% (n=20) | 52.6% (n=38) | 100.0% (n=1) |
| rush yds | 37 | 70.4% (n=27) | 51.4% (n=37) | 0.0% (n=1) |
| rush+rec yds | 91 | 81.8% (n=22) | 57.1% (n=91) | 71.4% (n=7) |
| team FGs | 28 | 85.7% (n=28) | 64.3% (n=28) | 100.0% (n=2) |
| team points | 28 | 85.7% (n=28) | 71.4% (n=28) | 50.0% (n=2) |
| team sacks | 28 | 78.6% (n=28) | 64.3% (n=28) | 0.0% (n=2) |
| team total yards | 28 | 89.3% (n=28) | 78.6% (n=28) | 100.0% (n=2) |

## Worst game misses (top 15 by margin error)

| week | game | pred | actual | margin err | total err | cause | game script |
|---|---|---|---|---|---|---|---|
| 7 | 2026_07_TB_CAR | CAR by 8.4, total 53 | TB (-30 home), 56 | 38.4 | 3.0 | turnovers: CAR gave it away 3x; script: margin off by 38.4 | CAR: TO 3, press 16%, PROE +0.1%, expl 4; TB: TO 1, press 18%, PROE -28.4%, expl 8 |
| 7 | 2026_07_LA_LV | LV by 6.3, total 47 | LA (-14 home), 56 | 20.3 | 9.0 | script: margin off by 20.3 | LA: TO 2, press 17%, PROE -3.6%, expl 4; LV: TO 0, press 20%, PROE -1.0%, expl 4 |
| 7 | 2026_07_NYG_HOU | HOU by 11.6, total 48 | NYG (-6 home), 48 | 17.6 | 0.0 | script: margin off by 17.6 | HOU: TO 0, press 20%, PROE -11.4%, expl 4; NYG: TO 0, press 20%, PROE -11.1%, expl 10 |
| 7 | 2026_07_KC_SEA | SEA by 0.8, total 47 | SEA (+17 home), 23 | 16.2 | 24.0 | script: margin off by 16.2 | KC: TO 1, press 25%, PROE +3.5%, expl 0; SEA: TO 1, press 7%, PROE -12.1%, expl 7 |
| 7 | 2026_07_CIN_BAL | CIN by 8.5, total 46 | CIN (-22 home), 48 | 13.5 | 2.0 |  | BAL: TO 1, press 15%, PROE +1.7%, expl 2; CIN: TO 0, press 19%, PROE +11.5%, expl 4 |
| 7 | 2026_07_DEN_ARI | DEN by 2.0, total 39 | DEN (-14 home), 46 | 12.0 | 7.0 |  | ARI: TO 0, press 30%, PROE -2.6%, expl 6; DEN: TO 0, press 22%, PROE +7.2%, expl 8 |
| 7 | 2026_07_DAL_PHI | DAL by 5.3, total 38 | DAL (-17 home), 59 | 11.7 | 21.0 |  | DAL: TO 0, press 7%, PROE -12.6%, expl 9; PHI: TO 1, press 18%, PROE -5.8%, expl 4 |
| 7 | 2026_07_SF_ATL | ATL by 0.8, total 42 | ATL (+9 home), 49 | 8.2 | 7.0 |  | ATL: TO 0, press 6%, PROE -1.2%, expl 2; SF: TO 4, press 20%, PROE -4.2%, expl 8 |
| 7 | 2026_07_GB_DET | DET by 9.7, total 55 | DET (+3 home), 37 | 6.7 | 18.0 |  | DET: TO 2, press 9%, PROE -7.2%, expl 7; GB: TO 1, press 26%, PROE +5.1%, expl 7 |
| 7 | 2026_07_PIT_NO | PIT by 0.2, total 46 | PIT (-6 home), 26 | 5.8 | 20.0 |  | NO: TO 1, press 15%, PROE +9.3%, expl 2; PIT: TO 0, press 18%, PROE -5.5%, expl 7 |
| 7 | 2026_07_NE_CHI | CHI by 0.7, total 42 | CHI (+6 home), 54 | 5.3 | 12.0 |  | CHI: TO 0, press 15%, PROE +3.7%, expl 10; NE: TO 1, press 17%, PROE +3.4%, expl 4 |
| 7 | 2026_07_CLE_TEN | TEN by 0.5, total 37 | CLE (-3 home), 51 | 3.5 | 14.0 | winner wrong in a close projected game | CLE: TO 2, press 24%, PROE -5.0%, expl 11; TEN: TO 2, press 24%, PROE -9.3%, expl 5 |
| 7 | 2026_07_MIA_NYJ | NYJ by 0.5, total 36 | MIA (-3 home), 53 | 3.5 | 17.0 | winner wrong in a close projected game | MIA: TO 0, press 18%, PROE -9.7%, expl 6; NYJ: TO 1, press 30%, PROE -0.2%, expl 8 |
| 7 | 2026_07_IND_MIN | MIN by 7.3, total 48 | MIN (+6 home), 26 | 1.3 | 22.0 |  | IND: TO 1, press 30%, PROE -18.1%, expl 3; MIN: TO 0, press 24%, PROE -2.5%, expl 8 |

## Worst line misses (top 15 by shortfall below floor)

| week | game | team | player | stat | floor / pred / ceiling | actual | cause |
|---|---|---|---|---|---|---|---|
| 7 | 2026_07_SF_ATL | SF | Kaelon Black | rec yds | 0 / 0 / - | -4 | turnovers: team gave it away 4x |
| 7 | 2026_07_NYG_HOU | HOU | Jaylin Noel | rec yds | 15 / 35 / - | -3 | script: blowout (-6 vs +11.6 projected) |
| 7 | 2026_07_TB_CAR | TB | Cade Otton | rec yds | 15 / 50 / - | 0 | script: led (+30 vs -8.4 projected), clock-killing |
| 7 | 2026_07_DAL_PHI | DAL | Jake Ferguson | rush+rec yds | 15 / 20 / 60 | 0 | no football cause flagged (variance / projection level) |
| 7 | 2026_07_NE_CHI | CHI | Kalif Raymond | rec yds | 10 / 20 / - | 0 | no football cause flagged (variance / projection level) |
| 7 | 2026_07_TB_CAR | TB | Ted Hurst III | rec yds | 10 / 35 / - | 0 | script: led (+30 vs -8.4 projected), clock-killing |
| 7 | 2026_07_DAL_PHI | DAL | Jake Ferguson | rec yds | 10 / 20 / 60 | 0 | script: led (+17 vs +5.3 projected), clock-killing |
| 7 | 2026_07_NE_CHI | CHI | Roschon Johnson | rec yds | 5 / 10 / - | 0 | no football cause flagged (variance / projection level) |
| 7 | 2026_07_CLE_TEN | CLE | Jaleel McLaughlin | rec yds | 5 / 10 / - | 0 | role: snaps 0% vs 23% prior avg |
| 7 | 2026_07_IND_MIN | MIN | Myles Price | rec yds | 5 / 10 / - | 0 | role: snaps 3% vs 22% prior avg |
| 7 | 2026_07_IND_MIN | MIN | Tai Felton | rec yds | 5 / 10 / - | 0 | role: snaps 7% vs 45% prior avg; injury: left early / limited snaps |
| 7 | 2026_07_MIA_NYJ | NYJ | Isaiah Williams | rec yds | 5 / 15 / - | 0 | role: snaps 22% vs 65% prior avg; injury: left early / limited snaps |
| 7 | 2026_07_TB_CAR | TB | Kenny Gainwell | rec yds | 5 / 20 / - | 0 | script: led (+30 vs -8.4 projected), clock-killing |
| 7 | 2026_07_DAL_PHI | DAL | Javonte Williams | rec yds | 5 / 15 / 50 | 0 | script: led (+17 vs +5.3 projected), clock-killing |
| 7 | 2026_07_TB_CAR | CAR | (team) | team sacks | 4 / 4 / - | 0 | script: blowout (-30 vs +8.4 projected); turnovers: team gave it away 3x |

Floor-miss causes (a miss can have several): role 14, injury 12, script 44, weather 0, turnovers 16; no cause flagged 34 of 91.
