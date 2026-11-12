# Improvement round 5: Oct 25 2026, from 6:08 PM ET — home/venue/head-to-head signals (James 6:07 PM: "hosting data of teams playing each other and stadiums")
Grading: stat HIT if actual ≥ published; no market lines (spread_line/total_line/moneylines in sched.csv are NEVER used, not even as a baseline); walk-forward only.

## STATUS (progress log)
- 6:08 PM ET: started. 6:19 PM ET: finished — nothing passed, nothing live. Note: the live home edge is +1.5 (−0.5 in division games), gen.py line 371 / bt.py home=1.5 + home_div 0.5 — not 2.0 as the brief said. A flat +2.0 was already rejected in round 2.
- 6:11 PM ET: historical walk-forward test done (scripts improve_round5_20261025/hist.py, sig.py, sig2.py). Baseline = Elo-style margin + points ratings updated game by game, season carryover .67, league HFA = mean of prior 3 seasons, tuned on 2005-14 only; eval 2015–2026 wk6 (n 3121): margin MAE 10.16, total MAE 10.79. Each signal: OLS coefficient refit each season on 2005..season−1 only, applied to the next season ("net" = vs an intercept-only control).

## 1. Historical walk-forward results (2015–2026 wk6, n = 3121 games; dMAE in points, negative = better; "seasons better" out of 12)
| Signal | Target | net dMAE | seasons better | fitted coef (2005–2025 fit) | Verdict |
|---|---|---|---|---|---|
| (a) team-specific home edge: home team's past home residual, shrunk n/(n+k), k 10–100, last 5 seasons | margin | +.008 (worse at every k) | 5/12 | +.05…+.15 | **FAIL** – no persistent team HFA |
| (a) away team's past road residual | margin | +.002 | 8/12 | ~+.1 | FAIL |
| (a) both | margin | +.010 | 4/12 | | FAIL. Split-half check: team home residual odd vs even seasons r = −.05 |
| (b) stadium total residual (home stadium's past total residual, shrunk k25) | total | −.022 alone; −.005 on top of dome/wind/cold | 10/12 | +.49 (alone), +.29 (with controls) | weak PASS (small); stadium odd/even-season r = −.30 → mostly not stable beyond roof/surface |
| (b) dome/closed roof | total | −.016 | 7/12 | +2.06 alone, +1.67 with wind/cold, +.88 with grass | PASS (historical) |
| (b) outdoor wind ≥15 mph | total | −.017 | 6/12 | −3.3 to −3.8 | PASS – already live as 8.1 wind (−1/team = −2 total); history says ~−3.3 |
| (b) outdoor temp ≤32 F | total | +.000 | 5/12 | −.1 with controls | FAIL |
| (b) natural grass | total | −.020 alone; −.006 on top of dome/wind/cold | 9/12 | −.84…−1.5 | PASS (historical, small) |
| (b) Denver altitude | total / margin | +.005 / −.003 | 4/12 / 8/12 | −.5 total, +.9 margin | FAIL / noise |
| dome+wind+cold+grass+stadium resid together | total | −.036 | 8/12 | | best venue package (≈0.3% of total MAE) |
| (c) head-to-head last meeting (≤1 season ago) margin residual | margin | +.013 | 4/12 | −.02 | **FAIL** |
| (c) H2H, same both head coaches and both QBs | margin | +.011 | 5/12 | −.01 | FAIL |
| (c) H2H total residual (any / same HC+QB) | total | −.002 / +.002 | 7/12 / 4/12 | ~0 | FAIL |
| (d) division rematch flag | margin | +.003 | 7/12 | −.2 | FAIL |
| (d) rematch: first-meeting residual / raw margin | margin | +.000 / +.001 | 8/12 / 7/12 | +.03 / +.02 | FAIL (no revenge/regression effect) |
| (d) division game reduces home edge | margin | −.000 | 5/12 | −.75 | neutral (live −0.5 is consistent with the coef but adds no out-of-sample accuracy) |
| (e) rest differential | margin | −.014 | 9/12 | +.21 pts/day | PASS – already live (0.25/day, cap 1.5); coefficient confirms it |
| (e) home off bye / away off bye | margin | −.008 | 8/12 | +.9 / −1.2 | PASS but overlaps rest diff (live) |
| (e) primetime home edge | margin | +.001 | 8/12 | +.27 | FAIL |
| (e) TNF home edge | margin | +.000 | 8/12 | −.27 | FAIL |
| (e) primetime total | total | +.011 | 4/12 | +.13 | FAIL |
League HFA (mean of prior 3 seasons of rating-free home margins): ~2.3–2.5 in 2015–19, 0.6–1.4 in 2021–23 (COVID/no-crowd hangover), 2.2 for 2026. Our live +1.5 (−0.5 div) sits inside that band; round 2 already rejected 2.0 on the 2026 harness.
Note: the harness does not model weather/roof at all (bt.py `wx` is off because weather is not reproducible walk-forward), and live gen.py has NO dome term — only the 8.1 wind −1/team. So dome and grass are genuinely new.

### (f) team-specific home vs road splits (nflverse pbp 2021–2025, splits.py)
Per team-season home-minus-road difference, correlated with the same team's split the next season (4 season pairs, 32 teams):
| Stat (offense) | League home − road | Team split sd | Season-to-season r (2021→22, 22→23, 23→24, 24→25) | mean r |
|---|---|---|---|---|
| Pass att (incl. sacks) | +0.17 | 3.7 | −.16, +.05, +.26, −.18 | −.01 |
| Rush att | +0.73 | 3.4 | +.23, −.21, −.07, −.13 | −.05 |
| Sacks taken | −0.06 | 0.76 | +.13, +.28, −.23, −.12 | +.02 |
| Turnovers | −0.07 | 0.54 | −.22, +.06, +.16, −.01 | .00 |
**FAIL – team-specific home/road volume splits are pure noise year to year.** League-level home effects are tiny (+0.7 rush att, −0.06 sacks, −0.07 TO per team-game) and mostly game-script (home teams lead more).

### Venue effect on stat categories (venstat.py, team-game means 2021–2025, raw, not team-adjusted)
| | Pass att | Cmp | Pass yds | YPA | Rush att | Rush yds | Sacks | Pts |
|---|---|---|---|---|---|---|---|---|
| Outdoor | 35.5 | 21.2 | 229.8 | 6.56 | 27.0 | 117.4 | 2.43 | 22.0 |
| Dome/closed | 36.5 | 22.1 | 245.2 | 6.80 | 26.9 | 116.8 | 2.38 | 23.6 |
| Outdoor turf | 35.8 | 21.4 | 231.9 | 6.56 | 27.2 | 119.2 | 2.50 | 22.6 |
| Outdoor grass | 35.4 | 21.1 | 228.8 | 6.55 | 27.0 | 116.6 | 2.39 | 21.7 |
| Outdoor wind <15 | 35.7 | | 232.3 | 6.60 | | 117.3 | | 22.2 |
| Outdoor wind ≥15 | 34.0 | | 205.7 | 6.13 | | 118.5 | | 20.2 |
Dome = about +15 pass yds and +1.6 pts per team, rushing unchanged. Grass vs outdoor turf ≈ −3 pass yds, −2.6 rush yds, −0.9 pts per team. Wind ≥15 = −27 pass yds, −2 pts per team (live 8.1 wind already cuts passing −8% and −1 pt per team).

## 2. 2026 harness test (fb_improve/backtest, ev3/r3brun, base = LIVE3 = LIVE + ppd_nk 8 + to_w .9; bt.py param `ven`, backup bt.py.pre_r5; coefficients fit on 2005–2025 schedules only, so no 2026 look-ahead)
Variants: r5A dome +.875 / grass −.84 total pts (half per team); r5B = r5A + stadium residual ×.29 (2021–25, k25); r5C dome +1.67 only; r5D team-specific HFA (home team home resid + away team road resid, k50, ×1 — the history test says this fails); r5E stadium residual only; r5W harness `wx` switch (roof/wind/temp from pbp game rows: dome +.5/team, wind −.15/mph>10, cold −.5, dome YPA ×1.02).

### Harness results (6:17 PM ET; cmp5.py → improve_round5_20261025/cmp5_round1.txt). Keep rule: nMAE better on every one of TUNE/HOLD/W6/W7(TNF)/PNO/W7E, winners not lowered. Δ nMAE (calibrated), then Δ margin MAE / Δ total MAE in points.
LIVE3 rebuilt with the patched bt.py (`ven` off) reproduces the round-4 D_LIVE3.pkl exactly. Base winners 31/10/8/1/0/3 = 53.
| Variant | TUNE | HOLD | W6 | W7 TNF | PNO | W7E | Winners | Total MAE Δ (TUNE/HOLD/W6/W7/PNO/W7E) | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| r5A dome +.875, grass −.84 | +.0007 | +.0007 | −.0008 | +.0188 | −.0188 | +.0083 | 53 | +.03/+.05/−.07/+.84/−.84/+.48 | REJECT |
| r5B r5A + stadium resid ×.29 | +.0003 | −.0017 | −.0033 | +.0282 | −.0188 | +.0118 | 53 | +.01/−.05/−.20/+1.26/−.84/+.64 | REJECT |
| r5C dome +1.67 | −.0004 | +.0012 | −.0015 | 0 | 0 | +.0053 | 53 | 0/+.10/−.13/0/0/+.24 | REJECT |
| r5D team-specific HFA (k50) | +.0036 | −.0063 | +.0095 | −.0045 | 0 | +.0115 | **52** | margin Δ −.19/−.62/+.10/−.15/0/+.46 | REJECT (also fails history) |
| r5E stadium resid ×.29 only | −.0005 | −.0024 | −.0025 | +.0094 | 0 | +.0035 | 53 | −.01/−.10/−.13/+.42/0/+.15 | REJECT (better on 3 big sets, worse on TNF + 1 PM) |
| r5W harness weather switch (roof/wind/temp) | −.0013 | −.0001 | −.0010 | 0 | 0 | 0 | 53 | | REJECT (no effect on W7/PNO/W7E: pbp has no wk-7 weather rows → not testable there; James hit .571→.568) |
James-rule hit (ALL, medians, calibrated) .571 base → .568–.571 for every variant: none raises at-or-above hits. Uncalibrated gives the same verdicts.
Why the single games veto: NE@CHI (Soldier Field, grass, total 54) went far over, so any grass/stadium "lower total" term hurts it; Paris (grass, total 26) is helped. The W7 1 PM slate ran under in domes (IND@MIN 26) so the dome term hurts W7E.

## 3. Verdict
- **Nothing passed the keep rule; nothing went live.** model_flags.json, gen.py, thresholds.py, volume.py and week7/ are untouched; no ./run.sh; no audit_bak/pre_round5 backup was needed (no live file changed). The 6:55 PM ET rebuild runs exactly what was live before this round.
- Harness-only change: fb_improve/backtest/bt.py gained an off-by-default `ven` param (backup bt.py.pre_r5); it reads improve_round5_20261025/venue_r5.json.
- **Firm negatives (large samples, worth recording so we stop revisiting):** team-specific home-field edge, head-to-head history (even same HC + same QBs), division-rematch/revenge, primetime/TNF home edges, team-specific home/road splits in pass/rush volume, sacks, turnovers. All zero or negative out of sample over 2015–2026.
- **Confirmed already-live signals:** rest differential (history coef .21/day vs live .25, cap 1.5), wind ≥15 (history ≈ −3.3 total vs live −2), division home edge reduction (coef −.75 vs live −.5) — no change needed.

## 4. Candidates that help on large historical samples but cannot be validated in the 2026 harness (NOT live; for James)
1. **Venue total package** (dome +0.9, outdoor grass −0.8, wind ≥15 −3.2, stadium residual ×.29): total MAE −.036 pts on 2015–26 (8/12 seasons), −.060 on 2021–26 (5/6 seasons). Real but small (~0.5% of total error). Fails the 2026 single-game sets.
2. **Wind size:** history says about −3.3 total pts for sustained ≥15 mph outdoors vs the live −2 (8.1, −1/team). The 2026 harness has no week-7 weather, so it can't be tested there.
3. **Dome passing factor:** about +15 pass yds and +0.9 att per team-game indoors (raw 2021–25), with rushing unchanged. bt.py's `wxf` dome ×1.02 YPA is the hook; it needs per-game roof data for the ESPN-graded week-7 sets before it can be tested.
4. **League HFA drift:** the walk-forward estimate is 2.2 for 2026 (it was 0.6–1.4 in 2021–23). Live is 1.5 and the round-2 2026 harness rejected 2.0. Re-test after week 8.
