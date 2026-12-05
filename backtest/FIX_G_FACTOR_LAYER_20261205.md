# Fix G: football-factor layer on every displayed line + trench/defense input audit (Dec 5 2026)

James (Dec 5, about 3:20 PM ET), on Chase Brown rush attempts 5/10/15: the write-up said the factor check was not attached, so none of it was applied. He asked why all the data isn't being used.

## What was wrong (week 13 live build, run 47562643074, Dec 5 3:02 PM ET)
- The live slate has 1,050 lines. 360 published lines carry a factor record. 184 published lines say "not attached". 457 full-distribution lines have no factor section at all, and the 49 game lines have none either.
- Why the 184 published lines had no record (metric_state.json from the Dec 4 refit):
  - Players with no state row: 12 rush att, 12 rush yds, 6 rush+rec, 25 receptions, 24 rec yds, 5 QB lines. The cause is a position-label bug: PFR snap counts label some backs `HB` (Chase Brown, Samaje Perine), and the r21 selection only matched RB/FB. Rookies whose PFR id was not mapped (for example Jack Endries) were also dropped.
  - Row present but this stat outside the fit set:
    - 57 WR/TE rush+rec (the set covered RBs only)
    - 37 RB receptions and rec yds below 2.5 projected targets
    - 7 QB rushing lines (QB rushing was never covered)
  - KC and LA had no state rows (their TNF game was already played).
- full_dist lines: the factor layer never ran on them. full_dist.py reads VOLUME_ALL directly.

## Change
- `backtest/r21/r21_bt.py`:
  - HB is mapped to RB, and the players.csv position is the fallback.
  - A WIDE set adds every displayed player: QB pass att ≥ 10, rush att ≥ 1 projected (RB, FB, QB, WR), targets ≥ 0.5 (WR, TE, RB, FB), and rush+rec for RB, FB, WR and TE.
  - Weights are still fit on the old CORE rows only. Added rows get the same week-by-week weights; they get state rows plus `core: false`.
  - `FIQ_R21_WIDE=0` restores the old set. The workflow gets input `wide` and a 10-minute cap on the fail-soft Wayback step.
- `football/metric_layer.py` Live.apply: a non-core row, or `ctx.info_only`, returns the full record with `info_only: true` and `mult_info`, and applies mult 1.0 to the number.
- `football/thresholds.py`:
  - Info-only records stay in METRICS_APPLIED.json. Published numbers use the old rules, byte-identical.
  - New dist pass (flag `metric_layer.dist_lines`): every volume row not already scored gets a record with `dist: true`. With `dist_apply` false (the default) the record is info-only.
- `football/explain.py`:
  - `factor_section()` is factored out of render_player. Info-only records print "Shown for information, NOT applied: if applied these factors would take X to Y", followed by the would-be effects.
  - dist records never attach to published lines.
- `dashboard/full_dist.py`: every full-distribution write-up gets a football-factor section. The numbers move only if `dist_apply` is true.
- Flags: `dist_lines: true`, `dist_apply: false`.

## Walk-forward backtest (GitHub Actions football-metrics-r21, branch runs, commit=false)
- Run 47566916651 (wide) and run 47566844573 (core only).
- Seasons 2021–2026: 2021 is warm-up; held-out is 2023–2026. Weights for week w use weeks < w only. The proxy is the trailing 8-game mean.
- Core rows: same as core-only up to run-to-run feed noise. Team points (untouched by this change) moved by the same amount, ≤ 0.03 MAE.

Added rows, MAE without vs with the layer (held-out 2023–26):

| stat | n | without | with | change | seasons better |
|---|---|---|---|---|---|
| rush att | 2954 | 1.879 | 1.890 | +0.59% | 1/5 |
| rush yds | 2954 | 12.827 | 12.916 | +0.69% | 0/5 |
| receptions | 6684 | 0.973 | 0.972 | -0.09% | 4/5 |
| rec yds | 6684 | 11.073 | 11.049 | -0.21% | 3/5 |
| rush+rec yds | 13298 | 20.237 | 20.484 | +1.22% | 0/5 |
| pass att (QB, 10–20 att) | 113 | 11.490 | 11.621 | +1.14% | 1/5 |
| pass yds | 113 | 82.008 | 82.934 | +1.13% | 1/5 |

