# Fix C: full-distribution lines now show the 10th/90th percentile (Dec 5 2026)

Before: every `|dist|` (full-distribution, unpublished) line showed VOLUME_ALL's floor and ceiling. That is the volume model's 20th/80th percentile (median ± 0.84 SD). Published lines use the 10th/90th (median ± 1.2816 SD, football/model_range.py). Both used the same labels and the same dashboard probability curve, which is anchored on graded 10th/90th lines. In week 13, 729 lines were affected.

After: `dashboard/full_dist.py` `band_p10_p90()` reads the 20/80 band as a normal (the same rule as model_range.normal_band) and widens it to 10/90. A floor clipped at 0 stays 0. Yards stay whole numbers and counts keep 0.1. Each line carries `"band": "p10_p90"`. The prediction is unchanged.

Week 13 effect: mean band width 24.2 → 35.8 (x1.48).

| Dylan Sampson | before (20/80) | after (10/90) |
|---|---|---|
| rush yds | 3 / 12 / 20 | 0 / 12 / 24 |
| rec yds | 13 / 22 / 31 | 8 / 22 / 36 |
| receptions | 1.6 / 3.0 / 4.3 | 0.9 / 3.0 / 5.0 |
| rush+rec | 11 / 30 / 51 | 1 / 30 / 62 |

Follow-up once PR #90 merges: its `_stat_why` says "20th/80th" for dist lines. It should read the `band` field and say 10th/90th.
