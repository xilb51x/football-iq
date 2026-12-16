# R23 results (Actions run 49705926508, Dec 16 2026)
A model that learns combinations of football inputs (HistGradientBoosting, absolute error, about 90 pre-game features, refit every 4 weeks on earlier games only) against plain averages. nflverse 2019-2026 REG, scored 2022-2026. Prediction error only; floors/ceilings are not the benchmark.
Keep rule: the model's MAE beats both averages on every season.

| stat | rows | MAE model | season avg | last-8 avg | gain vs best avg | over-share model / season avg (ideal 50%) | keep |
|---|---|---|---|---|---|---|---|
| pass att | 1832 | 6.876 | 7.181 | 7.076 | 2.8% | 47.4% / 47.8% | no (not every season) |
| completions | 1832 | 4.865 | 5.047 | 4.944 | 1.6% | 50.2% / 48.4% | no (not every season) |
| pass yds | 1832 | 59.935 | 62.415 | 61.641 | 2.8% | 50.3% / 49.9% | no (not every season) |
| rush att | 3195 | 4.143 | 4.301 | 4.349 | 3.7% | 49.5% / 46.2% | yes |
| rush yds | 3195 | 25.254 | 25.809 | 26.197 | 2.2% | 48.6% / 44.3% | yes |
| receptions | 10010 | 1.623 | 1.689 | 1.681 | 3.4% | 49.5% / 42.7% | yes |
| rec yds | 10010 | 22.065 | 23.140 | 23.167 | 4.6% | 49.1% / 42.1% | yes |
| rush+rec yds | 3195 | 28.983 | 29.820 | 30.250 | 2.8% | 48.7% / 45.1% | yes |

For comparison, the live metric layer (R21) beat the last-8 average by about 0.2% on rec yds (23.28 -> 23.23). The learned model also fixes the "set too high" problem: plain averages put players over the line only 42-45% of the time on yardage, and the model is at 49%.
Not yet live: step 2 wires it into the publish pipeline (weekly refit + upcoming-week features) behind a flag, then a shadow week vs the live numbers.
