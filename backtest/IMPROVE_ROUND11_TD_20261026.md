# Round 11 TD series: anytime-TD probability model (Oct 26, 2026, ET)

Code and outputs: `improve_round11_20261026/` (td11.py → TDU.pkl, tdmodel11.py, tags11.py, env11.py). Nothing went live. `week7/`, `run.sh` and `apply_after_mnf.sh` were not touched.

## Bottom line
- **TDs are not random, but they are low-probability events.** A calibrated walk-forward model ranks them (AUC .65). Its reliability is very good: in every decile, predicted ≈ actual within 2 points.
- **The 48% (W6–W7) did not come from bad player picks. It came from overstated probabilities.**
  - We published a mean of **62%** on our 32 matched picks. They hit **50%** (16/32).
  - The calibrated model gave the same players a mean of **45%** (logit) / **43%** (GBM).
  - In history, a player the model rates at 60% scores about 61% of the time. So no published anytime-TD pick should have carried 70–85%.
- **No tier reaches anything close to 90%.** The best usable tier is model p ≥ .50:
  - history 2015–25: 52.9% (n = 1,011)
  - 2026 OOT: 63% (n = 49)
  - p ≥ .60: 61% history (n = 238); 2026 67% (n = 21, roughly 3 per week)
- **KEEP check (published W6 / W7 picks, Brier):**
  - published: .2485 / .3186
  - logit: .276 / .268
  - GBM: .269 / .2375
  - The model is better on W7 and worse on W6, so it **fails KEEP** and stays display-only with ▽.

## Walk-forward results (train seasons < yr, test yr, 2015–2026, ~3.4k player-games/season, base rate ~.22)
| Feature set | log-loss | Brier | AUC | beats base (seasons) | 2026 log-loss |
|---|---|---|---|---|---|
| base (L_td, expected carries/targets, Elo team margin) | .5430 | .1804 | .646 | — | .5469 |
| + RZ/GL/inside-5 usage (l4/l8 counts and team shares: c20/c10/c5, t20/t10, end-zone targets) | .5422 | .1801 | .648 | 8/12 | .5447 |
| + play style (aDOT, ypc, outside-run rate, middle/deep rate, end-zone target rate, GL fraction, YAC/rec, TD history) | .5423 | .1802 | .648 | 7/12 | .5445 |
| **full logit** (+ team RZ trips/TDs, inside-10 pass rate, points for; opponent RZ trips/TDs allowed; opponent TD allowed by position, shrunk; implied points; dvp; home) | **.5404** | **.1794** | **.652** | **12/12** | **.5430** |
| full GBM | .5423 | .1800 | .649 | 10/12 | .5449 |

What adds signal: usage inside the 10 and inside the 5, plus team/opponent RZ environment (implied points, opponent TDs allowed to the position). The style features add almost nothing beyond usage. Usage already captures style: a power back gets the inside-5 carries.

## Reliability by decile (full logit, OOT 2015–2026, n≈4,006 each)
| decile | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| mean p | .125 | .156 | .177 | .196 | .216 | .239 | .266 | .301 | .349 | .464 |
| hit | .124 | .147 | .172 | .195 | .214 | .253 | .285 | .324 | .362 | .473 |

## Confidence tiers (anytime TD; publish only above a cut)
| cut | OOT 2015–26 n | hit | mean p | 2026 n | 2026 hit |
|---|---|---|---|---|---|
| p ≥ .30 | 10,036 | .402 | .387 | 344 | .422 |
| p ≥ .40 | 3,374 | .478 | .478 | 139 | .504 |
| **p ≥ .50** | 1,011 | **.529** | .565 | 49 | **.633** |
| p ≥ .60 | 238 | .609 | .647 | 21 | .667 |
| p ≥ .65 | 90 | .556 | .684 | 8 | .750 |

2026 by week, logit p ≥ .50:

| Week | Hits / picks |
|---|---|
| W1 | 4/6 |
| W2 | 5/6 |
| W3 | 5/6 |
| W4 | 5/8 |
| W5 | 5/8 |
| W6 | 4/8 |
| W7 | 3/7 |