By group:
- HB-label backs (n = 50): rush att 3.870 → 3.798 (−1.85%); rush yds 22.83 → 22.83.
- QB rushing: rush att +0.61%, rush yds +0.73%.
- WR/TE rush+rec: +1.27%.
- Low-volume receivers' rushing: +4.0%.

For reference, the existing layer on its own core rows (Dec 4 refit, held-out 2023–26):
- rush att 4.337 → 4.349 (+0.29%)
- rush yds 25.714 → 25.666 (−0.19%)
- rec yds 23.270 → 23.234 (−0.16%)
- pass att +0.77%
- team points 7.862 → 7.769 (−1.18%)

Verdict: no clear out-of-sample gain on the added rows. The layer is shown on every line, but not applied to the new ones (info-only).

Scratch check (week-11 inputs, fixed code + wide state with core flags):
- published files are byte-identical with dist_lines on vs off
- 112 previously missing published lines now carry an info-only record
- 135 dist records were written
- Only 2 core QB lines differ from the older state, and that comes from the different refit run's weights, not this change.

## Trench and defense input audit (week 13 METRICS_APPLIED, mean |move| per line)

Legend: A = applied, (s) = shrunk ×0.25, ctl = control only (fit, never applied), nz = share of lines with a non-zero input.

| metric | used | how / stats | moves the number |
|---|---|---|---|
| OL starters out (depth chart + Out/Doubtful) | partly | gen.py F1 = −1 for any team with a starter out. It moves numbers only when the IQ score reaches 2+ (QB yds −10%, RB lead-cut ×0.92, team −2 pts). In the layer it is a control only. | Layer 0% (input 0 on every week-13 line: the Thursday refit runs before Friday designations). F1 fired for 3 offenses this week. |
| OL continuity (starter overlap) | yes | layer, all stats | rush att 1.6%, rush yds 0.4%(s), rec yds 0.2%(s) |
| Line health (sacks + hits allowed) | control | layer ctl; the 3.3 pressure trigger (2+ conditions) pulls QB yds toward the floor | layer 0% |
| ESPN pass-block / run-block / pass-rush / run-stop win rates | no | registered, but held at 0: Wayback gave 2 rows against a gate of 160 | 0% |
| Opposing pass rusher out (DE/OLB) | partly | gen.py 7.3: that defense's hit rate without him → the opposing QB's efficiency | QB pass lines only |
| Coverage defenders out (CB/S) | partly | 7.3 cascade, mods73.json → receivers | receivers only |
| DT / LB / run-stopper injuries | no | nothing on rush lines | 0 |
| Defensive snap-share losses | no | — | 0 |
| Base front 3-4 / 4-3 (ESPN depth chart) | yes (s) | layer | 0.2–0.4% |
| Box count: FTN defenders in box | yes | layer | rush yds 1.15%; others ≤0.14%(s) |
| NGS 8+ box share | yes (s) | layer | ≤0.1% |
| Opp run defense (YPC allowed, last 10) | yes | layer (volume.py dropped the opponent YPC factor in R17) | rush att 0.5%, rush yds 2.1%, pass yds 1.0% |
| Rush EPA matchup | yes (s) | layer | rush yds 0.5% |
| Havoc / NGS blitz / pressure-separation / blitz rate | yes (mostly s) | layer | 0.1–1.8% |
| Run defense by gap / direction | display only | stats.py `run_dir` printed in the game file | 0 |
| Stuff rate, light-box rate | no | — | 0 |

The total layer move on core lines this week is a mean of 3–5% (cap ±10%).

Gaps, and a free source we already have:
1. DT/LB/edge injuries for rush lines: the nflverse injuries and depth_charts already pulled, plus snap_counts defense_pct (to weight by snap share lost).
2. Run defense by gap and stuff rate: nflverse pbp `run_gap`, `run_location`, `yards_gained <= 0`, already in the box cache.
3. ESPN win rates: they need more weekly snapshots. The free path is the weekly ESPN article plus Wayback; the feature turns on by itself once 160 rows exist.
4. ol_out for the upcoming week: refit after the Friday injury report (the Sunday 6 AM refit has it).

Each needs its own walk-forward test before it moves a number.
