# Floor / Prediction / Ceiling format (James, Oct 26 2026 8:40 AM ET)

Status: **installed 8:55 AM ET, default OFF** (`model_flags.json publish_triplet.enabled = false`). The published numbers and the grading do not change until the flag is turned on.
Backup of the replaced files: `audit_bak/pre_triplet_20261026/` (SHA256SUMS included). No run.sh was run, and week7/ was not touched.

## What a line looks like (flag on)
`- Patrick Mahomes: pass yds floor 125 / prediction 215 / ceiling 320`
- **FLOOR** is exactly today's published conservative number: k_cons × model, Poisson tau .75 for INT, pass TD and FG, rounded the same way. Grading, tracking and PUBLISHED.json `lines` still use the floor-form text. The triplet text sits in a separate `display` field.
- **PREDICTION** is the model median before k_cons. For pass TD, INT and FG it is the Poisson median.
- **CEILING** is a high number the actual should stay at or under ~85% of the time, out of sample.
- The layout keeps grouped bullets, full team names, kickoff order and away team first. Blank lines stay blank with their reasons. Winners, margin, total and yes/no picks are unchanged.

## Ceiling method (walk-forward, same sets as cons3.py, no look-ahead)
Sets: TUNE wk2–4 / HOLD wk5+SEA@DEN / W6 / W7 TNF / PNO / W7E. For each week, the scale was fitted on earlier weeks only (minimum 20 rows) at target tau .85. OOS = HOLD+W6+W7+PNO+W7E (n 1457).

Chosen family "sqrt": ceiling = pred + z·sqrt(pred·s), with s = 10 for yards and 1 for counts. Yards round to 5s and counts to whole numbers. A count ceiling is at least pred+1.
I tested a plain multiplier as well. It gave the same pooled coverage (.874) but was badly over-wide on big projections: rec yds top-tercile coverage .97 at about 3× (e.g. Lamb 75 → 210). The sqrt family gets .91 at 2.3×. The multiplier fit is kept in the config (`k`) but is not used.
A player's rush+rec ceiling is at least the higher of his rush yds and rec yds ceilings. INT, pass TD and team FG use the Poisson 80th percentile: INT OOS .887; pass TD/FG checked on 2023–25 data at .879/.893.

| category | z | OOS cover (act ≤ ceiling) | W7E cover | ceiling ÷ prediction |
|---|---|---|---|---|
| pass att | 1.55 | .921 | 1.00 | 1.40 |
| completions | 1.30 | .937 | 1.00 | 1.43 |
| pass yds | 2.30 | .857 | .917 | 1.51 |
| rush att | 1.40 | .798 | .562 | 1.32 |
| rush yds | 1.50 | .816 | .550 | 1.61 |
| receptions | 1.45 | .883 | .868 | 1.95 |
| rec yds | 2.70 | .892 | .812 | 2.64 |
| rush+rec yds | 1.75 | .845 | .636 | 1.69 |
| team points | 1.95 | .842 | .643 | 1.42 |
| team sacks | 1.55 | .803 | .929 | 1.99 |
| team total yards | 1.75 | .895 | .857 | 1.33 |
| INTs / pass TDs / team FGs | Poisson p80 | .887 / (.879 / .893 hist.) | | |

Pooled: OOS **.870**, W7E .808, all rows .794. The rush stats ran low on W7E (n ≈ 10–20, small sample).
Fresh check: the Oct 25 4 PM games and SNF were not in the fit. On 145 lines, the actual was at or under the ceiling **.89** of the time, at or above the floor .869, and between the two .76. KC@SEA alone: .895 (n 38).

## Examples: KC@SEA, SNF Oct 25. The floors equal what was published at 08:47 ET.
| player | stat | floor / prediction / ceiling | actual |
|---|---|---|---|
| Patrick Mahomes | pass att | 24 / 33 / 42 | 33 |
| Patrick Mahomes | completions | 14 / 21 / 27 | 19 |
| Patrick Mahomes | pass yds | 125 / 215 / 320 | 165 |
| Kenneth Walker III | rush att | 8 / 17 / 23 | 14 |
| Kenneth Walker III | rush yds | 40 / 80 / 120 | 36 (floor miss) |
| Travis Kelce | receptions | 2 / 4 / 7 | 4 |
| Travis Kelce | rec yds | 20 / 45 / 100 | 44 |
| Jaxon Smith-Njigba | rec yds | 35 / 70 / 140 | 150 (over ceiling) |
| Emanuel Wilson | rush yds | 25 / 50 / 85 | 100 (over ceiling) |
MNF preview (DAL@PHI): Dak Prescott pass yds 140/240/355, Javonte Williams rush yds 30/55/90, CeeDee Lamb rec yds 35/75/150, Dallas points 11/22/31.

## How to switch on
1. `model_flags.json` → `"publish_triplet": {"enabled": true, ...}`
2. `output_flags.json` → `"include_stats": [...]` lists the categories that get the three numbers. All 14 are listed now. Any category not listed stays floor-only. Common aliases are accepted (e.g. "pass yards", "INT", "carries", "points"). An unknown name stops the build with `TRIPLET CONFIG FAIL`.
3. The next run.sh (e.g. the ~6:50 PM ET MNF rebuild) picks it up. Nothing else is needed.
To turn it off, set enabled to false. The output then matches the old format byte for byte; this was tested.

## File changes
- NEW `triplet_lib.py`: config, ceiling formula, line format, header note, category aliases.
- `thresholds.py`: records floor, prediction and ceiling for every stat line. When on, it adds the note to the THRESHOLDS header, triplet bullets, and `display` + top-level `triplet` meta in PUBLISHED.json. `lines` (graded) are unchanged.
- `published_sync.py`: MESSAGE.md team-points and key-yards lines use the display text when on.
- `verify.py`: compares against display. New TRIPLET check: the floor must equal the graded number exactly, floor ≤ prediction ≤ ceiling, and lengths must match. The practice/pending rule also understands the triplet form.
- `model_flags.json`: new `publish_triplet` block (enabled false, family sqrt, z, k, poisson_tau .80, fit_through_week 7). `output_flags.json`: new `include_stats` + note.

## Tests (scratch mirror /workspace/fb_triplet/mirror, no fetch)
- Flag off: identical to baseline. GATE VERIFY OK.
- Flag on: GATE VERIFY OK (236 triplet lines), and the floor `lines`/`td` in PUBLISHED.json are identical to baseline.
- Subset include_stats: OK. Bad category: fails as intended. Tampered floor: verify FAILs as intended. Window merge into an older floor-only slate: verify OK.

## Caveats
- During a window merge, games built before the switch stay floor-only, but the header note describes the triplet format. At 6:50 PM only DAL@PHI is live, so this does not matter tonight.
- Ceilings were fitted through week 7. Refit after week 8 (ceil_sqrt_final.py in /workspace/fb_triplet).
- Pre-existing quirk, unchanged: the team item filter `startswith('- Dallas ')` also catches Dallas Goedert lines.