GBM p ≥ .50: W6 4/11, W7 2/6. W6–W7 were cold weeks for every method, so expect ~50–60% over a season.

## Published-pick audit (W6 FINAL_REVIEW, week7/THRESHOLDS.md read-only, W7 reviews)
- 33 picks, 32 matched; hit .500.
- Mean published p .621 vs model .449.
- Biggest overstatements:

  | Player | Week | Published | Model | Result |
  |---|---|---|---|---|
  | Walker | W6 | 85% | 59% | hit |
  | Gibbs | W7 | 84% | 77% (GBM 53%) | miss |
  | Bijan | W6 | 75% | 54% | miss |
  | Irving | W6 | 73% | 40% | miss |
  | Swift | W6 | 72% | 38% | hit |
  | Braelon Allen | W6 | 57% | 20% | miss |
  | Woody Marks | W6 | 61% | 25% | miss |

- Filtering the published picks to model p ≥ .50 keeps 10, and they hit .50. That small sample does not separate the methods.
- Full table: `improve_round11_20261026/td_published_check.csv`.

## Recommendation (display-only, not live)
1. Show anytime TD with the **calibrated model probability**, not the hand-stated %.
2. List picks only at p ≥ .50 and mark them ▽ with the measured rate. Suggested text: "▽ anytime TD tier p≥50%: hit 53% in 2015–25 (n 1,011), 63% in 2026 (n 49)."
3. Never show anytime TD above ~70%. The historical max tier (p ≥ .65) hit 56–75%.
4. **First TD scorer:** the model's top player in each game scores first 14.3% of the time (2026: 15.2%, n 105), matching his mean share of .14. Display at roughly 10–15% only.
5. Applying this needs approval plus a refit of model_flags.json `lower_probability` (add an `anytime_td` entry). KEEP was not met, so I have not done it.

## Per-player style tags (2026 players with ≥4 touches/game, last 17 games through W7; full list in `td_style_tags_2026.csv`, 223 players)
Counts: GL/power back 38, RZ/end-zone target 46, deep/vertical 22, YAC/space 15, receiving back 12, QB sneak/GL runner 11, between-20s back with GL-vulture risk 9, space/outside back 2, no strong style 95.

Top of the latest-week model p:

| Player | Model p | Tags |
|---|---|---|
| Gibbs | .77 | GL/power + receiving back |
| Henry | .61 | GL/power; 87% of team inside-5 carries |
| McCaffrey | .56 | GL + receiving |
| Kyren Williams | .55 | GL + receiving |
| Walker | .54 | GL |
| J. Taylor | .53 | GL; 82% of inside-5 carries |
| Cook | .52 | volume |
| Davante Adams | .50 | RZ/end-zone + deep; 26 end-zone targets |
| Bijan | .50 | GL + receiving |
| Javonte Williams | .47 | 87% of inside-5 carries |
| St. Brown | .46 | RZ target; 36% of team RZ targets |
| Bucky Irving | .38 | between-20s back; only 16% of inside-5 carries → GL-vulture risk |
| Jeremiyah Love | .36 | between-20s back; 17% of inside-5 carries |

## Matchup interactions (style × defensive weakness)
- Covered by the GBM (all features available to trees) and by the per-position opponent TD-allowed rates in the logit.
- The GBM did not beat the logit (10/12 vs 12/12 seasons). There is no evidence of a usable style × defense interaction beyond the main effects.

## Second pass: style features for floors
- Added aDOT, ypc, outside rate, middle/deep rate, YAC/rec, GL fraction and end-zone rate to the R11 stable-role tier models (`harness11s.py`, `tiers11_style.csv`).
- No improvement; no rule passes all sets.
  - Receptions GBM top30%: .937 overall, but HOLD .889 and W7 .857.
  - Rec yds GBM history threshold: .943 at 26% coverage, but PNO 3/4 and W7E .882.
  - Rush yds and rush+rec are still below .90 at ≥30% coverage.
