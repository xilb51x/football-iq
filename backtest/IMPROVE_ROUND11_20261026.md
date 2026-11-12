# Improve round 11 (Oct 26, 2026, ET)

Live files unchanged. No KEEP pass. `week7/`, `run.sh`, `apply_after_mnf.sh` untouched. The 6:50 PM ET MNF handoff and the 11:45 PM ET round-8 routine are intact.

Rows: HYPOTHESES.md R11-01..27 and R11-TD01..12 (backup `improve_round11_20261026/HYPOTHESES.pre_r11.bak`).

Related docs:
- `IMPROVE_ROUND11_TD_20261026.md`
- `FOOTBALL_MECHANISM_AUDIT_20261026.md`

## Results
- **Coach tendencies:** PROE, pace, 4th-down rate, play-action, blitz and play-caller change are null for player stats. PROE and run-stubbornness move team rush yards by ±3–4%/SD.
- **OL/DL:** core-OL-missing and pressure allowed raise team sacks by 3–7%/SD. OL continuity is tiny. Nothing for RB/QB stats.
- **CB shadow / TE vs LB-S:** untestable at player level. The defense-vs-position proxy is tiny (rec yds +3.3%).
- **Red-zone / GL share:** real (rush +9%, rec yds +6%) and the core of the TD model.
- **Contract year:** negative, an age/role confound → reject.
- **Kicker vs former team:** not supported.
- **Returning after 2+ missed games** (W7 injury data filled):
  - History says −20 to −43%.
  - On 2026 lines the model already discounts returners (ret1 hit .941). The multiplier made MAE worse → REJECT.
- **Questionable status:** −8 to −13%. 2026 lines hit .724 vs .818 → **▽ candidate** (needs approval + `lower_probability` refit).
- **Stable-role "high-confidence floors":** NOT ready; nothing hits ≥.90 on every set at ≥30% coverage.

  | Stat | Best rule | Overall hit | Failing set |
  |---|---|---|---|
  | Receptions | GBM top40% | .931 | W7 7/8 |
  | Rec yds | history threshold, 28.5% coverage | .940 | PNO 2/3 |
  | Rush yds | best rule | .903 | TUNE .889 / W7E .875 |

  - Adding style features (2nd pass) did not help.
  - Re-test after W8 adds sample to the small sets.
- **Referees / crowd** (new L1 tests):
  - Crew penalty rate is stable and predictive of penalties (+0.8/game per SD).
  - No effect on totals or margin.
  - Crowd false-start proxy is tiny; nothing on margin.

## Winner confidence label (ready-to-apply display option, NOT live)
- **Rule:** walk-forward Elo win probability ≥ .75 (Elo margin → prob logistic, fit 2005–25), shown next to the pick.
- **Suggested text:** "★ High-confidence winner (Elo ≥75%): historically 77% correct (2015–25, 15% of games); 2026: 10/13 (77%)."
- **Variant** (Elo ≥.75 AND model agrees): 2026 9/12 (75%); rest .662.
- **Apply:** display-only text in the report layer. It does not change picks, so KEEP is not triggered.
- **Needs James's OK.** Apply after the 11:45 PM ET routine so the round-8 apply is not disturbed.

## Ready / pending approval
1. Anytime-TD display: calibrated p, publish only p≥.50, mark ▽ "53% hist / 63% 2026". Needs approval + an `anytime_td` entry in `lower_probability`.
2. Questionable ▽ trigger (.724).
3. Winner ★ label.

None was applied.
