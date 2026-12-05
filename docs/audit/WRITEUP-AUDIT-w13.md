# Write-up math audit

Source: `week13` from the GitHub Actions football-publish run artifact (the week as built before this audit). Football numbers only. Read-only report.

- Player lines reconciled: 729. Lines whose math does not add up yet (break or missing number): **143** (19%).
- Published lines among them: 308; unpublished (full-distribution) lines: 421.

## Ranked issues (severity, then lines x typical size of the move)
Impact = lines affected x typical size of the effect in percent. A break means the printed arithmetic or label is provably wrong; a gap means a step has no number or cannot be verified; a note is context.

| rank | issue | severity | lines | typical size | impact | what is wrong |
|---|---|---|---|---|---|---|
| 1 | `range_calibration_floor` | break | 3 | 16.2% | 49 | Floor is labelled the 10th percentile (about 90% of players should reach it) but 74% did over 88 graded lines (-16 points). (e.g. (all players), rush yds) |
| 2 | `dist_band_is_20_80` | break | 1 | 34.0% | 34 | 637 of 637 full-distribution lines show the model's 20th/80th percentile band as 'floor' and 'ceiling' (volume model p20/p80), a band about 34% narrower than the 10th/90th that published lines use (0. (e.g. (unpublished lines), all stats) |
| 3 | `range_calibration_ceiling` | break | 1 | 7.1% | 7 | Ceiling is labelled the 90th percentile (about 10% should exceed it) but 17% did over 88 graded lines (+7 points). (e.g. (all players), rush yds) |
| 4 | `sum_break` | break | 3 | 0.0% | 0 | Emmett Johnson: rush+rec median 50.0 but rush 25.0 + rec 31.0 = 56.0. (e.g. Emmett Johnson, rush+rec yds) |
| 5 | `td_vs_usage` | gap | 13 | 106.2% | 1381 | Jaydn Ott: 0.04 expected TDs is 2% of the team's TD total but his touches (projected carries 2.3, catches 0.0) are 6% of the team's rush+catch volume (ratio 0.26x). (e.g. Jaydn Ott, anytime TD) |
| 6 | `no_number` | gap | 91 | 3.6% | 325 | 'script TRAIL' changes this number but the model printed no number for it; the gap implies -1.7 (-2.9%) before calibration. (e.g. Kenneth Walker III, rush yds) |
| 7 | `cross_line_gap` | gap | 33 | 5.4% | 178 | His start value is not printed, so it was rebuilt from his other line (55.1); the model's own 'uncalibrated median' is 52.4 (-5%, -2.7). The difference is unexplained. (e.g. Jameson Williams, rec yds) |
| 8 | `range_calibration_floor` | gap | 4 | 7.6% | 30 | Floor is labelled the 10th percentile (about 90% of players should reach it) but 82% did over 49 graded lines (-8 points). (e.g. (all players), pass att) |
| 9 | `text_no_number` | gap | 218 | 0.0% | 0 | weather 'trimmed passing numbers' with no number. (e.g. Joe Burrow, pass att) |
| 10 | `text_from_to_equal` | gap | 179 | 0.0% | 0 | Write-up says the factors take the number from 35 to 35 while listing 10 effects (-1.1, +0.6, +0.3, +0.2, -0.1, +0.1, -0.1, -0.1, +0.1, +0.1, net -0.00). (e.g. Joe Burrow, pass att) |
| 11 | `start_not_stated` | gap | 19 | 0.0% | 0 | The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown. (e.g. Jaydn Ott, rec yds) |
| 12 | `metric_not_on_any_line` | gap | 1 | 0.0% | 0 | 1 registered metric(s) reached no line in this build: sleeper_context. (e.g. (registry), metrics) |
| 13 | `conservative_header` | gap | 1 | 0.0% | 0 | USER_STATS.md (the file that feeds the TD model's yardage shares) still opens with the Oct 25 'CONSERVATIVE PUBLISHING ... hit = actual >= it' rule, and its cells are the published conservative number (e.g. (USER_STATS), anytime TD) |
| 14 | `rounding_moves_number` | note | 71 | 17.8% | 1264 | Rounding to the nearest 5 yards moved the starting number from 62 to 60 (-2.0 yards, -3%) before any football factor was applied. (e.g. Amon-Ra St. Brown, rec yds) |
| 15 | `published_vs_median` | note | 21 | 13.5% | 284 | Published 15 vs model median 13.0 (+15%), mostly rounding to the nearest 5 yards. (e.g. Andrei Iosivas, rec yds) |
| 16 | `no_layer` | note | 89 | 0.0% | 0 | No football-factor record was attached to this line, so the factor step is not shown. (e.g. Sione Vaki, receptions) |
| 17 | `layer_erased` | note | 5 | 0.0% | 0 | The football factors moved the number by +2.3 yards, but rounding to the nearest 5 returned it to 115, so they did not change the published prediction. (e.g. Jahmyr Gibbs, rush yds) |
| 18 | `ypa_odd` | note | 1 | 0.0% | 0 | K.McCord: 5.0 yards per attempt in the projection. (e.g. K.McCord, pass yds) |
| 19 | `ypr_odd` | note | 1 | 0.0% | 0 | Ollie Gordon II: 4.4 yards per catch in the projection. (e.g. Ollie Gordon II, rec yds) |

TD model vs usage: running backs' share of team TDs is on average 0.64x their share of touches; pass catchers' is 1.62x. (1.0x = TDs follow touches.)

### range_calibration_floor (break, 3 lines)
- (slate) (all players) rush yds: Floor is labelled the 10th percentile (about 90% of players should reach it) but 74% did over 88 graded lines (-16 points).
- (slate) (all players) rec yds: Floor is labelled the 10th percentile (about 90% of players should reach it) but 79% did over 258 graded lines (-11 points).
- (slate) (all players) rush+rec yds: Floor is labelled the 10th percentile (about 90% of players should reach it) but 69% did over 183 graded lines (-21 points).

### dist_band_is_20_80 (break, 1 lines)
- (slate) (unpublished lines) all stats: 637 of 637 full-distribution lines show the model's 20th/80th percentile band as 'floor' and 'ceiling' (volume model p20/p80), a band about 34% narrower than the 10th/90th that published lines use (0.84 vs 1.28 standard deviations). Same label, narrower range, and the same probability curve is applied to both.

### range_calibration_ceiling (break, 1 lines)
- (slate) (all players) rush yds: Ceiling is labelled the 90th percentile (about 10% should exceed it) but 17% did over 88 graded lines (+7 points).

### sum_break (break, 3 lines)
- KC@LA Emmett Johnson rush+rec yds: Emmett Johnson: rush+rec median 50.0 but rush 25.0 + rec 31.0 = 56.0.
- DET@ATL Bijan Robinson rush+rec yds: Bijan Robinson: rush+rec median 86.0 but rush 76.0 + rec 23.0 = 99.0.
- CIN@CLE Dylan Sampson rush+rec yds: Dylan Sampson: rush+rec median 30.0 but rush 12.0 + rec 22.0 = 34.0.

### td_vs_usage (gap, 13 lines)
- 2026_13_KC_LA Jaydn Ott anytime TD: Jaydn Ott: 0.04 expected TDs is 2% of the team's TD total but his touches (projected carries 2.3, catches 0.0) are 6% of the team's rush+catch volume (ratio 0.26x).
- 2026_13_KC_LA Ronnie Rivers anytime TD: Ronnie Rivers: 0.12 expected TDs is 5% of the team's TD total but his touches (projected carries 6.0, catches 0.5) are 16% of the team's rush+catch volume (ratio 0.31x).
- 2026_13_CIN_CLE Dylan Sampson anytime TD: Dylan Sampson: 0.14 expected TDs is 8% of the team's TD total but his touches (projected carries 3.1, catches 3.0) are 21% of the team's rush+catch volume (ratio 0.38x).
- 2026_13_WAS_TEN Elic Ayomanor anytime TD: Elic Ayomanor: 0.52 expected TDs is 20% of the team's TD total but his touches (projected carries 0.0, catches 2.8) are 7% of the team's rush+catch volume (ratio 2.99x).
- 2026_13_WAS_TEN Nicholas Singleton anytime TD: Nicholas Singleton: 0.06 expected TDs is 2% of the team's TD total but his touches (projected carries 2.6, catches 0.0) are 8% of the team's rush+catch volume (ratio 0.32x).
- 2026_13_GB_NO Matthew Golden anytime TD: Matthew Golden: 0.55 expected TDs is 24% of the team's TD total but his touches (projected carries 0.0, catches 3.9) are 9% of the team's rush+catch volume (ratio 2.68x).
- 2026_13_GB_NO Kaleb Johnson anytime TD: Kaleb Johnson: 0.17 expected TDs is 7% of the team's TD total but his touches (projected carries 7.4, catches 0.4) are 21% of the team's rush+catch volume (ratio 0.34x).
- 2026_13_GB_NO Audric Estime anytime TD: Audric Estime: 0.18 expected TDs is 8% of the team's TD total but his touches (projected carries 8.6, catches 0.5) are 22% of the team's rush+catch volume (ratio 0.36x).
- 2026_13_GB_NO Devaughn Vele anytime TD: Devaughn Vele: 0.28 expected TDs is 12% of the team's TD total but his touches (projected carries 0.0, catches 2.5) are 5% of the team's rush+catch volume (ratio 2.50x).
- 2026_13_SF_NYG Jordan James anytime TD: Jordan James: 0.09 expected TDs is 2% of the team's TD total but his touches (projected carries 3.9, catches 0.0) are 11% of the team's rush+catch volume (ratio 0.23x).
- 2026_13_MIA_DEN Courtland Sutton anytime TD: Courtland Sutton: 0.33 expected TDs is 17% of the team's TD total but his touches (projected carries 0.0, catches 2.2) are 7% of the team's rush+catch volume (ratio 2.52x).
- 2026_13_HOU_PIT Emari Demercado anytime TD: Emari Demercado: 0.09 expected TDs is 4% of the team's TD total but his touches (projected carries 3.0, catches 1.6) are 13% of the team's rush+catch volume (ratio 0.30x).
- … and 1 more (see the JSON).

### no_number (gap, 91 lines)
- KC@LA Kenneth Walker III rush yds: 'script TRAIL' changes this number but the model printed no number for it; the gap implies -1.7 (-2.9%) before calibration.
- KC@LA Emmett Johnson rush yds: 'script TRAIL' changes this number but the model printed no number for it; the gap implies -0.8 (-2.9%) before calibration.
- KC@LA Jaydn Ott rush yds: 'script TRAIL' changes this number but the model printed no number for it, so the chain cannot show its size.
- KC@LA Kyren Williams rush yds: 'script LEAD' changes this number but the model printed no number for it; the gap implies 1 (+2.8%) before calibration.
- KC@LA Blake Corum rush yds: 'script LEAD' changes this number but the model printed no number for it; the gap implies 2 (+3.1%) before calibration.
- KC@LA Ronnie Rivers rush yds: 'script LEAD' changes this number but the model printed no number for it; the gap implies 1.1 (+3.9%) before calibration.
- DET@ATL Jahmyr Gibbs rush yds: 'script LEAD' changes this number but the model printed no number for it; the gap implies 3.6 (+2.9%) before calibration.
- DET@ATL Sione Vaki rush yds: 'script LEAD' changes this number but the model printed no number for it; the gap implies 0.7 (+4.2%) before calibration.
- DET@ATL M.Penix pass att: The cap clause lists the situation modifiers (base = F14.17 neutral-state dropback rate 51.6% season / 51.5% last 4 (n=312 snaps); script +0.060; trail pass boost +0.032 (backtest W6 review K1); R17 pace: DET pass rate faced +0.062 (shrunk; 8.1 wind -0.02) but prints only their combined effect, not each one's number.
- DET@ATL M.Penix pass yds: 'median pulled to floor band' changes this number but the model printed no number for it; the gap implies -24.7 (-9.8%) to reach the printed median.
- DET@ATL Bijan Robinson rush att: The cap clause lists the situation modifiers (base = F14.17 neutral-state dropback rate 51.6% season / 51.5% last 4 (n=312 snaps); script +0.060; trail pass boost +0.032 (backtest W6 review K1); R17 pace: DET pass rate faced +0.062 (shrunk; 8.1 wind -0.02) but prints only their combined effect, not each one's number.
- DET@ATL Bijan Robinson rush yds: The cap clause lists the situation modifiers (base = F14.17 neutral-state dropback rate 51.6% season / 51.5% last 4 (n=312 snaps); script +0.060; trail pass boost +0.032 (backtest W6 review K1); R17 pace: DET pass rate faced +0.062 (shrunk; 8.1 wind -0.02) but prints only their combined effect, not each one's number.
- … and 79 more (see the JSON).

### cross_line_gap (gap, 33 lines)
- DET@ATL Jameson Williams rec yds: His start value is not printed, so it was rebuilt from his other line (55.1); the model's own 'uncalibrated median' is 52.4 (-5%, -2.7). The difference is unexplained.
- DET@ATL Jahan Dotson rec yds: His start value is not printed, so it was rebuilt from his other line (33.9); the model's own 'uncalibrated median' is 32.2 (-5%, -1.7). The difference is unexplained.
- JAX@CHI Jakobi Meyers rec yds: His start value is not printed, so it was rebuilt from his other line (38.7); the model's own 'uncalibrated median' is 36.7 (-5%, -2). The difference is unexplained.
- JAX@CHI Brenton Strange rec yds: His start value is not printed, so it was rebuilt from his other line (22.5); the model's own 'uncalibrated median' is 21.4 (-5%, -1.1). The difference is unexplained.
- JAX@CHI D'Andre Swift rec yds: His start value is not printed, so it was rebuilt from his other line (25.3); the model's own 'uncalibrated median' is 24.1 (-5%, -1.2). The difference is unexplained.
- JAX@CHI Luther Burden III rec yds: His start value is not printed, so it was rebuilt from his other line (71.8); the model's own 'uncalibrated median' is 68.1 (-5%, -3.7). The difference is unexplained.
- JAX@CHI Kalif Raymond rec yds: His start value is not printed, so it was rebuilt from his other line (42.9); the model's own 'uncalibrated median' is 40.8 (-5%, -2.1). The difference is unexplained.
- CIN@CLE Dohnte Meyers rec yds: His start value is not printed, so it was rebuilt from his other line (18.2); the model's own 'uncalibrated median' is 17.2 (-5%, -1). The difference is unexplained.
- CIN@CLE Andrei Iosivas rec yds: His start value is not printed, so it was rebuilt from his other line (15.1); the model's own 'uncalibrated median' is 14.3 (-5%, -0.8). The difference is unexplained.
- CIN@CLE Quinshon Judkins rec yds: His start value is not printed, so it was rebuilt from his other line (13.7); the model's own 'uncalibrated median' is 12.9 (-6%, -0.8). The difference is unexplained.
- CIN@CLE KC Concepcion rec yds: His start value is not printed, so it was rebuilt from his other line (33.7); the model's own 'uncalibrated median' is 31.8 (-6%, -1.9). The difference is unexplained.
- CIN@CLE Denzel Boston rec yds: His start value is not printed, so it was rebuilt from his other line (37.4); the model's own 'uncalibrated median' is 35.6 (-5%, -1.8). The difference is unexplained.
- … and 21 more (see the JSON).

### range_calibration_floor (gap, 4 lines)
- (slate) (all players) pass att: Floor is labelled the 10th percentile (about 90% of players should reach it) but 82% did over 49 graded lines (-8 points).
- (slate) (all players) pass yds: Floor is labelled the 10th percentile (about 90% of players should reach it) but 96% did over 49 graded lines (+6 points).
- (slate) (all players) pass TD: Floor is labelled the 10th percentile (about 90% of players should reach it) but 98% did over 49 graded lines (+8 points).
- (slate) (all players) INT: Floor is labelled the 10th percentile (about 90% of players should reach it) but 98% did over 49 graded lines (+8 points).

### text_no_number (gap, 218 lines)
- 2026_13_CIN_CLE Joe Burrow pass att: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Joe Burrow completions: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Joe Burrow pass yds: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Joe Burrow pass TD: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Joe Burrow INT: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Chase Brown rush att: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Chase Brown rush yds: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Chase Brown receptions: 'Under pressure, throws get shorter' is listed with no number.
- 2026_13_CIN_CLE Chase Brown receptions: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Chase Brown rec yds: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Chase Brown rush+rec yds: weather 'trimmed passing numbers' with no number.
- 2026_13_CIN_CLE Samaje Perine rush att: weather 'trimmed passing numbers' with no number.
- … and 206 more (see the JSON).

### text_from_to_equal (gap, 179 lines)
- 2026_13_CIN_CLE Joe Burrow pass att: Write-up says the factors take the number from 35 to 35 while listing 10 effects (-1.1, +0.6, +0.3, +0.2, -0.1, +0.1, -0.1, -0.1, +0.1, +0.1, net -0.00).
- 2026_13_CIN_CLE Ja'Marr Chase receptions: Write-up says the factors take the number from 6 to 6 while listing 7 effects (+0.4, -0.2, +0.2, -0.1, -0.1, +0.1, +0.1, net +0.40).
- 2026_13_CIN_CLE Ja'Marr Chase rec yds: Write-up says the factors take the number from 70 to 70 while listing 16 effects (-2.9, +2.6, -0.9, +0.9, -0.7, -0.6, +0.5, -0.4, +0.3, +0.3, +0.2, +0.2, +0.2, -0.1, -0.1, -0.1, net -0.60).
- 2026_13_CIN_CLE Mike Gesicki receptions: Write-up says the factors take the number from 2 to 2 while listing 3 effects (-0.2, -0.1, +0.1, net -0.20).
- 2026_13_CIN_CLE Dohnte Meyers rec yds: Write-up says the factors take the number from 15 to 15 while listing 10 effects (+0.6, +0.2, -0.2, -0.2, -0.1, +0.1, -0.1, -0.1, +0.1, +0.1, net +0.40).
- 2026_13_CIN_CLE Andrei Iosivas rec yds: Write-up says the factors take the number from 15 to 15 while listing 9 effects (+0.6, +0.2, -0.2, +0.2, -0.1, -0.1, -0.1, +0.1, +0.1, net +0.70).
- 2026_13_CIN_CLE Quinshon Judkins rush att: Write-up says the factors take the number from 10 to 10 while listing 5 effects (-0.2, +0.1, -0.1, +0.1, -0.1, net -0.20).
- 2026_13_CIN_CLE Quinshon Judkins rush yds: Write-up says the factors take the number from 30 to 30 while listing 16 effects (-0.8, -0.5, -0.4, +0.3, +0.2, -0.2, +0.2, +0.2, -0.2, +0.1, -0.1, +0.1, -0.1, -0.1, +0.1, -0.1, net -1.30).
- 2026_13_CIN_CLE Quinshon Judkins receptions: Write-up says the factors take the number from 2 to 2 while listing 2 effects (+0.1, -0.1, net +0.00).
- 2026_13_CIN_CLE Quinshon Judkins rec yds: Write-up says the factors take the number from 10 to 10 while listing 11 effects (+0.5, -0.4, +0.2, +0.2, +0.1, -0.1, -0.1, +0.1, -0.1, +0.1, -0.1, net +0.40).
- 2026_13_CIN_CLE Quinshon Judkins rush+rec yds: Write-up says the factors take the number from 40 to 40 while listing 17 effects (+1.3, -1.0, -0.6, +0.5, -0.5, -0.4, -0.4, -0.3, -0.2, +0.2, +0.2, +0.2, +0.2, +0.1, +0.1, +0.1, -0.1, net -0.60).
- 2026_13_CIN_CLE Dylan Sampson receptions: Write-up says the factors take the number from 3 to 3 while listing 3 effects (+0.1, -0.1, +0.1, net +0.10).
- … and 167 more (see the JSON).

### start_not_stated (gap, 19 lines)
- KC@LA Jaydn Ott rec yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- JAX@CHI C.Williams rush att: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- JAX@CHI C.Williams rush yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- CIN@CLE S.Sanders rush att: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- CIN@CLE S.Sanders rush yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- WAS@TEN J.Daniels rush att: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- WAS@TEN J.Daniels rush yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- WAS@TEN Nicholas Singleton rec yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- WAS@TEN Julius Chestnut rush att: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- WAS@TEN Julius Chestnut rush yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- SF@NYG B.Purdy rush att: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- SF@NYG B.Purdy rush yds: The model did not print the number this line starts from (for example the target or carry count), so the first steps cannot be shown.
- … and 7 more (see the JSON).

### metric_not_on_any_line (gap, 1 lines)
- (slate) (registry) metrics: 1 registered metric(s) reached no line in this build: sleeper_context.

### conservative_header (gap, 1 lines)
- (slate) (USER_STATS) anytime TD: USER_STATS.md (the file that feeds the TD model's yardage shares) still opens with the Oct 25 'CONSERVATIVE PUBLISHING ... hit = actual >= it' rule, and its cells are the published conservative numbers (for example CIN 12 points, CLE 9 points), not model medians. That contradicts the Nov 30 rule (no hit-rate targets, floors/ceilings from the model's own range).

### rounding_moves_number (note, 71 lines)
- DET@ATL Amon-Ra St. Brown rec yds: Rounding to the nearest 5 yards moved the starting number from 62 to 60 (-2.0 yards, -3%) before any football factor was applied.
- DET@ATL Sione Vaki rec yds: Rounding to the nearest 5 yards moved the starting number from 7 to 5 (-2.0 yards, -29%) before any football factor was applied.
- DET@ATL Kyle Pitts rec yds: Rounding to the nearest 5 yards moved the starting number from 27 to 25 (-2.0 yards, -7%) before any football factor was applied.
- JAX@CHI Chris Rodriguez Jr. rec yds: Rounding to the nearest 5 yards moved the starting number from 3 to 0 (-3.0 yards, -100%) before any football factor was applied.
- JAX@CHI Chris Rodriguez Jr. rush+rec yds: Rounding to the nearest 5 yards moved the starting number from 22 to 20 (-2.0 yards, -9%) before any football factor was applied.
- JAX@CHI Salvon Ahmed rec yds: Rounding to the nearest 5 yards moved the starting number from 3 to 0 (-3.0 yards, -100%) before any football factor was applied.
- CIN@CLE Chase Brown rec yds: Rounding to the nearest 5 yards moved the starting number from 23 to 25 (+2.0 yards, +9%) before any football factor was applied.
- CIN@CLE Chase Brown rush+rec yds: Rounding to the nearest 5 yards moved the starting number from 58 to 60 (+2.0 yards, +3%) before any football factor was applied.
- CIN@CLE Samaje Perine rush+rec yds: Rounding to the nearest 5 yards moved the starting number from 37 to 35 (-2.0 yards, -5%) before any football factor was applied.
- CIN@CLE Andrei Iosivas rec yds: Rounding to the nearest 5 yards moved the starting number from 13 to 15 (+2.0 yards, +15%) before any football factor was applied.
- CIN@CLE Quinshon Judkins rush yds: Rounding to the nearest 5 yards moved the starting number from 32 to 30 (-2.0 yards, -6%) before any football factor was applied.
- CIN@CLE Quinshon Judkins rec yds: Rounding to the nearest 5 yards moved the starting number from 12 to 10 (-2.0 yards, -17%) before any football factor was applied.
- … and 59 more (see the JSON).

### published_vs_median (note, 21 lines)
- CIN@CLE Andrei Iosivas rec yds: Published 15 vs model median 13.0 (+15%), mostly rounding to the nearest 5 yards.
- CIN@CLE Quinshon Judkins rec yds: Published 10 vs model median 12.0 (-17%), mostly rounding to the nearest 5 yards.
- WAS@TEN Rachaad White rush yds: Published 20 vs model median 18.0 (+11%), mostly rounding to the nearest 5 yards.
- GB@NO Kaleb Johnson rush+rec yds: Published 35 vs model median 31.0 (+13%), mostly rounding to the nearest 5 yards.
- GB@NO Savion Williams rec yds: Published 15 vs model median 17.0 (-12%), mostly rounding to the nearest 5 yards.
- GB@NO Skyy Moore rec yds: Published 15 vs model median 13.0 (+15%), mostly rounding to the nearest 5 yards.
- SF@NYG Devin Singletary rush yds: Published 20 vs model median 18.0 (+11%), mostly rounding to the nearest 5 yards.
- LAC@TB Charlie Kolar rec yds: Published 15 vs model median 13.0 (+15%), mostly rounding to the nearest 5 yards.
- PHI@ARI Darius Cooper rec yds: Published 20 vs model median 18.0 (+11%), mostly rounding to the nearest 5 yards.
- PHI@ARI Reggie Virgil rec yds: Published 15 vs model median 17.0 (-12%), mostly rounding to the nearest 5 yards.
- CAR@MIN Trevor Etienne rush yds: Published 20 vs model median 18.0 (+11%), mostly rounding to the nearest 5 yards.
- CAR@MIN Mitchell Evans rec yds: Published 15 vs model median 17.0 (-12%), mostly rounding to the nearest 5 yards.
- … and 9 more (see the JSON).

### no_layer (note, 89 lines)
- DET@ATL Sione Vaki receptions: No football-factor record was attached to this line, so the factor step is not shown.
- DET@ATL Sione Vaki rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- DET@ATL Khalil Herbert receptions: No football-factor record was attached to this line, so the factor step is not shown.
- DET@ATL Khalil Herbert rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- DET@ATL Olamide Zaccheaus receptions: No football-factor record was attached to this line, so the factor step is not shown.
- DET@ATL Olamide Zaccheaus rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Chris Rodriguez Jr. receptions: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Chris Rodriguez Jr. rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Brian Thomas Jr. receptions: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Brian Thomas Jr. rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Kyle Monangai receptions: No football-factor record was attached to this line, so the factor step is not shown.
- JAX@CHI Kyle Monangai rec yds: No football-factor record was attached to this line, so the factor step is not shown.
- … and 77 more (see the JSON).

### layer_erased (note, 5 lines)
- DET@ATL Jahmyr Gibbs rush yds: The football factors moved the number by +2.3 yards, but rounding to the nearest 5 returned it to 115, so they did not change the published prediction.
- DET@ATL Sam LaPorta rec yds: The football factors moved the number by -2.2 yards, but rounding to the nearest 5 returned it to 40, so they did not change the published prediction.
- WAS@TEN Jacory Croskey-Merritt rush yds: The football factors moved the number by +2.2 yards, but rounding to the nearest 5 returned it to 30, so they did not change the published prediction.
- GB@NO MarShawn Lloyd rush+rec yds: The football factors moved the number by +2.0 yards, but rounding to the nearest 5 returned it to 20, so they did not change the published prediction.
- SF@NYG Christian McCaffrey rush yds: The football factors moved the number by +2.0 yards, but rounding to the nearest 5 returned it to 50, so they did not change the published prediction.

### ypa_odd (note, 1 lines)
- MIA@DEN K.McCord pass yds: K.McCord: 5.0 yards per attempt in the projection.

### ypr_odd (note, 1 lines)
- MIA@DEN Ollie Gordon II rec yds: Ollie Gordon II: 4.4 yards per catch in the projection.

