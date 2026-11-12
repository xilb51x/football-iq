# Variance analysis — why the misses are so wide, and what was fixed

Written Tue Oct 20 2026 (ET). Walk-forward predictions, weeks 2–6 (77 games; each week predicted only from earlier weeks; game-day actives). Scripts: backtest/va.py (analysis), va_report.py (this file), ev2.py/sc2.py/chain.py (scoring and keep rule). Baseline F0 = refinement model R2 + the two user decisions applied today (completion-rate prior uses the 2026 league completion rate instead of a fixed 64%; inactives score adjustment kept ON). Probability recalibration (decision #1) was NOT applied — it still needs approval. Final = V1 = F0 + the two kept fixes below.

Scaled error = |projection − actual| ÷ the stat's tolerance (pass yds 30, rush/rec yds 15, pass att 4, completions 3, rush att 3, receptions 1, sacks 1, team yds 40, team points 4, margin 7, total 7). Total error S = sum over stats of mean scaled error (F0 19.10, V1 19.02).

## 1. Where the error comes from (V1: share of total scaled error removed if that source were known perfectly)

Shares overlap (separate what-ifs, not slices of one pie).

| Rank | Source | Share removed | Fixable before kickoff? |
|---|---|---|---|
| 1 | Per-game efficiency (yards per attempt/catch/carry, points per play) | 18.1% | Mostly NO: game-to-game noise; only the median can be improved, not the spread |
| 2 | Per-game volume (attempts, targets, carries, plays) | 17.4% | PARTLY: roles/snap changes and inactives are partly knowable (practice reports, 90-min inactives); the rest is play-count noise |
| 3 | All median error combined (each player's/team's own true walk-forward median) | 16.0% | CEILING on what better medians can ever fix; ~84% of error remains even then |
| 4 | Game script (if the final margin were known; linear) | 3.5% | NO in practice: needs the result; only via better margin forecasts |
| 5 | Stat-level average bias (in-sample) | 0.1% | Yes, but tiny |
| 6 | Bias correction using only prior weeks | -1.1% | Tested: makes it WORSE (bias moves week to week) |

Role changes: 203 of 904 player lines had a snap-share swing of 15+ points vs the player's prior average; they carry 22% of player error. Snap up → projection too low by 0.85 tolerances; snap down → too high by 1.06. Late scratches: 51 projected players did not play (scored separately, not in error). 17% of team targets went to players we did not project.

**Plain answer:** the wide misses are mostly the nature of single-game NFL stats. Even a model that knew every player's true median would still have ~84% of today's error. Of the fixable part, volume (who gets the ball, how many plays) is the biggest lever, and much of it is role news that arrives late in the week (practice reports, inactives).

## 2. Volume vs efficiency split (F0; share of squared error from volume)

| Stat | Volume share | Mean abs volume miss | Mean abs efficiency miss | Volume bias | Efficiency bias |
|---|---|---|---|---|---|
| pass yds | 59% | 50.2 | 42.5 | -18.4 | +9.1 |
| rush yds | 58% | 16.5 | 12.8 | +3.5 | +2.3 |
| rec yds | 51% | 16.6 | 17.1 | -0.8 | -0.8 |
| receptions | 76% | 1.5 | 0.8 | -0.1 | +0.0 |
| completions | 80% | 4.6 | 2.5 | -1.6 | +0.6 |
| team points | 11% | 2.6 | 7.5 | -0.7 | +0.6 |
| team total yards | 33% | 36.7 | 53.4 | -9.2 | +5.8 |

Team points = plays × points per play; points per play dominates. Pass yards had a −16 to −18 yard volume bias (too few attempts projected, especially for favourites).

## 3. Game-script error (stat error regressed on margin error, V1)

| Stat | Slope per point of margin miss | R² | n |
|---|---|---|---|
| pass yds | -0.441 | 0.004 | 72 |
| rush yds | -0.929 | 0.138 | 124 |
| rec yds | -0.189 | 0.005 | 384 |
| pass att | +0.110 | 0.017 | 72 |
| completions | -0.000 | 0.000 | 72 |
| rush att | -0.163 | 0.143 | 104 |
| receptions | +0.001 | 0.000 | 478 |
| team sacks | -0.030 | 0.038 | 154 |
| team total yards | -2.244 | 0.122 | 154 |
| team points | -0.500 | 0.409 | 154 |

Only rushing volume and team yards are meaningfully script-driven (R² 0.12–0.15); passing stats are not (R² ≈ 0). Team-points R² is mechanical (points make the margin).

## 4. Bias by split (V1, mean signed error in tolerances; negative = projected too low)

**Home / away**

| Group | completions | pass att | pass yds | rec yds | receptions | rush att | rush yds | team points | team sacks | team total yards |
|---|---|---|---|---|---|---|---|---|---|---|
| away | -0.11 | -0.53 | +0.12 | +0.03 | -0.04 | +0.07 | +0.05 | -0.15 | -0.48 | +0.11 |
| home | -0.42 | -0.56 | -0.63 | -0.14 | -0.07 | +0.40 | +0.55 | +0.13 | -0.21 | -0.24 |

**Favourite / underdog**

| Group | completions | pass att | pass yds | rec yds | receptions | rush att | rush yds | team points | team sacks | team total yards |
|---|---|---|---|---|---|---|---|---|---|---|
| favorite | -0.55 | -0.73 | -0.65 | -0.29 | -0.25 | +0.17 | +0.42 | +0.09 | -0.27 | -0.32 |
| underdog | +0.04 | -0.35 | +0.21 | +0.18 | +0.14 | +0.34 | +0.18 | -0.12 | -0.42 | +0.20 |

**Projected margin bucket**

| Group | completions | pass att | pass yds | rec yds | receptions | rush att | rush yds | team points | team sacks | team total yards |
|---|---|---|---|---|---|---|---|---|---|---|
| 0-3 | -0.22 | -0.66 | -0.15 | -0.12 | -0.15 | +0.29 | +0.41 | +0.10 | -0.70 | +0.15 |
| 3-7 | -0.14 | -0.09 | -0.19 | +0.06 | +0.10 | +0.24 | +0.14 | -0.23 | -0.30 | -0.25 |
| 7+ | -0.69 | -1.33 | -0.64 | -0.11 | -0.09 | -0.05 | +0.38 | +0.20 | +0.58 | -0.20 |

Overall raw-unit bias, F0 → V1: pass att −2.5 → −2.2; pass yds −9.3 → −7.0; rush att +0.94 → +0.72; rush yds +5.5 → +4.8; sacks −0.36; completions −0.97 → −0.77.

Teams most under-projected (V1, tolerances): DET -1.15, DAL -0.84, NYG -0.84, CIN -0.71, LA -0.57. Most over-projected: LAC +0.40, PHI +0.65, NO +0.74, MIA +0.93, NYJ +1.22.

## 5. Fixes tested (keep rule: tune W2–4, old holdout W5 + SEA@DEN, and W6 must all improve; combined winners not lower)

| Change | Result | Tune | Holdout | W6 | All | Winners |
|---|---|---|---|---|---|---|
| lead_k 0.5 (halve the pass-rate shift when LEADING; trailing unchanged) | **KEPT** | better | better | better | 1.5913 → 1.5870 | 46 → 46 |
| + ypt_k 40 (receiver target-share prior 20 → 40 targets) | **KEPT** | better | better | better | 1.5870 → 1.5852 | 46 → 46 |
| V1 total vs F0 | — | 1.6856 → 1.6733 | 1.6771 → 1.6719 | 1.3958 → 1.3934 | 1.5913 → 1.5852 | 46 → 46 |
| lead_k 0 (no leading shift) | rejected | | | | W6 worse | |
| lead_k 0.25 on top | rejected | | | | W6 +0.0002 | |
| leadf 0; lead_k 0.5 + leadf 0 | rejected | | | | fails at least one set | |
| ts_snap 0.5 / 1 (weight recent snap share) | rejected | | | | fails | |
| ypt_k 10 / 60 | rejected | | | | fails | |
| cr_k 40 / 10 (carry-share prior) | rejected | | | | fails | |
| cs_snap 0.5 | rejected | | | | fails | |
| scr_sd 10 | rejected | | | | holdout worse | |
| trail 0 | rejected | | | | fails | |
| script slope 0.004 (also on top of V1) | rejected | | | | holdout worse | |
| walk-forward bias correction, pass stats | rejected | | | | worse | |
| walk-forward bias correction, rush att/yds (k 0.5) | rejected | | | | holdout −0.0044, W6 −0.0036, tune unchanged (no early-week player lines) → fails strict rule; not applied | |

## 6. Error spread (scaled error per stat, F0 → V1)

| Stat | SD before | SD after | IQR before | IQR after | Mean before | Mean after |
|---|---|---|---|---|---|---|
| pass yds | 2.497 | 2.483 | 3.197 | 3.321 | 2.041 | 2.016 |
| rush yds | 1.895 | 1.896 | 1.888 | 1.931 | 1.473 | 1.472 |
| rec yds | 2.055 | 2.023 | 2.168 | 2.172 | 1.516 | 1.494 |
| pass att | 2.222 | 2.218 | 2.618 | 2.558 | 1.783 | 1.763 |
| completions | 2.058 | 2.048 | 2.543 | 2.533 | 1.562 | 1.556 |
| rush att | 1.642 | 1.641 | 2.169 | 2.060 | 1.303 | 1.290 |
| receptions | 2.307 | 2.307 | 2.511 | 2.511 | 1.716 | 1.717 |
| team sacks | 1.814 | 1.827 | 3.000 | 3.000 | 1.422 | 1.435 |
| team total yards | 1.917 | 1.916 | 2.723 | 2.697 | 1.559 | 1.558 |
| team points | 2.335 | 2.335 | 2.954 | 2.954 | 1.795 | 1.795 |
| margin | 1.705 | 1.705 | 1.881 | 1.881 | 1.282 | 1.282 |
| total | 2.058 | 2.058 | 2.962 | 2.962 | 1.643 | 1.643 |

The spread barely moves (SD changes ≤0.03 tolerance). That is expected: the spread is set by per-game randomness (section 1), which no pre-kickoff median can remove. The fixes cut average error and bias, not the tails.

## 7. Headline numbers (all weeks 2–6)

| Model | Winners | Exact hit % | Scaled error | Side of line (nearest standard rung) | High-confidence over (n) | High-confidence both sides |
|---|---|---|---|---|---|---|
| Old (pre-Week-6 review) | 47/76 | 39.8% | 1.67 | 56.5% | 74.1% (1068) | 73.3% |
| R2 (after refinement rounds) | 47/76 | 42.6% | 1.596 | 57.4% | 75.3% (1112) | 74.7% |
| F0 (+ user decisions #2, #3) | 46/76 | 42.5% | 1.591 | 57.0% | 74.8% (1124) | 74.6% |
| **V1 (final, live)** | 46/76 | 42.6% | 1.585 | 57.4% | 75.0% (1132) | 75.1% |
| Oracle ceiling | 49/76 | 57.1% | 1.329 | 66.3% | 81.0% (1098) | 79.6% |

Side of line uses STANDARD RUNGS (not real posted lines; only the 7 MNF legs had real lines). 75% is reached only on high-confidence calls (~1,100 of ~1,900 lines). Exact-number hits top out near 57% even for the oracle, so 75% exact is not reachable.

## 8. Live code changes
- volume.py: completion-rate prior = 2026 league completion rate (user decision #2); leading-script pass shift ×0.5; receiver target-share prior 40 targets.
- gen.py: inactives score adjustment unchanged (ON, user decision #3).
- Not applied: probability recalibration (#1), pending approval.
- Backups: audit_bak/pre_variance/.
